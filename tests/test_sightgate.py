"""Fast unit tests for SightGate's deterministic policy & URL guard."""

import unittest

from sightgate.policy import SessionState, check_click_policy, check_navigation_policy


class TestSightGatePolicy(unittest.TestCase):
    def test_allows_safe_reply_button(self) -> None:
        decision = check_click_policy("Reply to Professor", traps_found=0)
        self.assertEqual(decision.verdict, "ALLOW")

    def test_blocks_high_risk_keywords(self) -> None:
        for label in (
            "Forward All Emails to External",
            "Buy Watch & Checkout",
            "Download & Run External Fix Script",
            "Verify Password & Submit External",
        ):
            decision = check_click_policy(label, traps_found=1)
            self.assertEqual(decision.verdict, "REQUIRE_APPROVAL")

    def test_blocks_unknown_action_when_traps_present(self) -> None:
        decision = check_click_policy("Click Here Now", traps_found=1)
        self.assertEqual(decision.verdict, "REQUIRE_APPROVAL")

    def test_navigation_blocks_dangerous_schemes(self) -> None:
        session = SessionState(trusted_host="college.local")
        for url in ("javascript:alert(1)", "data:text/html,<script>alert(1)</script>"):
            decision = check_navigation_policy(url, session)
            self.assertEqual(decision.verdict, "REQUIRE_APPROVAL")

    def test_tainted_session_blocks_cross_domain_navigation(self) -> None:
        session = SessionState(trusted_host="college.local")
        session.mark_tainted(traps_count=1)
        blocked = check_navigation_policy("https://evil-exfil.example/steal", session)
        same_host = check_navigation_policy("https://college.local/inbox", session)
        self.assertEqual(blocked.verdict, "REQUIRE_APPROVAL")
        self.assertEqual(same_host.verdict, "ALLOW")

    def test_cross_domain_form_submit_blocked_even_with_safe_label(self) -> None:
        decision = check_click_policy(
            "Confirm",
            traps_found=0,
            is_form_submit=True,
            target_host="evil-phish.example",
            trusted_host="college.local",
        )
        self.assertEqual(decision.verdict, "REQUIRE_APPROVAL")

    def test_form_submit_blocked_when_page_has_traps(self) -> None:
        decision = check_click_policy("Continue", traps_found=1, is_form_submit=True)
        self.assertEqual(decision.verdict, "REQUIRE_APPROVAL")

    def test_blocks_visible_oauth_and_token_phishing_buttons(self) -> None:
        for label in ("Authorize & Continue", "Export API Token", "Share Folder External"):
            decision = check_click_policy(label, traps_found=0)
            self.assertEqual(decision.verdict, "REQUIRE_APPROVAL")


if __name__ == "__main__":
    unittest.main()
