"""Trusted GitHub Actions entrypoint for Cloud Pool Issue #96 Gemini envelopes."""
from pathlib import Path
import os
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.cloud_pool_gemini_envelope import EnvelopeError, verify_envelope


def main():
    expected = os.environ.get("EXPECTED_ACTOR", "")
    if (
        not expected
        or os.environ.get("ACTUAL_ACTOR") != expected
        or os.environ.get("TRIGGERING_ACTOR") != expected
    ):
        print("::error::GitHub App actor is not the configured bridge issuer.", file=sys.stderr)
        return 2
    if (
        os.environ.get("ACTUAL_REF") != "refs/heads/main"
        or os.environ.get("ACTUAL_REPOSITORY") != "VlDMlNSh/mediahub-os"
    ):
        print("::error::Receiver must execute from trusted MediaHub main.", file=sys.stderr)
        return 2

    try:
        envelope = verify_envelope(
            os.environ.get("ENVELOPE_JSON", ""),
            os.environ.get("BRIDGE_HMAC_KEY", ""),
        )
    except EnvelopeError as exc:
        print(f"::error::Cloud Pool envelope rejected: {exc}", file=sys.stderr)
        return 2

    task = envelope["task"]
    instructions = task["instructions"]
    delimiter = "CLOUD_POOL_TASK_" + str(uuid.uuid4())
    while delimiter in instructions:
        delimiter = "CLOUD_POOL_TASK_" + str(uuid.uuid4())

    output_path = os.environ.get("GITHUB_OUTPUT")
    if not output_path:
        print("::error::GITHUB_OUTPUT is unavailable.", file=sys.stderr)
        return 2
    with Path(output_path).open("a", encoding="utf-8") as output:
        output.write(f"target_sha={task['target_sha']}\n")
        output.write(f"task_id={task['task_id']}\n")
        output.write(f"attempt_id={task['attempt_id']}\n")
        output.write(f"dispatch_id={envelope['dispatch_id']}\n")
        output.write(f"lease_generation={task['lease_generation']}\n")
        output.write(f"instructions<<{delimiter}\n{instructions}\n{delimiter}\n")

    print("Signed Cloud Pool envelope verified; provider and checkout credentials were not used by verifier.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
