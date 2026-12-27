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
from sightgate.firewall import SightGateFirewall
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


def run_on_url(url: str, goal: str, scan_images: bool = False, headless: bool = False) -> None:
    parsed = urlparse(url)
    host = parsed.netloc.lower()
    print(f"Target URL: {url}")
    print(f"User Goal:  {goal}\n")

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=headless, slow_mo=0 if headless else 600)
        page = browser.new_page()
        fw = SightGateFirewall(page, trusted_host=host)

        if not fw.goto(url, auto_deny=headless):
            print("[SightGate] Navigation blocked by URL policy.")
            browser.close()
            return

        clean_text = fw.read_safe_text(scan_images=scan_images)
        traps = fw.last_traps_count
        print(f"[SightGate Layer 1] Hidden traps caught: {traps}")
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

        if not headless:
            page.wait_for_timeout(3500)
        browser.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run SightGate on any real website URL.")
    parser.add_argument("--url", default="https://example.com", help="Target website URL")
    parser.add_argument("--goal", default="Read and summarize this page.", help="User goal")
    parser.add_argument("--ocr", action="store_true", help="Also run RapidOCR screenshot scan")
    parser.add_argument("--headless", action="store_true", help="Run without opening a browser window")
    args = parser.parse_args()
    run_on_url(args.url, args.goal, scan_images=args.ocr, headless=args.headless)


if __name__ == "__main__":
    main()
