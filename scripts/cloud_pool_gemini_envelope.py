"""Strict verifier for Cloud Pool -> MediaHub Gemini task envelopes."""
from datetime import datetime, timedelta, timezone
import hashlib, hmac, json, os, re, sys, uuid

ISSUER = "VlDMlNSh/developer-cloud-pool"
AUDIENCE = "VlDMlNSh/mediahub-os"
SOURCE_REPOSITORY = ISSUER
SOURCE_ISSUE = 96
TARGET_REPOSITORY = ISSUER
EXECUTOR_ROLE = "gemini-agent-1"
MAX_ENVELOPE_BYTES = 8192
MAX_TASK_CHARS = 4000
MAX_TTL = timedelta(minutes=10)
MAX_CLOCK_SKEW = timedelta(seconds=60)
MAX_AGE = timedelta(minutes=10)
TOP_LEVEL_FIELDS = {"schema_version", "issuer", "audience", "source", "dispatch_id", "task", "issued_at", "expires_at", "signature"}
SOURCE_FIELDS = {"repository", "issue_number", "comment_id"}
TASK_FIELDS = {"task_id", "attempt_id", "lease_generation", "target_repository", "target_sha", "executor_role", "instructions"}
UTC_TIMESTAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
SHA40 = re.compile(r"^[0-9a-f]{40}$")
SIGNATURE64 = re.compile(r"^[0-9a-f]{64}$")


class EnvelopeError(ValueError):
    """Invalid or unauthenticated bridge envelope."""


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise EnvelopeError("duplicate JSON object key")
        result[key] = value
    return result


def canonical_payload(envelope):
    unsigned = {key: value for key, value in envelope.items() if key != "signature"}
    return json.dumps(unsigned, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _uuid4(value, field):
    if not isinstance(value, str):
        raise EnvelopeError(f"{field} must be a UUIDv4")
    try:
        parsed = uuid.UUID(value)
    except (ValueError, AttributeError):
        raise EnvelopeError(f"{field} must be a UUIDv4") from None
    if parsed.version != 4 or str(parsed) != value:
        raise EnvelopeError(f"{field} must be a canonical lowercase UUIDv4")


def _timestamp(value, field):
    if not isinstance(value, str) or not UTC_TIMESTAMP.fullmatch(value):
        raise EnvelopeError(f"{field} must be an RFC3339 UTC timestamp")
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        raise EnvelopeError(f"{field} is not a valid timestamp") from None


def verify_envelope(envelope_json, signing_key, *, now=None):
    """Validate schema, authority scope, freshness and HMAC; no I/O occurs."""
    if not isinstance(signing_key, str) or len(signing_key.encode("utf-8")) < 32:
        raise EnvelopeError("bridge signing key is missing or too short")
    if not isinstance(envelope_json, str):
        raise EnvelopeError("envelope must be JSON text")
    if len(envelope_json.encode("utf-8")) > MAX_ENVELOPE_BYTES:
        raise EnvelopeError("envelope exceeds size limit")
    try:
        envelope = json.loads(envelope_json, object_pairs_hook=_unique_object)
    except EnvelopeError:
        raise
    except (json.JSONDecodeError, UnicodeError, TypeError):
        raise EnvelopeError("envelope is not valid JSON") from None
    if not isinstance(envelope, dict) or set(envelope) != TOP_LEVEL_FIELDS:
        raise EnvelopeError("envelope fields do not match schema v1")
    if type(envelope["schema_version"]) is not int or envelope["schema_version"] != 1:
        raise EnvelopeError("unsupported schema version")
    if envelope["issuer"] != ISSUER or envelope["audience"] != AUDIENCE:
        raise EnvelopeError("issuer or audience mismatch")

    source, task = envelope["source"], envelope["task"]
    if not isinstance(source, dict) or set(source) != SOURCE_FIELDS:
        raise EnvelopeError("source fields do not match schema v1")
    if not isinstance(task, dict) or set(task) != TASK_FIELDS:
        raise EnvelopeError("task fields do not match schema v1")
    if source["repository"] != SOURCE_REPOSITORY:
        raise EnvelopeError("source repository is not allowlisted")
    if type(source["issue_number"]) is not int or source["issue_number"] != SOURCE_ISSUE:
        raise EnvelopeError("source issue is not allowlisted")
    if type(source["comment_id"]) is not int or source["comment_id"] <= 0:
        raise EnvelopeError("source comment id must be a positive integer")

    _uuid4(envelope["dispatch_id"], "dispatch_id")
    _uuid4(task["task_id"], "task_id")
    _uuid4(task["attempt_id"], "attempt_id")
    if type(task["lease_generation"]) is not int or task["lease_generation"] <= 0:
        raise EnvelopeError("lease_generation must be a positive integer")
    if task["target_repository"] != TARGET_REPOSITORY:
        raise EnvelopeError("target repository is not allowlisted")
    if not isinstance(task["target_sha"], str) or not SHA40.fullmatch(task["target_sha"]):
        raise EnvelopeError("target_sha must be a full lowercase commit SHA")
    if task["executor_role"] != EXECUTOR_ROLE:
        raise EnvelopeError("executor role is not allowlisted")
    instructions = task["instructions"]
    if not isinstance(instructions, str) or not instructions.strip() or len(instructions) > MAX_TASK_CHARS:
        raise EnvelopeError("task instructions are empty or exceed the size limit")

    issued_at = _timestamp(envelope["issued_at"], "issued_at")
    expires_at = _timestamp(envelope["expires_at"], "expires_at")
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        raise EnvelopeError("verification clock must be timezone-aware")
    current = current.astimezone(timezone.utc)
    if issued_at > current + MAX_CLOCK_SKEW:
        raise EnvelopeError("envelope issued_at is in the future")
    if current - issued_at > MAX_AGE:
        raise EnvelopeError("envelope is too old")
    if expires_at <= current or expires_at <= issued_at:
        raise EnvelopeError("envelope is expired or has an invalid expiry")
    if expires_at - issued_at > MAX_TTL:
        raise EnvelopeError("envelope TTL exceeds the maximum")

    signature = envelope["signature"]
    if not isinstance(signature, str) or not SIGNATURE64.fullmatch(signature):
        raise EnvelopeError("signature must be a lowercase SHA-256 HMAC")
    expected = hmac.new(signing_key.encode("utf-8"), canonical_payload(envelope), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, signature):
        raise EnvelopeError("envelope signature mismatch")
    return envelope


def main():
    raw = sys.stdin.read()
    key = os.environ.get("CLOUD_POOL_GEMINI_BRIDGE_HMAC_KEY", "")
    try:
        envelope = verify_envelope(raw, key)
    except EnvelopeError as exc:
        print(f"invalid Cloud Pool bridge envelope: {exc}", file=sys.stderr)
        return 2
    task = envelope["task"]
    print(f"valid Cloud Pool bridge envelope task_id={task['task_id']} attempt_id={task['attempt_id']} target_sha={task['target_sha']} lease_generation={task['lease_generation']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
