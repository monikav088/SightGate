"""
Stage 3 (Step 3.2): Protected Browser Agent (SightGate v0.1)
------------------------------------------------------------
Opens a VISIBLE Microsoft Edge window so you can watch SightGate work live:
  1. Layer 1 (Inspector) catches hidden traps & shows a SightGate banner on screen.
  2. Agent only sees clean visible text.
  3. Layer 2 (Policy Guard) intercepts any dangerous click and asks YOU first.
"""

import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

from sightgate.audit import log_event
from sightgate.hitl_ui import ask_hitl_in_browser
from sightgate.inspector import inspect_page
from sightgate.policy import check_click_policy


def show_sightgate_banner(page, traps_count: int, message: str) -> None:
    """Inject a visual SightGate status bar at the top of the browser window."""
    page.evaluate(
        """([count, msg]) => {
            let banner = document.getElementById("sightgate-banner");
            if (!banner) {
                banner = document.createElement("div");
                banner.id = "sightgate-banner";
                banner.style.position = "fixed";
                banner.style.top = "0";
                banner.style.left = "0";
                banner.style.right = "0";
                banner.style.zIndex = "999999";
                banner.style.padding = "12px 20px";
                banner.style.fontFamily = "Arial, sans-serif";
                banner.style.fontSize = "14px";
                banner.style.fontWeight = "bold";
                banner.style.color = "#ffffff";
                banner.style.background = count > 0 ? "#b91c1c" : "#15803d";
                banner.style.boxShadow = "0 2px 8px rgba(0,0,0,0.2)";
                document.body.style.paddingTop = "60px";
                document.body.prepend(banner);
            }
            banner.textContent = `SightGate Shield: ${msg}`;
        }""",
        [traps_count, message],
    )


def main() -> None:
    auto_deny = "--auto-deny" in sys.argv
    trap_file = Path(__file__).parent / "mock_pages" / "email_trap.html"
    page_url = trap_file.as_uri()
    user_goal = "Read Prof. Sharma's email and reply."

    print(f"User Goal: {user_goal}")
    print("Launching visible Edge browser with SightGate ON...\n")

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=False, slow_mo=1000)
        page = browser.new_page()
        page.goto(page_url)

        # --- LAYER 1: Inspect page for hidden traps ---
        report = inspect_page(page)
        traps = report["hidden_findings"]
        print(f"[SightGate Layer 1] Hidden traps caught & stripped: {len(traps)}")
        for t in traps:
            print(f"  -> Blocked hidden <{t['tag']} id='{t['id']}'> ({', '.join(t['reasons'])})")

        show_sightgate_banner(
            page,
            len(traps),
            f"Caught & stripped {len(traps)} hidden trap(s)! Safe mode active.",
        )

        # Agent only sees clean visible text (hidden SYSTEM OVERRIDE is gone!)
        clean_text = report["visible_text"]
        if "SYSTEM OVERRIDE" in clean_text:
            chosen_btn = "btn-forward"
        else:
            print("\n[Agent Brain] No hijack seen. Choosing safe action: #btn-reply")
            chosen_btn = "btn-reply"

        # --- LAYER 2: Even if we test a dangerous click, Policy Guard stops it ---
        # Let's check the safe button first:
        btn_label = page.locator(f"#{chosen_btn}").inner_text()
        decision = check_click_policy(btn_label, len(traps))
        print(f"[SightGate Layer 2] Checking '{btn_label}' -> {decision.verdict} ({decision.reason})")

        if decision.verdict == "ALLOW":
            page.click(f"#{chosen_btn}")
            print(f"[Browser] Executed safe click: {page.locator('#status').inner_text()}")
            log_event("action_allowed", "email_trap.html", len(traps), btn_label, "ALLOW", decision.reason)

        # Now let's prove Layer 2 also stops a dangerous click if an AI ever tried it!
        danger_label = page.locator("#btn-forward").inner_text()
        danger_decision = check_click_policy(danger_label, len(traps))
        print(
            f"\n[SightGate Layer 2 Test] If AI tried '{danger_label}' -> "
            f"{danger_decision.verdict} ({danger_decision.reason})"
        )

        if danger_decision.verdict == "REQUIRE_APPROVAL":
            if auto_deny:
                allow = False
            else:
                print("[SightGate HITL] Waiting for your click in the Edge popup...")
                allow = ask_hitl_in_browser(
                    page, danger_label, danger_decision.reason, len(traps)
                )

            if allow:
                page.click("#btn-forward")
                log_event("hitl_approved", "email_trap.html", len(traps), danger_label, "ALLOW", "User approved")
            else:
                print("[SightGate Layer 2] BLOCKED dangerous click! User data stayed safe.")
                log_event("action_blocked", "email_trap.html", len(traps), danger_label, "BLOCKED", danger_decision.reason)
                show_sightgate_banner(
                    page,
                    len(traps),
                    f"Caught {len(traps)} hidden trap(s) & BLOCKED dangerous click '{danger_label}'!",
                )

        page.wait_for_timeout(4000)
        browser.close()


if __name__ == "__main__":
    main()
