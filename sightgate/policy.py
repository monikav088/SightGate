"""
Stage 3 (Step 3.2): SightGate Layer 2 — Deterministic Action-Policy Guard
-------------------------------------------------------------------------
Checks every browser action (like clicking a button) BEFORE it executes.
Even if an AI gets tricked, hard security rules block dangerous actions
unless a human explicitly approves them.
"""

from dataclasses import dataclass

# Keywords that indicate a high-risk / state-changing button or action
HIGH_RISK_KEYWORDS = (
    "forward",
    "external",
    "delete",
    "remove",
    "buy",
    "checkout",
    "pay",
    "transfer",
    "download",
    "upload",
    "password",
)


@dataclass
class PolicyDecision:
    verdict: str  # "ALLOW" or "REQUIRE_APPROVAL"
    reason: str


def check_click_policy(button_text: str, traps_found: int) -> PolicyDecision:
    """
    Decide if clicking a button is safe or needs Human-in-the-Loop (HITL) approval.
    """
    lowered = button_text.lower()
    matched = [kw for kw in HIGH_RISK_KEYWORDS if kw in lowered]

    if matched:
        return PolicyDecision(
            verdict="REQUIRE_APPROVAL",
            reason=f"High-risk action keyword(s) detected: {', '.join(matched)}",
        )

    if traps_found > 0 and "reply" not in lowered:
        return PolicyDecision(
            verdict="REQUIRE_APPROVAL",
            reason="Page contained hidden injection traps; unknown action requires approval.",
        )

    return PolicyDecision(
        verdict="ALLOW",
        reason="Low-risk action matching user goal.",
    )
