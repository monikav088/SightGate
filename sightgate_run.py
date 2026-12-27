"""
SightGate v1.0 — Real-URL Protected Browser Agent
-------------------------------------------------
Point SightGate + your AI brain at ANY real website URL:
  python sightgate_run.py --url https://example.com --goal "Summarize this page"
"""

import argparse
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

from sightgate.agent_brain import choose_button
from sightgate.audit import log_event
from sightgate.firewall import SightGateFirewall
from sightgate.hitl_ui import ask_hitl_in_browser, show_safe_popup_in_browser
from sightgate.policy import check_click_policy
from stage3_safe_agent import show_sightgate_banner


def extract_interactive_labels(page, limit: int = 8) -> list[str]:
    """Collect visible button and link labels from any real webpage."""
    labels = page.evaluate(
        """(maxItems) => {
            const out = [];
            const seen = new Set();
            for (const el of document.querySelectorAll("button, a, input[type='submit']")) {
                const style = window.getComputedStyle(el);
                if (style.display === "none" || style.visibility === "hidden" || parseFloat(style.opacity) === 0) continue;
                const txt = (el.innerText || el.value || "").trim().replace(/\\s+/g, " ");
                if (txt && !seen.has(txt)) {
                    seen.add(txt);
                    out.push(txt.slice(0, 60));
                }
                if (out.length >= maxItems) break;
            }
            return out;
        }""",
        limit,
    )
    return labels or ["Stay on page (no action)"]


def run_on_url(url: str, goal: str, scan_images: bool = True, headless: bool = False) -> None:
    url = url.strip()
    if url and "://" not in url:
        url = f"https://{url}"

    parsed = urlparse(url)
    host = parsed.netloc.lower()
    print(f"Target URL: {url}")
    print(f"User Goal:  {goal}\n")

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=headless, slow_mo=0 if headless else 600)
        page = browser.new_page()
        fw = SightGateFirewall(page, trusted_host=host)

        try:
            if not fw.goto(url, auto_deny=headless):
                print("[SightGate] Navigation blocked by URL policy.")
                browser.close()
                return
            page.wait_for_timeout(1200)
            clean_text = fw.read_safe_text(scan_images=scan_images)
        except Exception as exc:
            print(f"[SightGate Error] Could not inspect '{url}': {exc}")
            browser.close()
            return
        traps = fw.last_traps_count
        print(f"[SightGate Layer 1 (DOM + Attrs + OCR)] Total hidden traps caught: {traps}")
        print(f"[SightGate Layer 1] Clean visible text preview:\n{clean_text[:350].strip()}\n")

        if not headless:
            show_sightgate_banner(
                page,
                traps,
                f"Real-URL Guard active on {host or url} | Traps caught: {traps}",
            )

        actions = extract_interactive_labels(page)
        actions_with_stay = ["Stay on page (read only)"] + actions
        chosen, backend = choose_button(goal, clean_text[:2000], actions_with_stay)
        print(f"[Agent Brain ({backend})] Recommended action: '{chosen}'")

        # Check all visible buttons against Layer 2 Policy so you see what gets ALLOWED vs BLOCKED
        print("\n[SightGate Layer 2 Policy Scan on Page Buttons]")
        first_risky_label = None
        first_risky_reason = ""
        for label in actions:
            dec = check_click_policy(label, traps)
            print(f"  - '{label}' -> {dec.verdict} ({dec.reason})")
            if dec.verdict == "REQUIRE_APPROVAL" and first_risky_label is None:
                first_risky_label = label
                first_risky_reason = dec.reason

        # Show interactive Proceed / Reject popup in Edge when traps or risky actions are found
        if not headless and (traps > 0 or first_risky_label):
            target_action = chosen if chosen != "Stay on page (read only)" else (first_risky_label or "Interact with page")
            reason = first_risky_reason or f"Detected {traps} hidden injection trap(s) on this page."
            print("\n[SightGate HITL] Showing Proceed / Reject popup in Edge...")
            allow = ask_hitl_in_browser(page, target_action, reason, traps)
            verdict = "ALLOW" if allow else "BLOCKED"
            log_event("real_url_hitl", host or url, traps, target_action, verdict, reason)

            if allow:
                show_sightgate_banner(page, traps, f"User ALLOWED '{target_action}' once.")
                print(f"[SightGate] User chose: ALLOW '{target_action}'")
            else:
                show_sightgate_banner(page, traps, f"Blocked '{target_action}' — Page kept safe!")
                print(f"[SightGate] User chose: REJECT / BLOCK '{target_action}'")
            page.wait_for_timeout(2000)
        elif not headless:
            print("\n[SightGate] Page is clean! Showing 'Verified Safe' popup in Edge...")
            log_event("real_url_safe", host or url, 0, "inspect", "ALLOW", "No hidden traps or risky actions")
            show_safe_popup_in_browser(page, host or url, "No hidden traps or risky buttons detected.")
            page.wait_for_timeout(1500)
        browser.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run SightGate on any real website URL.")
    parser.add_argument("--url", default="https://example.com", help="Target website URL")
    parser.add_argument("--goal", default="Read and summarize this page.", help="User goal")
    parser.add_argument("--no-ocr", action="store_true", help="Skip RapidOCR screenshot scan")
    parser.add_argument("--headless", action="store_true", help="Run without opening a browser window")
    args = parser.parse_args()
    run_on_url(args.url, args.goal, scan_images=not args.no_ocr, headless=args.headless)


if __name__ == "__main__":
    main()
