"""Adversarial tests for dispatch-owned Gemini branch and PR provenance."""
import unittest
from pathlib import Path
import yaml
from scripts.validate_gemini_dispatch_pr import (
    expected_branch, validate_agent4_commit_provenance, validate_dispatch_pr, validate_live_dispatch,
)

DISPATCH = "123e4567-e89b-42d3-a456-426614174000"
REPOSITORY = "VlDMlNSh/mediahub-os"
BRANCH = f"agent-1-contour-a-{DISPATCH}"


def fixtures():
    return (
        [{
            "state": "open", "draft": True, "merged_at": None,
            "created_at": "2026-11-15T18:00:01Z",
            "head": {"ref": BRANCH, "sha": "b" * 40,
                     "repo": {"full_name": REPOSITORY}},
            "base": {"ref": "main", "repo": {"full_name": REPOSITORY}},
        }],
        {"ref": f"refs/heads/{BRANCH}", "object": {"sha": "b" * 40}},
        {
            "created_at": "2026-11-15T18:00:00Z",
            "event": "workflow_dispatch",
            "head_branch": "main",
            "repository": {"full_name": REPOSITORY},
        },
    )


class DispatchPRProvenanceTests(unittest.TestCase):
    def validate(self, prs=None, ref=None, run=None, branch=BRANCH, dispatch=DISPATCH):
        good_prs, good_ref, good_run = fixtures()
        return validate_dispatch_pr(
            "agent-1", dispatch, REPOSITORY, branch,
            good_prs if prs is None else prs,
            good_ref if ref is None else ref,
            good_run if run is None else run,
        )

    def test_role_branch_is_bound_to_uuidv4_dispatch(self):
        self.assertEqual(expected_branch("agent-1", DISPATCH), BRANCH)
        self.assertTrue(expected_branch("agent-2", DISPATCH).startswith("agent-2-contract-verification-"))
        self.assertTrue(expected_branch("agent-3", DISPATCH).startswith("agent-3-security-audit-"))
        self.assertTrue(expected_branch("agent-4", DISPATCH).startswith("agent-4-architecture-oss-research-"))
        with self.assertRaisesRegex(ValueError, "UUIDv4"):
            expected_branch("agent-1", "123e4567-e89b-12d3-a456-426614174000")

    def test_valid_dispatch_pr_passes(self):
        self.assertTrue(self.validate())

    def test_wrong_dispatch_or_reused_branch_fails(self):
        with self.assertRaisesRegex(ValueError, "branch does not match"):
            self.validate(branch="agent-1-contour-a-123e4567-e89b-42d3-a456-426614174001")
        prs, ref, run = fixtures()
        prs[0]["head"]["ref"] = "agent-1-contour-a-old-dispatch"
        with self.assertRaisesRegex(ValueError, "head branch"):
            self.validate(prs=prs)

    def test_wrong_head_repository_fails(self):
        prs, _, _ = fixtures()
        prs[0]["head"]["repo"]["full_name"] = "attacker/fork"
        with self.assertRaisesRegex(ValueError, "head/base repository"):
            self.validate(prs=prs)

    def test_wrong_base_fails(self):
        prs, _, _ = fixtures()
        prs[0]["base"]["ref"] = "develop"
        with self.assertRaisesRegex(ValueError, "base must be main"):
            self.validate(prs=prs)

    def test_branch_ref_name_and_sha_must_match_pr_head(self):
        _, ref, _ = fixtures()
        ref["ref"] = "refs/heads/reused-branch"
        with self.assertRaisesRegex(ValueError, "Git ref"):
            self.validate(ref=ref)
        _, ref, _ = fixtures()
        ref["object"]["sha"] = "c" * 40
        with self.assertRaisesRegex(ValueError, "SHA does not match"):
            self.validate(ref=ref)

    def test_exactly_one_open_draft_pr_is_required(self):
        prs, _, _ = fixtures()
        with self.assertRaisesRegex(ValueError, "exactly one"):
            self.validate(prs=[])
        with self.assertRaisesRegex(ValueError, "exactly one"):
            self.validate(prs=prs + prs)
        prs[0]["draft"] = False
        with self.assertRaisesRegex(ValueError, "open, draft"):
            self.validate(prs=prs)

    def test_preexisting_pr_is_rejected_by_run_timestamp(self):
        prs, _, run = fixtures()
        prs[0]["created_at"] = "2026-11-15T17:59:59Z"
        with self.assertRaisesRegex(ValueError, "predates"):
            self.validate(prs=prs, run=run)

    def test_untrusted_run_context_fails(self):
        _, _, run = fixtures()
        run["head_branch"] = "pull/123/merge"
        with self.assertRaisesRegex(ValueError, "trusted main"):
            self.validate(run=run)

    def test_each_child_workflow_invokes_role_bound_live_validator(self):
        root = Path(__file__).resolve().parents[1]
        workflows = {
            ".github/workflows/gemini-autonomous-engineering.yml": "agent-1",
            ".github/workflows/gemini-agent-2.yml": "agent-2",
            ".github/workflows/gemini-agent-3.yml": "agent-3",
            ".github/workflows/gemini-agent-4.yml": "agent-4",
        }
        for path, role in workflows.items():
            content = (root / path).read_text()
            self.assertIn("validate_gemini_dispatch_pr.py", content)
            self.assertIn("--role " + role, content)
            self.assertIn("--dispatch-id", content)
            self.assertIn("--run-id", content)
            self.assertIn("actions: read", content)
            if role == "agent-2":
                self.assertIn("Contract and Test Verification", content)

    def test_live_api_reconciles_exact_endpoints_without_logging_credentials(self):
        prs, ref, run = fixtures()
        seen = []
        def fake_get(path, token):
            seen.append((path, token))
            if "/git/ref/" in path:
                return ref
            if "/pulls?" in path:
                return prs
            if "/actions/runs/" in path:
                return run
            raise AssertionError("unexpected API path")
        self.assertTrue(validate_live_dispatch("agent-1", DISPATCH, REPOSITORY, "12345", "test-token", fake_get))
        self.assertEqual(len(seen), 3)
        self.assertTrue(all(item[1] == "test-token" for item in seen))


    def validate_agent4(self, changed_files=None, prs=None, ref=None, run=None, branch_commit=None):
        dispatch = DISPATCH
        branch = expected_branch("agent-4", dispatch)
        good_prs = [{
            "number": 123,
            "state": "open",
            "draft": True,
            "merged_at": None,
            "created_at": "2026-11-15T18:00:01Z",
            "changed_files": 1,
            "head": {"ref": branch, "sha": "b" * 40,
                     "repo": {"full_name": REPOSITORY}},
            "base": {"ref": "main", "repo": {"full_name": REPOSITORY}},
        }]
        good_ref = {"ref": f"refs/heads/{branch}", "object": {"sha": "b" * 40}}
        good_run = {
            "created_at": "2026-11-15T18:00:00Z",
            "event": "workflow_dispatch",
            "head_branch": "main",
            "repository": {"full_name": REPOSITORY},
        }
        files = [{
            "filename": f"docs/checkpoints/agent-4-architecture-oss-research-{dispatch}.md",
            "status": "added",
            "additions": 24,
            "deletions": 0,
        }] if changed_files is None else changed_files
        commit = {
            "sha": "b" * 40,
            "parents": [{"sha": "c" * 40}],
        } if branch_commit is None else branch_commit
        return validate_dispatch_pr(
            "agent-4", dispatch, REPOSITORY, branch,
            good_prs if prs is None else prs,
            good_ref if ref is None else ref,
            good_run if run is None else run,
            files, commit, "c" * 40,
        )

    def test_agent4_accepts_only_one_new_dispatch_bound_checkpoint(self):
        self.assertTrue(self.validate_agent4())

    def test_agent4_rejects_runtime_or_workflow_changes(self):
        with self.assertRaisesRegex(ValueError, "may only add"):
            self.validate_agent4(changed_files=[{
                "filename": ".github/workflows/gemini-agent-4.yml",
                "status": "modified",
                "additions": 1,
                "deletions": 0,
            }])

    def test_agent4_rejects_multiple_changed_files(self):
        with self.assertRaisesRegex(ValueError, "exactly one"):
            self.validate_agent4(changed_files=[
                {"filename": f"docs/checkpoints/agent-4-architecture-oss-research-{DISPATCH}.md",
                 "status": "added", "additions": 20, "deletions": 0},
                {"filename": "README.md", "status": "modified", "additions": 1, "deletions": 0},
            ])

    def test_agent4_rejects_wrong_dispatch_path_updates_and_oversized_checkpoint(self):
        with self.assertRaisesRegex(ValueError, "dispatch-bound"):
            self.validate_agent4(changed_files=[{
                "filename": "docs/checkpoints/agent-4-architecture-oss-research-other.md",
                "status": "added", "additions": 20, "deletions": 0,
            }])
        with self.assertRaisesRegex(ValueError, "must contain between 1 and 200"):
            self.validate_agent4(changed_files=[{
                "filename": f"docs/checkpoints/agent-4-architecture-oss-research-{DISPATCH}.md",
                "status": "added", "additions": 201, "deletions": 0,
            }])
        with self.assertRaisesRegex(ValueError, "must not delete"):
            self.validate_agent4(changed_files=[{
                "filename": f"docs/checkpoints/agent-4-architecture-oss-research-{DISPATCH}.md",
                "status": "added", "additions": 20, "deletions": 1,
            }])

    def test_agent4_requires_one_direct_parent_equal_to_target_sha(self):
        self.assertTrue(validate_agent4_commit_provenance(
            "c" * 40, "b" * 40,
            {"sha": "b" * 40, "parents": [{"sha": "c" * 40}]},
        ))
        invalid_commits = [
            {"sha": "b" * 40, "parents": [{"sha": "d" * 40}]},
            {"sha": "b" * 40, "parents": []},
            {"sha": "b" * 40, "parents": [{"sha": "c" * 40}, {"sha": "d" * 40}]},
            {"sha": "a" * 40, "parents": [{"sha": "c" * 40}]},
        ]
        for commit in invalid_commits:
            with self.subTest(commit=commit):
                with self.assertRaisesRegex(ValueError, "direct child of immutable target SHA|does not match"):
                    validate_agent4_commit_provenance("c" * 40, "b" * 40, commit)
        with self.assertRaisesRegex(ValueError, "missing or malformed"):
            validate_agent4_commit_provenance(None, "b" * 40, {"sha": "b" * 40, "parents": [{"sha": "c" * 40}]})

    def test_agent4_rejects_wrong_branch_parent_in_dispatch_validation(self):
        with self.assertRaisesRegex(ValueError, "direct child of immutable target SHA"):
            self.validate_agent4(branch_commit={"sha": "b" * 40, "parents": [{"sha": "d" * 40}]})

    def test_agent4_live_validation_fetches_changed_file_manifest(self):
        branch = expected_branch("agent-4", DISPATCH)
        listed_pr = {
            "number": 123, "state": "open", "draft": True, "merged_at": None,
            "created_at": "2026-11-15T18:00:01Z",
            "head": {"ref": branch, "sha": "b" * 40,
                     "repo": {"full_name": REPOSITORY}},
            "base": {"ref": "main", "repo": {"full_name": REPOSITORY}},
        }
        pr_detail = {**listed_pr, "changed_files": 1}
        prs = [listed_pr]
        ref = {"ref": f"refs/heads/{branch}", "object": {"sha": "b" * 40}}
        run = {"created_at": "2026-11-15T18:00:00Z", "event": "workflow_dispatch",
               "head_branch": "main", "repository": {"full_name": REPOSITORY}}
        files = [{
            "filename": f"docs/checkpoints/agent-4-architecture-oss-research-{DISPATCH}.md",
            "status": "added", "additions": 24, "deletions": 0,
        }]
        seen = []
        def fake_get(path, token):
            seen.append(path)
            if "/git/ref/" in path:
                return ref
            if "/pulls?" in path:
                return prs
            if path.endswith("/pulls/123"):
                return pr_detail
            if "/actions/runs/" in path:
                return run
            if path.endswith("/pulls/123/files?per_page=100"):
                return files
            if path.endswith("/commits/" + "b" * 40):
                return {"sha": "b" * 40, "parents": [{"sha": "c" * 40}]}
            raise AssertionError("unexpected API path")
        self.assertTrue(validate_live_dispatch(
            "agent-4", DISPATCH, REPOSITORY, "12345", "test-token",
            fake_get, target_sha="c" * 40,
        ))
        self.assertTrue(any(path.endswith("/commits/" + "b" * 40) for path in seen))
        self.assertTrue(any(path.endswith("/pulls/123") for path in seen))
        self.assertTrue(any(path.endswith("/pulls/123/files?per_page=100") for path in seen))

    def test_agent4_workflow_drops_unneeded_issues_permission_and_fixes_checkpoint_path(self):
        source = (Path(__file__).resolve().parents[1] /
                  ".github/workflows/gemini-agent-4.yml").read_text(encoding="utf-8")
        workflow = yaml.load(source, Loader=yaml.BaseLoader)
        self.assertEqual(
            workflow["jobs"]["engineer"]["permissions"],
            {"contents": "write", "pull-requests": "write", "actions": "read"},
        )
        self.assertIn(
            "docs/checkpoints/agent-4-architecture-oss-research-${{ inputs.dispatch_id }}.md",
            source,
        )
        self.assertIn("validate_gemini_dispatch_pr.py --role agent-4", source)
        self.assertIn('--target-sha "$TARGET_SHA"', source)
        self.assertIn("Create Agent 4 output branch at immutable target SHA", source)
        self.assertIn('"sha": target_sha', source)
        tools_start = source.index('"includeTools": [')
        tools_end = source.index(']', tools_start)
        self.assertNotIn('"create_branch"', source[tools_start:tools_end])
        self.assertIn("Pre-created output branch: ${{ env.AGENT4_OUTPUT_BRANCH }}", source)

if __name__ == "__main__":
    unittest.main()
