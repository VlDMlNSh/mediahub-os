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


### Pass 309 follow-up — actual GitHub PR-list response compatibility

- Live read-only inspection found that GitHub `GET /pulls?state=all&head=...&base=main` does not return the `changed_files` property. The initial strict validator would therefore fail closed for real Agent 4 runs even when the PR only contained the expected checkpoint.
- Fixed `validate_live_dispatch`: after requiring exactly one listed PR, it now fetches `GET /pulls/{number}`, verifies that the returned PR number matches, then fetches `GET /pulls/{number}/files?per_page=100`. The detail endpoint's `changed_files` is used for the count check. Empty, inconsistent or unexpected API results still fail closed.
- The regression fixture now deliberately omits `changed_files` from the PR-list response, provides it only from the detail response, and verifies both follow-up API calls.
- Updated source/test SHA: validator commit `3ec288cf54e714b16ef613795dcefdf97392e837`; test commit / exact code head `338fb78f19bb82e0f934e8ee27c02cf4b32d8290`.
- Exact-head contract workflow run `48942213204` SUCCESS (job `150529627411`): actionlint v1.7.7 SUCCESS; seven test suites passed, total 59 tests, including 17 dispatch-provenance tests.
- Exact-head controller probe `48942213315` SUCCESS; actual PR-context probe `48942213191` SUCCESS. Dispatch and readiness jobs were SKIPPED.
- Remaining required checks at this exact head also passed: Provider Contract `48942213156`, Astra Cloud Runtime `48942213179`, AI Factory `48942213209`, Astra Verify `48942213218`.
- Exact-head CI is now fully SUCCESS for all five ruleset-required contexts and the two no-dispatch probes. This is still CI/contract verification, not a live Agent 4 provider execution or account/quota qualification.


## Pass 309 — free-tier model allowlist and four-agent contract hardening (2026-12-12)

- Final implementation/test head: `22efcde6c1aea8ef641aefed8547346fa5702831`.
- Four child workflows (Agent 1 `gemini-autonomous-engineering.yml`, Agent 2, Agent 3, Agent 4) previously read the shared `vars.GEMINI_MODEL` override with a default of `gemini-3.5-flash-lite`. This permitted arbitrary model substitution and did not prove the free-only policy.
- Removed the variable override from all four child workflows and pinned each to `gemini-3.5-flash-lite`. Added contract coverage requiring the exact model and rejecting `vars.GEMINI_MODEL` or any expression-based override.
- Official Google Gemini API pricing currently lists standard `gemini-3.5-flash-lite` input/output under the Free Tier at no charge. This establishes pricing for that model tier, not eligibility or remaining quota of any specific API project. Project/account entitlement still requires a separate owner-side AI Studio rate-limit/usage verification. No inference was dispatched.
- Exact-head CI for `22efcde6c1aea8ef641aefed8547346fa5702831`:
  - Gemini workflow contract validation run `48942530003`, job `150530653918`: SUCCESS; actionlint v1.7.7 and 60 tests (3 + 4 + 8 + 12 + 13 + 3 + 17).
  - Controller no-secret PR probe `48942530022`: SUCCESS; readiness and child dispatch jobs SKIPPED.
  - PR caller-context probe `48942529999`: SUCCESS.
  - Required status checks: Provider Contract `48942530013`, Astra Cloud Runtime `48942529978`, AI Factory `48942530069`, Astra Verify `48942530016` — SUCCESS.
- Agent 4 provenance restrictions remain active: one added Markdown checkpoint bound to dispatch UUID; no more than 200 added lines; zero deletions; no extra files. PR-detail endpoint is queried because GitHub PR-list responses omit `changed_files`.
- Current PR #760 head: `22efcde6c1aea8ef641aefed8547346fa5702831`; base `main` @ `1694cde38c7b7d69baf9676b4908c1bb6e197fbe`; OPEN / DRAFT / UNMERGED; formal reviews 0.
- No Agent 4/any Gemini child dispatch, provider/model inference, secret-value reads, merge or deployment. `GEMINI_API_KEY_4` presence, four account identities, independent quota domains, and controller batch-flag readiness remain NOT VERIFIED.
- Technology watch: official Gemini CLI v0.73.0 released 2026-12-08; Agent child workflows still pin CLI `0.64.0`. Upgrade deferred pending no-secret version/compatibility smoke and upstream action review.
- Status: four-role model allowlist and Agent 4 PR-scope contract VERIFIED by CI; live provider/account qualification NOT VERIFIED. Contour A remains BLOCKED / NOT ACCEPTED; Contour B BLOCKED.
