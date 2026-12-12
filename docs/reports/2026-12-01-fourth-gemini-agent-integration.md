# Four-account Gemini agent extension — Contour A

**Date:** 2026-12-01
**Status:** IMPLEMENTED IN DRAFT BRANCH / NOT QUALIFIED / NOT DISPATCHED
**Target:** MediaHub OS main `1694cde38c7b7d69baf9676b4908c1bb6e197fbe`
**Branch:** `feat/gemini-fourth-account-agent-2026-12-01`

## Purpose
Add a fourth independently routed Gemini child role to the existing signed GitHub Actions controller, as requested by the owner. This is Contour A transport/engineering support only; no Contour B product work.

## Role and credential map
| Agent | Role | Secret reference |
|---|---|---|
| 1 | Bounded implementation | `GEMINI_API_KEY` |
| 2 | Contract and test verification | `GEMINI_API_KEY_2` |
| 3 | Security and provenance audit | `GEMINI_API_KEY_3` |
| 4 | Architecture and OSS reuse research | `GEMINI_API_KEY_4` |

The owner reports four Gemini API keys from distinct accounts. Source currently confirms explicit workflow mappings for Agents 1–3. Agent 4 is added with a dedicated `GEMINI_API_KEY_4` mapping and a fail-closed non-empty preflight. The existence of that Actions Secret, the actual account identity behind each key, separate upstream quota domains, and live validity are NOT VERIFIED by this pass. No secret values were read.

## Implementation
- Controller `agents` mode now defines four signed child tasks on the same immutable target SHA and still monitors every dispatch/run/job/artifact fail-closed.
- New `.github/workflows/gemini-agent-4.yml` is adapted from the existing HMAC-authorized Agent 3 workflow, with a unique Agent 4 role, branch prefix, provenance validation and a dedicated credential slot.
- Agent 4 is limited to OSS reuse research, license/maintenance/security evidence, integration fit and bounded documentation/PR output. It does not merge, deploy, invoke additional providers, install packages or edit runtime/controller code.
- Dispatch PR-path filters, the non-launching caller-context probe, workflow actionlint list and contract test fixtures now include Agent 4.
- `scripts/validate_gemini_dispatch_pr.py` accepts the new UUIDv4-bound Agent 4 branch prefix.

## Reuse First
Adapt the existing HMAC-authorized Agent 3 child workflow and current controller transport. No new dependency, orchestration service, broker, database, or runner type is introduced.

## Security and verification boundary
- Child HMAC verification remains before the provider job.
- The controller owns the GitHub transport token; child workflows do not inherit it.
- Agent 4 credential is only mapped to the Agent 4 provider action and a presence-only preflight. It is not printed or passed to other agents.
- GitHub Actions secret metadata/account separation was not available through the read interface. Treat these as NOT VERIFIED until a metadata-only owner-side read-back and authorized qualification.
- Gemini dispatch remains NOT RUN: existing Bootstrap gates (independent security review, exact-main CI, secret/variable metadata and least-privilege scope, effective governance, trusted-main no-secret probe acceptance) are not evidenced closed here.
- No provider calls, secret reads, deployment, merge or Contour A qualification occurred.

## Validation
- Static code changes and workflow/test wiring are included in this draft PR.
- Unit/contract tests and actionlint: pending GitHub Actions on this PR; NOT RUN locally in this pass.
- Exact-head CI, formal review and independent security review: pending / NOT VERIFIED.

Canonical MediaHub map: https://github.com/VlDMlNSh/mediahub-os/blob/docs/mediahub-chat-tree-map-20261012/docs/architecture/MEDIAHUB-CHAT-TREE-MAP.md


## Pass 309 — dispatch PR scope hardening and exact-head verification (2026-12-12)

- Reviewed immutable base `main` SHA: `1694cde38c7b7d69baf9676b4908c1bb6e197fbe`.
- Updated implementation head: `936701f456f260dde3e77c6c28d88c5626121183`.
- Security finding: the original Agent 4 child job exposed `issues: read` although the configured GitHub MCP allowlist and provenance validator do not need it; the post-run validator checked branch/PR identity but did not enforce the Agent 4 documentation-only scope.
- Remediation:
  - Removed the unused `issues: read` permission. Agent 4 job retains only `contents: write`, `pull-requests: write`, and `actions: read` for branch/file creation, draft PR creation, and own-run provenance lookup.
  - Extended `validate_gemini_dispatch_pr.py` so Agent 4 must create exactly one new file at `docs/checkpoints/agent-4-architecture-oss-research-<dispatch UUID>.md`.
  - Enforced PR `changed_files == 1`, one-file API manifest, exact dispatch-bound path, `status == added`, 1–200 added lines, and zero deletions. Runtime, workflow, source, migration, extra-file and update attempts fail closed.
  - Added negative and positive unit fixtures, including the live API file-manifest lookup path.
- Exact-head CI for `936701f456f260dde3e77c6c28d88c5626121183`:
  - Gemini workflow contract validation run `48942013266`: SUCCESS; job `150528979461`.
  - actionlint `v1.7.7`: SUCCESS.
  - Test suites: 3 + 4 + 7 + 12 + 13 + 3 + 17 = 59 tests, all SUCCESS. Agent 4 provenance suite: 17 tests.
  - Controller PR probe run `48942013227`: SUCCESS; non-launching probe and context assertion passed; readiness and dispatch jobs SKIPPED.
  - Other required checks: AI Factory `48942013250`, Provider Contract `48942013248`, Astra Verify `48942013288`, Astra Cloud Runtime `48942013220` — SUCCESS.
  - Additional PR caller-context probe `48942013237`: SUCCESS.
- PR #760 remains OPEN / DRAFT / UNMERGED; formal reviews: 0. No Agent 4 dispatch, no Gemini invocation, no provider request, no secret value read, no merge or deployment.
- Credential metadata, presence of `GEMINI_API_KEY_4`, distinct upstream account identity and quota separation remain NOT VERIFIED. The controller's batch flag/secret readiness metadata was not read; dispatch remains disabled.
- Trusted-main no-secret probe is still NOT RUN in this pass. The successful probe was attached to the PR merge ref and correctly verified that a PR controller is untrusted.
- Technology watch: official Gemini CLI stable v0.73.0 was released on 2026-12-08, while the Agent 4 profile remains pinned to v0.64.0. The release includes MCP OAuth origin-consistency and shell-wrapper policy hardening. Do not silently bump: run a no-secret compatibility/install smoke and review action compatibility before changing the pin. Source: https://geminicli.com/docs/changelogs/latest/
- Reuse decision: ADAPT the existing signed Agent 3 child workflow and controller transport; no new dependency, broker, scheduler or runner type.
- Status: Agent 4 PR contract/code checks VERIFIED; Agent 4 runtime/credential identity NOT QUALIFIED; Contour A remains BLOCKED / NOT ACCEPTED; Contour B remains BLOCKED.
