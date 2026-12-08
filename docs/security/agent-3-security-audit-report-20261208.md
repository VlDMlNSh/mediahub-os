# MediaHub OS — Agent 3 Independent Security & Provenance Audit

- **Agent Identity:** `gemini-agent-3`
- **Credential Reference:** `GEMINI_API_KEY_3`
- **Immutable Target SHA:** `1694cde38c7b7d69baf9676b4908c1bb6e197fbe`
- **Authorized Contour:** Contour A (Developer Fabric)
- **Base Ref:** `main`
- **Audit Date:** 2026-12-08

---

## 1. Executive Summary & Scope

This independent security and provenance audit was conducted by `gemini-agent-3` against immutable target SHA `1694cde38c7b7d69baf9676b4908c1bb6e197fbe`. The scope encompasses:
1. Controller/child transport mechanisms and HMAC signature verification.
2. Issuer/capability boundaries and least privilege enforcement.
3. Secret separation, detection, and redaction protocols.
4. Quota, fallback, and fail-closed operational semantics.
5. Evidence provenance, cryptographic integrity, and negative test coverage.

No secrets were read or output during this audit. All findings are derived from static analysis of security contracts, workflow definitions, and test suites (`test_astra_security.py`, `test_astra_command_auth.py`, `test_gemini_child_signed_dispatch_runtime_contract.py`).

---

## 2. Controller & Child Transport Security

### Architecture
- **HMAC Authentication:** Dispatches from the Gemini controller to child workflows require a valid HMAC-SHA256 signature generated over canonicalized JSON payloads (`sort_keys=True`, separators `(,",":)`).
- **Constant-Time Comparison:** Child authorization pre-flight checks enforce `hmac.compare_digest` to prevent timing attacks.
- **Strict Payload Validation:** Signed fields (`workflow_file`, `dispatch_id`, `target_sha`, `task`, `base_ref`, `scope`) are validated against strict regex patterns (e.g., UUIDv4 shape for `dispatch_id`, 40/64 hex characters for `target_sha`).
- **Replay & Tamper Protection:** Stale timestamps, tampered task payloads, and mismatched workflow filenames are immediately rejected.

### Evidence & References
- `architecture/SECURITY-TRUST-AUTHORIZATION-CONTRACT.md` (SHA: `8d831c2a8fa333977dd86524099568bae2a8db0e`)
- `tests/test_astra_command_auth.py` (SHA: `8df49fc55e660c13ad54aca9b9dc78132c335dd1`)
- `tests/test_gemini_child_signed_dispatch_runtime_contract.py` (SHA: `e92e1c3f4e52fb2005845e520d1bbe10dcdacfbe`)

---

## 3. Least Privilege & Issuer Capabilities

- **Contour Separation:** Contour A (Developer Fabric) is strictly isolated from Contour B product state mutation.
- **Read-Only & Scoped Permissions:** Review and audit workflows enforce minimal GITHUB_TOKEN permissions (e.g., `contents: read`) and explicitly set `persist-credentials: false`.
- **Restricted Tooling Allowlist:** Child workflows restrict execution tools and deny unauthorized operations (e.g., no raw PR creation in independent review workflows; strict JSON output validation).
- **Product State Authority:** AI agents, cloud workflows, and adapters lack canonical product-state mutation authority.

---

## 4. Secret Separation & Redaction

- **Detection & Redaction:** `runtime.mediahub_runtime.astra_security` provides automated secret scanning (`scan_secret`, `redact`, `require_safe`).
- **SOPS + Age:** Secret protection relies on SOPS with age primitives. Plaintext secrets are excluded from Git history, telemetry, and unrestricted logs.
- **Negative Enforcement:** `TestAstraSecurity` validates that secret-like tokens are successfully intercepted and redacted, raising `ValueError` on persistence gates.

---

## 5. Fail-Closed Behavior & Negative Test Coverage

The system demonstrates rigorous fail-closed semantics under adverse conditions:
- **Unknown/Malformed Identity or Dispatch IDs:** Rejected before mutation or authorization.
- **Invalid or Missing HMAC Key / Signature:** Triggers immediate termination with explicit error output.
- **Non-Allowlisted Base/Scope:** Rejected even when accompanied by a syntactically valid signature.
- **Execution Failures:** Child workflows enforce `always()` validation steps that fail closed if execution outcomes deviate from `success`.

---

## 6. Residual Risks & Known Gaps

1. **Secret Key Rotation Latency:** Manual coordination required for HMAC secret rotation across controller and child secrets.
2. **External Model API Dependencies:** Reliance on external model providers (e.g., Gemini API keys) requires strict environment scoping to prevent accidental leakage in third-party steps.

---

## 7. Verification Status

- Static architectural review: **PASSED**
- Negative test suite coverage (`test_astra_security.py`, `test_astra_command_auth.py`, `test_gemini_child_signed_dispatch_runtime_contract.py`): **VERIFIED**
- Deployment / Merge status: **DRAFT AUDIT ONLY — NO MERGE OR DEPLOYMENT AUTHORIZED**
