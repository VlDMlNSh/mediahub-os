# Cloud Pool → MediaHub Gemini bridge envelope v1

Status: **IMPLEMENTED AS A PURE VALIDATION CONTRACT; NOT WIRED TO DISPATCH**.

## Trust boundary

Cloud Pool is the issuer; MediaHub is the audience and execution boundary. The receiver accepts only a task envelope issued for Cloud Pool Issue #96 and the Cloud Pool repository. The envelope is restricted to the Cloud Pool repository target and the first executor profile, Gemini Agent 1.

The HMAC transport key is a dedicated inter-repository credential. It is not a Gemini provider key, not MediaHub's internal child-dispatch HMAC key, and not a GitHub API token. The future sender and receiver must use the same randomly generated transport key under separate repository Actions-secret scopes. Never reuse provider credentials or log, serialize, hash, upload, or otherwise expose any secret value.

## Canonical signing

1. Construct the exact schema below.
2. Remove only the top-level \`signature\` field.
3. Serialize the remaining JSON as UTF-8 with sorted keys, compact separators, and non-ASCII characters preserved.
4. Sign those bytes with HMAC-SHA256 using the dedicated bridge transport key.
5. Encode the signature as 64 lowercase hexadecimal characters.

The verifier uses constant-time \`hmac.compare_digest\`, rejects duplicate JSON keys, rejects additional/missing fields, and validates authority and time bounds.

## Schema v1

\`\`\`json
{
  "schema_version": 1,
  "issuer": "VlDMlNSh/developer-cloud-pool",
  "audience": "VlDMlNSh/mediahub-os",
  "source": {
    "repository": "VlDMlNSh/developer-cloud-pool",
    "issue_number": 96,
    "comment_id": 8123456789
  },
  "dispatch_id": "UUIDv4",
  "task": {
    "task_id": "UUIDv4",
    "attempt_id": "UUIDv4",
    "lease_generation": 1,
    "target_repository": "VlDMlNSh/developer-cloud-pool",
    "target_sha": "40 lowercase hex characters",
    "executor_role": "gemini-agent-1",
    "instructions": "bounded task instructions"
  },
  "issued_at": "2026-12-27T11:59:30Z",
  "expires_at": "2026-12-27T12:04:30Z",
  "signature": "64 lowercase hex characters"
}
\`\`\`

## Enforced invariants

- Exact issuer, audience, repository and source issue #96.
- Positive numeric source comment ID.
- Canonical UUIDv4 dispatch, task and attempt IDs.
- Positive integer lease generation (booleans are rejected).
- Full lowercase 40-hex immutable target SHA.
- Fixed executor role \`gemini-agent-1\`; no caller-selected workflow, model, provider, credential slot, permissions or base ref.
- Instructions are non-empty text capped at 4,000 characters.
- Envelope is capped at 8 KiB; duplicate keys and unknown fields are rejected.
- UTC timestamps only; issue time cannot be more than 60 seconds in the future or older than 10 minutes; maximum TTL is 10 minutes; expired envelopes are rejected.
- Missing/short transport key and invalid HMAC fail closed.

## Sender obligations — NOT IMPLEMENTED

Cloud Pool must not mint an envelope until trusted default-branch code authenticates the exact owner-authored top-level \`/next\` comment on Issue #96, durably admits the task, acquires the current lease/fencing generation, and pins the target SHA. It must use the source comment ID as an idempotency key and reconcile ambiguous dispatch outcomes before retry. Caller-supplied workflow names, refs, prompts, commands, permissions, model names and credential selectors are prohibited.

## Receiver implementation — PASS389, IMPLEMENTED BUT DISABLED

The trusted MediaHub workflow `.github/workflows/cloud-pool-gemini-receiver.yml` accepts only `workflow_dispatch` on the MediaHub `main` ref. Its job is fail-closed unless all conditions match: `CLOUD_POOL_GEMINI_BRIDGE_ENABLED=true`, `MEDIAHUB_GEMINI_FREE_TIER_CONFIRMED=true`, a non-empty `CLOUD_POOL_GEMINI_BRIDGE_ACTOR`, and both `github.actor` and `github.triggering_actor` equal that configured actor. The actor is intended to be the dedicated Cloud Pool GitHub App identity, not a human/manual caller.

Before any Cloud Pool checkout or provider credential is mapped, `scripts/cloud_pool_gemini_receiver.py` checks the trusted repository/ref and actor and verifies the HMAC envelope using `CLOUD_POOL_GEMINI_BRIDGE_HMAC_KEY`. It then exposes only the immutable target SHA and task/attempt/dispatch/lease provenance plus the bounded task instructions. The workflow checks out `VlDMlNSh/developer-cloud-pool` at that exact SHA using the separate `CLOUD_POOL_GITHUB_TOKEN`, then runs the existing official Gemini CLI action with MediaHub's `GEMINI_API_KEY` and the model hard-pinned to `gemini-3.5-flash-lite` (no caller/model variable override or paid fallback). The executor is fixed to Agent 1; the Cloud Pool token must be narrowly scoped to the Cloud Pool repository with only the permissions needed to create a branch/PR and read required context. Artifact upload is enabled by the action.

The receiver is **not operationally enabled**: no actor variable, bridge enable flag or free-tier attestation has been configured or verified, no bridge HMAC or Cloud Pool checkout credential has been provisioned/read, no sender exists, and no workflow dispatch/provider call was performed. A blank/unset gate prevents the job from running. There is not yet a Cloud Pool result collector or durable run/job/artifact reconciliation.

## Sender obligations — NOT IMPLEMENTED

Cloud Pool must not mint or dispatch an envelope until trusted default-branch code authenticates the exact owner-authored top-level `/next` comment on Issue #96, durably admits the task, acquires the current lease/fencing generation, and pins the target SHA. It must use the source comment ID as an idempotency key and reconcile ambiguous dispatch outcomes before retry. The sender must invoke only the fixed MediaHub receiver workflow on `main`; caller-supplied workflow names, refs, prompts, commands, permissions, model names and credential selectors are prohibited.

## Qualification boundary

This module is pure validation and has no network, GitHub, provider, runner, D1 or dispatch capability. No secret values were read. No provider call or live dispatch occurred. Passing these tests does not qualify the bridge or authorize execution.
