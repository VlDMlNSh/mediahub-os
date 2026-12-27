"""Security contract for the Cloud Pool Issue #96 Gemini receiver workflow."""
from pathlib import Path
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import json
import os
import subprocess
import sys
import tempfile
import unittest
import yaml

from scripts.cloud_pool_gemini_envelope import canonical_payload

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/cloud-pool-gemini-receiver.yml"
ENTRYPOINT = ROOT / "scripts/cloud_pool_gemini_receiver.py"


class CloudPoolGeminiReceiverContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = WORKFLOW.read_text(encoding="utf-8")
        cls.workflow = yaml.load(cls.source, Loader=yaml.BaseLoader)

    def test_receiver_entrypoint_enforces_actor_and_envelope_before_output(self):
        source = ENTRYPOINT.read_text(encoding="utf-8")
        self.assertIn("verify_envelope(", source)
        self.assertIn("ACTUAL_ACTOR", source)
        self.assertIn("TRIGGERING_ACTOR", source)
        self.assertIn("ACTUAL_REF", source)
        self.assertIn("target_sha=", source)
        self.assertIn("lease_generation=", source)
        self.assertIn("instructions<<", source)


    def test_entrypoint_accepts_valid_synthetic_envelope_and_exports_provenance(self):
        now = datetime.now(timezone.utc).replace(microsecond=0)
        key = "receiver-contract-test-key-at-least-32-bytes"
        envelope = {
            "schema_version": 1,
            "issuer": "VlDMlNSh/developer-cloud-pool",
            "audience": "VlDMlNSh/mediahub-os",
            "source": {"repository": "VlDMlNSh/developer-cloud-pool", "issue_number": 96, "comment_id": 8123456789},
            "dispatch_id": "123e4567-e89b-42d3-a456-426614174000",
            "task": {
                "task_id": "223e4567-e89b-42d3-a456-426614174000",
                "attempt_id": "323e4567-e89b-42d3-a456-426614174000",
                "lease_generation": 9,
                "target_repository": "VlDMlNSh/developer-cloud-pool",
                "target_sha": "b" * 40,
                "executor_role": "gemini-agent-1",
                "instructions": "Inspect the admitted task and create one bounded draft PR."
            },
            "issued_at": (now - timedelta(seconds=5)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "expires_at": (now + timedelta(minutes=4)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        envelope["signature"] = hmac.new(key.encode(), canonical_payload(envelope), hashlib.sha256).hexdigest()
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "github-output"
            env = {
                **os.environ,
                "EXPECTED_ACTOR": "cloud-pool-bridge[bot]",
                "ACTUAL_ACTOR": "cloud-pool-bridge[bot]",
                "TRIGGERING_ACTOR": "cloud-pool-bridge[bot]",
                "ACTUAL_REF": "refs/heads/main",
                "ACTUAL_REPOSITORY": "VlDMlNSh/mediahub-os",
                "ENVELOPE_JSON": json.dumps(envelope),
                "BRIDGE_HMAC_KEY": key,
                "GITHUB_OUTPUT": str(output),
            }
            result = subprocess.run(
                [sys.executable, str(ENTRYPOINT)], cwd=ROOT, env=env,
                text=True, capture_output=True, timeout=5, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            exported = output.read_text(encoding="utf-8")
            self.assertIn("target_sha=" + "b" * 40, exported)
            self.assertIn("task_id=223e4567-e89b-42d3-a456-426614174000", exported)
            self.assertIn("attempt_id=323e4567-e89b-42d3-a456-426614174000", exported)
            self.assertIn("lease_generation=9", exported)
            self.assertIn("Inspect the admitted task", exported)

    def test_entrypoint_rejects_wrong_actor_before_envelope_processing(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "github-output"
            env = {
                **os.environ,
                "EXPECTED_ACTOR": "cloud-pool-bridge[bot]",
                "ACTUAL_ACTOR": "untrusted-user",
                "TRIGGERING_ACTOR": "untrusted-user",
                "ACTUAL_REF": "refs/heads/main",
                "ACTUAL_REPOSITORY": "VlDMlNSh/mediahub-os",
                "ENVELOPE_JSON": "not-json",
                "BRIDGE_HMAC_KEY": "test-key-not-used",
                "GITHUB_OUTPUT": str(output),
            }
            result = subprocess.run(
                [sys.executable, str(ENTRYPOINT)], cwd=ROOT, env=env,
                text=True, capture_output=True, timeout=5, check=False,
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("GitHub App actor is not the configured bridge issuer", result.stderr)
            self.assertFalse(output.exists())

    def test_only_manual_api_dispatch_is_accepted_on_trusted_main(self):
        self.assertEqual(set(self.workflow["on"]), {"workflow_dispatch"})
        job = self.workflow["jobs"]["verify_and_execute"]
        condition = job["if"].replace(" ", "")
        self.assertIn("github.event_name=='workflow_dispatch'", condition)
        self.assertIn("github.ref=='refs/heads/main'", condition)
        self.assertIn("github.repository=='VlDMlNSh/mediahub-os'", condition)
        self.assertEqual(self.workflow["permissions"], {})
        self.assertEqual(job["permissions"], {})

    def test_bridge_gate_and_exact_app_actor_fail_closed(self):
        condition = self.workflow["jobs"]["verify_and_execute"]["if"]
        self.assertIn("CLOUD_POOL_GEMINI_BRIDGE_ENABLED == 'true'", condition)
        self.assertIn("MEDIAHUB_GEMINI_FREE_TIER_CONFIRMED == 'true'", condition)
        self.assertIn("CLOUD_POOL_GEMINI_BRIDGE_ACTOR != ''", condition)
        self.assertIn("github.actor == vars.CLOUD_POOL_GEMINI_BRIDGE_ACTOR", condition)
        self.assertIn("github.triggering_actor == vars.CLOUD_POOL_GEMINI_BRIDGE_ACTOR", condition)

    def test_envelope_verification_precedes_any_provider_or_checkout_credential(self):
        steps = self.workflow["jobs"]["verify_and_execute"]["steps"]
        names = [step.get("name", "") for step in steps]
        verify_index = next(i for i, name in enumerate(names) if name.startswith("Verify issuer"))
        checkout_index = next(i for i, name in enumerate(names) if name.startswith("Checkout Cloud Pool"))
        execute_index = next(i for i, name in enumerate(names) if name.startswith("Execute the single"))
        self.assertLess(verify_index, checkout_index)
        self.assertLess(verify_index, execute_index)
        verifier = steps[verify_index]
        self.assertIn("secrets.CLOUD_POOL_GEMINI_BRIDGE_HMAC_KEY", verifier["env"]["BRIDGE_HMAC_KEY"])
        self.assertNotIn("GEMINI_API_KEY", verifier["env"])
        self.assertNotIn("CLOUD_POOL_GITHUB_TOKEN", verifier["env"])

    def test_cloud_pool_checkout_is_pinned_and_token_is_separate(self):
        steps = self.workflow["jobs"]["verify_and_execute"]["steps"]
        checkout = next(step for step in steps if step.get("name", "").startswith("Checkout Cloud Pool"))
        self.assertEqual(checkout["with"]["repository"], "VlDMlNSh/developer-cloud-pool")
        self.assertEqual(checkout["with"]["ref"], "${{ steps.verify.outputs.target_sha }}")
        self.assertEqual(checkout["with"]["persist-credentials"], "false")
        self.assertIn("CLOUD_POOL_GITHUB_TOKEN", checkout["with"]["token"])

    def test_provider_key_stays_in_mediahub_and_executor_is_agent_one_only(self):
        steps = self.workflow["jobs"]["verify_and_execute"]["steps"]
        execute = next(step for step in steps if step.get("name", "").startswith("Execute the single"))
        self.assertIn("secrets.GEMINI_API_KEY", execute["with"]["gemini_api_key"])
        self.assertEqual(execute["with"]["gemini_model"], "gemini-3.5-flash-lite")
        self.assertNotIn("vars.GEMINI_MODEL", execute["with"]["gemini_model"])
        self.assertIn("CLOUD_POOL_GITHUB_TOKEN", execute["env"]["GITHUB_TOKEN"])
        self.assertIn("upload_artifacts: 'true'", self.source)
        self.assertIn("exactly one bounded engineering task", execute["with"]["prompt"])
        self.assertNotIn("gemini-agent-2", self.source)
        self.assertNotIn("gemini-agent-3", self.source)

    def test_task_provenance_is_forwarded_without_exposing_credentials(self):
        prompt = self.workflow["jobs"]["verify_and_execute"]["steps"][-1]["with"]["prompt"]
        for field in ("dispatch_id", "task_id", "attempt_id", "lease_generation", "target_sha"):
            self.assertIn(field, prompt)
        self.assertIn("steps.verify.outputs.instructions", prompt)
        self.assertNotIn("BRIDGE_HMAC_KEY", prompt)
        self.assertNotIn("GEMINI_API_KEY", prompt)
        self.assertNotIn("CLOUD_POOL_GITHUB_TOKEN", prompt)


if __name__ == "__main__":
    unittest.main()
