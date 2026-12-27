"""Security contract for the Cloud Pool Issue #96 Gemini receiver workflow."""
from pathlib import Path
import unittest
import yaml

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
