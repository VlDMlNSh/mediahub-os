from datetime import datetime, timezone
import hashlib, hmac, json, unittest
from scripts.cloud_pool_gemini_envelope import EnvelopeError, canonical_payload, verify_envelope

NOW = datetime(2026, 12, 27, 12, 0, 0, tzinfo=timezone.utc)
KEY = "test-only-bridge-key-with-at-least-32-bytes"
DID = "123e4567-e89b-42d3-a456-426614174000"
TID = "223e4567-e89b-42d3-a456-426614174000"
AID = "323e4567-e89b-42d3-a456-426614174000"


def make_envelope(**overrides):
    value = {
        "schema_version": 1, "issuer": "VlDMlNSh/developer-cloud-pool",
        "audience": "VlDMlNSh/mediahub-os",
        "source": {"repository": "VlDMlNSh/developer-cloud-pool", "issue_number": 96, "comment_id": 8123456789},
        "dispatch_id": DID,
        "task": {"task_id": TID, "attempt_id": AID, "lease_generation": 7,
                 "target_repository": "VlDMlNSh/developer-cloud-pool", "target_sha": "a" * 40,
                 "executor_role": "gemini-agent-1",
                 "instructions": "Inspect the admitted Cloud Pool task and produce a bounded implementation proposal."},
        "issued_at": "2026-12-27T11:59:30Z", "expires_at": "2026-12-27T12:04:30Z",
    }
    for path, replacement in overrides.items():
        section, field = path.split(".", 1)
        if section == "top":
            value[field] = replacement
        else:
            value[section][field] = replacement
    value["signature"] = hmac.new(KEY.encode(), canonical_payload(value), hashlib.sha256).hexdigest()
    return value


def encode(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False)


class CloudPoolGeminiEnvelopeTests(unittest.TestCase):
    def assert_rejected(self, value, pattern=None):
        with self.assertRaises(EnvelopeError) as caught:
            verify_envelope(encode(value), KEY, now=NOW)
        if pattern:
            self.assertRegex(str(caught.exception), pattern)

    def test_valid_signed_envelope_is_accepted(self):
        result = verify_envelope(encode(make_envelope()), KEY, now=NOW)
        self.assertEqual(result["task"]["task_id"], TID)
        self.assertEqual(result["task"]["lease_generation"], 7)

    def test_tampering_after_signing_is_rejected(self):
        value = make_envelope()
        value["task"]["instructions"] = "tampered"
        self.assert_rejected(value, "signature mismatch")

    def test_issuer_audience_repository_and_issue_are_pinned(self):
        for override in ({"top.issuer": "attacker/repo"}, {"top.audience": "attacker/repo"},
                         {"source.repository": "attacker/repo"}, {"source.issue_number": 301}):
            with self.subTest(override=override):
                self.assert_rejected(make_envelope(**override))

    def test_executor_role_and_target_repository_are_pinned(self):
        for override in ({"task.executor_role": "gemini-agent-2"},
                         {"task.target_repository": "VlDMlNSh/mediahub-os"}):
            with self.subTest(override=override):
                self.assert_rejected(make_envelope(**override))

    def test_uuidv4_fields_are_canonical(self):
        for field in ("top.dispatch_id", "task.task_id", "task.attempt_id"):
            with self.subTest(field=field):
                self.assert_rejected(make_envelope(**{field: "not-a-uuid"}), "UUIDv4")

    def test_sha_and_lease_generation_are_strict(self):
        for override in ({"task.target_sha": "short"}, {"task.lease_generation": 0},
                         {"task.lease_generation": -1}, {"task.lease_generation": True}):
            with self.subTest(override=override):
                self.assert_rejected(make_envelope(**override))

    def test_comment_id_is_positive_integer_not_boolean(self):
        for value in (0, -1, True, "8123456789"):
            with self.subTest(value=value):
                self.assert_rejected(make_envelope(**{"source.comment_id": value}), "comment id")

    def test_expired_future_and_overlong_envelopes_fail(self):
        cases = (
            {"top.issued_at": "2026-12-27T11:40:00Z", "top.expires_at": "2026-12-27T11:45:00Z"},
            {"top.issued_at": "2026-12-27T12:02:00Z", "top.expires_at": "2026-12-27T12:07:00Z"},
            {"top.issued_at": "2026-12-27T11:59:30Z", "top.expires_at": "2026-12-27T12:20:00Z"},
            {"top.issued_at": "2026-12-27T11:59:30Z", "top.expires_at": "2026-12-27T11:59:00Z"},
        )
        for override in cases:
            with self.subTest(override=override):
                self.assert_rejected(make_envelope(**override))

    def test_instructions_are_bounded_nonempty_text(self):
        for value in (" ", "x" * 4001, {"command": "run shell"}):
            with self.subTest(value_type=type(value).__name__):
                self.assert_rejected(make_envelope(**{"task.instructions": value}), "instructions")

    def test_unknown_or_missing_fields_fail(self):
        extra = make_envelope()
        extra["workflow"] = "attacker-selected.yml"
        extra["signature"] = hmac.new(KEY.encode(), canonical_payload(extra), hashlib.sha256).hexdigest()
        self.assert_rejected(extra, "fields")
        missing = make_envelope()
        del missing["task"]["attempt_id"]
        missing["signature"] = hmac.new(KEY.encode(), canonical_payload(missing), hashlib.sha256).hexdigest()
        self.assert_rejected(missing, "task fields")

    def test_duplicate_json_keys_fail(self):
        raw = encode(make_envelope()).replace('"schema_version":1,', '"schema_version":1,"schema_version":1,', 1)
        with self.assertRaisesRegex(EnvelopeError, "duplicate"):
            verify_envelope(raw, KEY, now=NOW)

    def test_missing_or_short_key_fails_closed(self):
        for key in ("", "short"):
            with self.subTest(length=len(key)):
                with self.assertRaisesRegex(EnvelopeError, "key"):
                    verify_envelope(encode(make_envelope()), key, now=NOW)

    def test_invalid_signature_and_json_fail(self):
        value = make_envelope()
        value["signature"] = "not-a-signature"
        self.assert_rejected(value, "signature")
        with self.assertRaisesRegex(EnvelopeError, "valid JSON"):
            verify_envelope("{", KEY, now=NOW)

    def test_envelope_size_limit_is_enforced(self):
        with self.assertRaisesRegex(EnvelopeError, "size limit"):
            verify_envelope(" " * 8193, KEY, now=NOW)


if __name__ == "__main__":
    unittest.main()
