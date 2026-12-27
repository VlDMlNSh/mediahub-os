#!/usr/bin/env python3
"""Static, dependency-free verification for the MediaHub AI engineering layer."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
AGENTS = ROOT / ".github" / "agents"
ROUTER = ROOT / ".github" / "ai" / "model-router.yml"
CONTROLLER = ROOT / ".github" / "workflows" / "gemini-batch-dispatch-controller.yml"
FORBIDDEN_DIRECT_WORKFLOWS = (
    ".github/workflows/mediahub-openai-smoke.yml",
    ".github/workflows/mediahub-anthropic-smoke.yml",
    ".github/workflows/mediahub-gemini-smoke.yml",
    ".github/workflows/mediahub-openrouter-smoke.yml",
)
REQUIRED_AGENTS = {
    "mediahub-architect.md": ("State Authority", "machine-checkable acceptance criteria"),
    "mediahub-implementer.md": ("State Authority", "regression"),
    "mediahub-verifier.md": ("independent verifier", "PASS / FAIL / BLOCKED"),
    "mediahub-security.md": ("secrets", "privilege"),
    "mediahub-release.md": ("human production authorization", "rollback"),
}


def fail(message: str) -> None:
    print(f"AI_FACTORY_CHECK=FAIL {message}")
    raise SystemExit(1)


def require(condition: bool, message: str) -> None:
    if not condition:
        fail(message)


for filename, needles in REQUIRED_AGENTS.items():
    path = AGENTS / filename
    require(path.is_file(), f"missing agent file: {path}")
    text = path.read_text(encoding="utf-8")
    for needle in needles:
        require(needle in text, f"{filename}: missing required contract text: {needle}")

require(ROUTER.is_file(), f"AI router policy missing: {ROUTER}")
router_text = ROUTER.read_text(encoding="utf-8")
for needle in (
    "mode: policy_only",
    "direct_provider_api_calls: false",
    "permitted_cloud_agent_transports:",
    "  - .github/workflows/gemini-batch-dispatch-controller.yml",
    "  - .github/workflows/mediahub-fcc-free-claude-worker.yml",
    "permitted_cloud_agent_transport_allowlist_only: true",
    "cloud_claude_runtime: fcc_multi_provider_free",
    "cloud_claude_default_provider: gemini",
    "cloud_claude_gemini_model: gemini-3.5-flash-lite",
    "cloud_claude_openrouter_model_policy: concrete_suffix_free",
    "cloud_claude_transport: .github/workflows/mediahub-fcc-free-claude-worker.yml",
    "cloud_claude_free_only: true",
    "local_claude_runtime: fcc_ollama",
    "local_claude_model: llama3.2:3b",
    "local_claude_host: Voktors-Mini.Dlink",
    "local_claude_only: true",
    "paid_fallback: false",
    "unknown_route_behavior: fail_closed",
    "independent_review_required: true",
    "runtime_qualification_required: true",
    "production_authorization: human",
):
    require(needle in router_text, f"router: missing required policy: {needle}")

for forbidden in (
    "api.openai.com",
    "api.anthropic.com",
    "generativelanguage.googleapis.com",
    "openrouter.ai",
    "OPENAI_API_KEY",
    "ANTHROPIC_API_KEY",
    "GEMINI_API_KEY",
    "OPENROUTER_API_KEY",
    "GEMINI_API_KEY",
    "TABITOKEN_API_KEY",
):
    require(forbidden not in router_text, f"router contains unadmitted provider route or credential name: {forbidden}")

require(CONTROLLER.is_file(), "approved Gemini controller workflow missing")
controller_text = CONTROLLER.read_text(encoding="utf-8")
require("secrets.MEDIAHUB_GITHUB_TOKEN" in controller_text, "controller transport credential binding missing")
require("secrets.MEDIAHUB_DISPATCH_HMAC_KEY" in controller_text, "controller HMAC binding missing")
FCC_CONTROLLER = ROOT / ".github" / "workflows" / "mediahub-fcc-free-claude-worker.yml"
require(FCC_CONTROLLER.is_file(), "approved Claude FCC admission controller workflow missing")
fcc_text = FCC_CONTROLLER.read_text(encoding="utf-8")
for needle in (
    "workflow_dispatch:",
    "inputs.target_sha",
    'SOURCE_REF" == "refs/heads/main"',
    'TRIGGER_ACTOR" == "$REPO_OWNER"',
    'TARGET_SHA" == "$CURRENT_SHA"',
    "vars.MEDIAHUB_ALLOW_FCC_FREE_CLAUDE",
    "vars.MEDIAHUB_GEMINI_FREE_TIER_CONFIRMED",
    "secrets.OPENROUTER_API_KEY",
    "secrets.GEMINI_API_KEY",
    "vars.MEDIAHUB_GEMINI_FREE_TIER_CONFIRMED",
    'model_id="gemini-3.5-flash-lite"',
    'export MODEL="gemini/models/${MODEL_ID}"',
    '"model":"openrouter/free"',
    'endswith(":free")',
    "@anthropic-ai/claude-code@2.1.282",
    "unset ANTHROPIC_API_KEY MODEL_FALLBACKS GOOGLE_API_KEY",
):
    require(needle in fcc_text, f"Claude FCC admission controller missing required gate: {needle}")

for relative in FORBIDDEN_DIRECT_WORKFLOWS:
    require(not (ROOT / relative).exists(), f"unapproved direct-provider workflow still exists: {relative}")

for pattern in (
    r"sk-[A-Za-z0-9_-]{12,}",
    r"Authorization\s*:\s*Bearer",
):
    require(not re.search(pattern, router_text, re.IGNORECASE), f"router contains secret-like material: {pattern}")

print(f"AI_FACTORY_CHECK=PASS agents={len(REQUIRED_AGENTS)} approved_controller_only=true")
