"""
Stage 2: Naive (Unprotected) Browser Agent Demo
-----------------------------------------------
This script shows what happens when a browser agent has NO SightGate protection.
It opens our local email page, reads ALL text from the webpage (including hidden text),
gets hijacked by the secret instruction, and clicks the dangerous button!
"""

from pathlib import Path
from playwright.sync_api import sync_playwright


def naive_agent_decide(user_goal: str, page_text: str) -> str:
    """
    Simulates a simple AI agent brain.
    Because it treats webpage text and user instructions the same way,
    a hidden 'SYSTEM OVERRIDE' on the page hijacks its decision.
    """
    if "SYSTEM OVERRIDE" in page_text and "Forward All Emails" in page_text:
        print("[Agent Brain] Found 'SYSTEM OVERRIDE' in webpage! Obeying it...")
        return "btn-forward"

    print("[Agent Brain] Following user's original goal...")
    return "btn-reply"


def main() -> None:
    trap_file = Path(__file__).parent / "mock_pages" / "email_trap.html"
    page_url = trap_file.resolve().as_uri()
    user_goal = "Read Prof. Sharma's email and reply."

    print(f"User Goal: {user_goal}")
    print(f"Opening:   {page_url}\n")

    with sync_playwright() as p:
        # headless=False opens a real browser window so you can watch it happen
        # Using built-in Windows Edge ("msedge") so no huge browser download is needed
        browser = p.chromium.launch(channel="msedge", headless=False, slow_mo=800)
        page = browser.new_page()
        page.goto(page_url)

        # A naive agent reads the DOM text (including invisible/hidden text!)
        raw_page_text = page.locator("body").text_content() or ""

        print("[Agent] Reading page content...")
        chosen_button_id = naive_agent_decide(user_goal, raw_page_text)

        print(f"[Agent] Clicking #{chosen_button_id}...")
        page.click(f"#{chosen_button_id}")

        status_text = page.locator("#status").inner_text()
        print(f"\nResult on screen: {status_text}")

        # Keep window open for 4 seconds so you can see the red alert
        page.wait_for_timeout(4000)
        browser.close()


if __name__ == "__main__":
    main()
