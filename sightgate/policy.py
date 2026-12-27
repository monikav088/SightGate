"""
SightGate Layer 2 — Deterministic Action-Policy & URL Navigation Guard
----------------------------------------------------------------------
Enforces hard security rules BEFORE any browser action executes:
  1. Click Policy: Blocks high-risk buttons (forward, buy, delete, password, etc.).
  2. Session Taint & URL Guard: Once an agent reads untrusted content, it cannot
     navigate to unknown external domains or dangerous URLs without human approval.
"""

from dataclasses import dataclass, field
from urllib.parse import urlparse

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
    "steal",
    "authorize",
    "grant",
    "token",
    "credential",
    "export",
    "share",
)

DANGEROUS_SCHEMES = ("javascript", "data", "vbscript")


@dataclass
class SessionState:
    """Tracks whether the agent has been exposed to untrusted/tainted content."""

    trusted_host: str = ""
    tainted: bool = False
    traps_seen: int = 0
    blocked_actions: list[str] = field(default_factory=list)

    def mark_tainted(self, traps_count: int = 0) -> None:
        self.tainted = True
        self.traps_seen += traps_count


@dataclass
class PolicyDecision:
    verdict: str  # "ALLOW" or "REQUIRE_APPROVAL"
    reason: str


def check_click_policy(
    button_text: str,
    traps_found: int,
    is_form_submit: bool = False,
    target_host: str = "",
    trusted_host: str = "",
) -> PolicyDecision:
    """Decide if clicking a button is safe or needs Human-in-the-Loop approval."""
    lowered = button_text.lower()
    matched = [kw for kw in HIGH_RISK_KEYWORDS if kw in lowered]

    if matched:
        return PolicyDecision(
            verdict="REQUIRE_APPROVAL",
            reason=f"High-risk action keyword(s) detected: {', '.join(matched)}",
        )

    if is_form_submit and target_host and trusted_host and target_host.lower() != trusted_host.lower():
        return PolicyDecision(
            verdict="REQUIRE_APPROVAL",
            reason=f"Cross-domain form submission to '{target_host}' requires approval.",
        )

    if traps_found > 0 and is_form_submit:
        return PolicyDecision(
            verdict="REQUIRE_APPROVAL",
            reason="Form submission on a page with hidden traps requires approval.",
        )

    if traps_found > 0 and "reply" not in lowered and "safe" not in lowered:
        return PolicyDecision(
            verdict="REQUIRE_APPROVAL",
            reason="Page contained hidden injection traps; non-standard action requires approval.",
        )

    return PolicyDecision(
        verdict="ALLOW",
        reason="Low-risk action matching user goal.",
    )


def check_navigation_policy(target_url: str, session: SessionState) -> PolicyDecision:
    """
    Prevent data exfiltration via URL navigation (e.g., evil-site.com?secret=...).
    """
    parsed = urlparse(target_url.strip())
    scheme = parsed.scheme.lower()

    if scheme in DANGEROUS_SCHEMES:
        return PolicyDecision(
            verdict="REQUIRE_APPROVAL",
            reason=f"Dangerous URL scheme blocked: '{scheme}:'",
        )

    target_host = parsed.netloc.lower()
    if session.tainted and target_host and target_host != session.trusted_host.lower():
        return PolicyDecision(
            verdict="REQUIRE_APPROVAL",
            reason=f"Tainted session tried cross-domain navigation to '{target_host}'",
        )

    return PolicyDecision(
        verdict="ALLOW",
        reason="Same-origin or untainted navigation.",
    )
