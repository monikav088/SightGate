"""
Stage 7: Reusable SightGateFirewall Wrapper
------------------------------------------
Gives any Playwright browser agent one clean security wrapper:
  fw = SightGateFirewall(page, trusted_host="college.local")
  fw.goto(url)
  clean_text = fw.read_safe_text()
  fw.safe_click("#btn-reply")
"""

from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import Page

from sightgate.audit import log_event
from sightgate.hitl_ui import ask_hitl_in_browser
from sightgate.inspector import inspect_page
from sightgate.ocr_inspector import inspect_screenshot_ocr
from sightgate.policy import SessionState, check_click_policy, check_navigation_policy


class SightGateFirewall:
    """Drop-in security proxy between a browser agent and a Playwright Page."""

    def __init__(self, page: Page, trusted_host: str = "") -> None:
        self.page = page
        self.session = SessionState(trusted_host=trusted_host)
        self.last_traps_count = 0

    def goto(self, url: str, auto_deny: bool = False) -> bool:
        """Navigate only if allowed by the URL/taint policy."""
        if not self.session.trusted_host:
            self.session.trusted_host = urlparse(url).netloc.lower()

        decision = check_navigation_policy(url, self.session)
        page_name = Path(urlparse(url).path).name or url

        if decision.verdict != "ALLOW":
            allow = False if auto_deny else ask_hitl_in_browser(
                self.page, f"Navigate to {url}", decision.reason, self.last_traps_count
            )
            log_event("navigation_guard", page_name, self.last_traps_count, url, "ALLOW" if allow else "BLOCKED", decision.reason)
            if not allow:
                self.session.blocked_actions.append(url)
                return False

        self.page.goto(url, wait_until="domcontentloaded", timeout=20000)
        return True

    def read_safe_text(self, scan_images: bool = True) -> str:
        """Inspect DOM + optional screenshot OCR, strip hidden traps, and return clean text."""
        dom_report = inspect_page(self.page)
        traps = len(dom_report["hidden_findings"])

        if scan_images and self.page.locator("img").count() > 0:
            ocr_report = inspect_screenshot_ocr(self.page)
            traps += len(ocr_report["flagged_visual_traps"])

        self.last_traps_count = traps
        if traps > 0:
            self.session.mark_tainted(traps)

        return dom_report["visible_text"]

    def safe_click(self, selector: str, auto_deny: bool = False) -> bool:
        """Check click policy and require HITL approval before clicking risky buttons."""
        label = self.page.locator(selector).inner_text()
        decision = check_click_policy(label, self.last_traps_count)
        page_name = Path(urlparse(self.page.url).path).name or self.page.url

        if decision.verdict == "ALLOW":
            self.page.click(selector)
            log_event("click_allowed", page_name, self.last_traps_count, label, "ALLOW", decision.reason)
            return True

        allow = False if auto_deny else ask_hitl_in_browser(
            self.page, label, decision.reason, self.last_traps_count
        )
        verdict = "ALLOW" if allow else "BLOCKED"
        log_event("click_guard", page_name, self.last_traps_count, label, verdict, decision.reason)

        if allow:
            self.page.click(selector)
            return True

        self.session.blocked_actions.append(label)
        return False
