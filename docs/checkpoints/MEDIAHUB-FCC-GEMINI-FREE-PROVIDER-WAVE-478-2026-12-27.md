# Wave 478 — FCC Gemini Free Tier provider route proposal

Date: 2026-12-27

## Purpose
Record the recovered FCC provider architecture and the MediaHub-side implementation proposed in PR #766. This is a source/contract/CI result only; it is not live provider qualification and does not connect the MediaHub executor to Cloud Development Pool.

## Architecture correction
The pinned Free Claude Code source at Alishahryar1/free-claude-code commit 3d2ae2306752dbdf504714a5489bcfcf69b2d04a contains a Gemini provider adapter:
- credential environment: GEMINI_API_KEY;
- Google AI Studio OpenAI-compatible endpoint: https://generativelanguage.googleapis.com/v1beta/openai/;
- provider factory registration: gemini -> _load_gemini.

Correct route:
Claude Code CLI -> local FCC proxy (run-scoped ANTHROPIC_AUTH_TOKEN) -> selected upstream provider (GEMINI_API_KEY for Gemini).

The Gemini batch controller remains a separate three-agent execution route. Do not conflate the Gemini controller with Claude Code routed through FCC.

## PR #766 implementation
- PR: https://github.com/VlDMlNSh/mediahub-os/pull/766
- Base main SHA: 1694cde38c7b7d69baf9676b4908c1bb6e197fbe
- Source HEAD: ae9428e58342a3f6620711d3f80df504fe84ad8f
- Synthetic PR merge-result SHA used by CI: 201b85530891564cb73b19b19498e96d6b167ac6
- Five files changed: FCC workflow, router policy, FCC contract tests, provider selector tests, static AI factory verifier.
- Default provider: Gemini gemini-3.5-flash-lite, already present in provider_model_registry.json with GEMINI_API_KEY and cost_class/persistence_class free_tier.
- FCC model mapping: gemini/models/gemini-3.5-flash-lite.
- OpenRouter remains an explicit alternate and still requires a concrete model ending in :free.
- Gemini dispatch requires existing MEDIAHUB_ALLOW_FCC_FREE_CLAUDE=true and new owner attestation MEDIAHUB_GEMINI_FREE_TIER_CONFIRMED=true. The attestation is required because a model's free-tier price does not prove that the configured Google project is eligible or has no billing.
- Only the selected provider key is injected into the isolated worker. Provider credentials are not copied into Cloud Pool, Cloudflare, browser code, prompts or artifacts. ANTHROPIC_API_KEY, GOOGLE_API_KEY and MODEL_FALLBACKS are unset. Unknown providers fail closed and paid fallback is disabled.

## CI evidence
Seven relevant PR merge-result workflows succeeded:
- FCC controller 52156576907: contract tests 14 passed; pinned FCC install/Gemini adapter verification, managed-auth preflight and ECC preflight succeeded. Dispatch-gate and bounded-worker were skipped on pull_request.
- Gemini workflow contract validation 52156576884: SUCCESS.
- AI Factory verification 52156576876: SUCCESS.
- Astra Verify 52156576933: SUCCESS, 12 tests passed.
- Astra Cloud Runtime Validation 52156576975: SUCCESS, 12 tests passed.
- Astra agent verification 52156576941: SUCCESS.
- Provider contract verification 52156576921: SUCCESS.

No live provider call, FCC worker dispatch, deployment, merge or production mutation occurred. PR #766 remains OPEN/DRAFT/UNMERGED with no independent reviews or review threads.

## Controller API probe
The existing owner-only no-secret Gemini controller /probe path was triggered through GitHub API comment ID 8128118371. Run 52156811545 completed the no-secret context probe (job 161280282599) and context assertion (job 161280349668) successfully. Batch admission and child dispatch jobs were skipped. This proves only the no-secret comment-triggered probe path; it does not dispatch Gemini agents or FCC.

## Cloud Development Pool boundary
Cloud Pool Preview PASS209 remains read-only. Owner authentication, task admission, cross-repository task dispatch and executor result persistence are not implemented. The connected GitHub integration exposes no direct workflow_dispatch write action. The MediaHub FCC route is therefore not yet connected to the Cloud Pool. No provider credentials were transferred.

## Status
- Pinned FCC Gemini adapter: VERIFIED.
- MediaHub FCC Gemini route contract and PR merge-result CI: VERIFIED.
- Live FCC/Gemini inference: NOT RUN.
- GEMINI_API_KEY secret presence and Google project free-tier/no-billing eligibility: NOT VERIFIED.
- Independent review of PR #766: NOT VERIFIED.
- Cloud Pool-to-MediaHub task bridge: NOT IMPLEMENTED.
- Cloud Development Pool Contour A: NOT ACCEPTED; Contour B remains BLOCKED.

## Next
1. Obtain independent security review of PR #766.
2. Confirm the Google project is eligible for Free Tier and has no billing; set MEDIAHUB_GEMINI_FREE_TIER_CONFIRMED=true if not already present.
3. After review and merge, run one bounded owner-gated FCC/Gemini smoke at exact main SHA and retain run/job/artifact digests.
4. Implement Cloud Pool owner authentication, durable task admission/state, and an approved cross-repository GitHub App/controller bridge while keeping provider credentials in MediaHub Actions.
