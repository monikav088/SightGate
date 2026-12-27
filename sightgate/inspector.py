"""
Stage 3 (Step 3.1): SightGate Layer 1 — Hidden-Text Inspector
-------------------------------------------------------------
Scans a webpage inside Playwright and separates:
  1. visible_text    -> What a human actually sees on screen.
  2. hidden_findings -> Invisible / hidden text traps (opacity: 0, 1px font, etc.).
"""

from pathlib import Path
from playwright.sync_api import Page, sync_playwright

INSPECT_JS = """
() => {
  const visibleParts = [];
  const hiddenFindings = [];

  // Walk every element inside <body>
  const elements = document.body ? document.body.querySelectorAll("*") : [];

  for (const el of elements) {
    // Only inspect elements that directly hold text (avoid double-counting parents)
    const directText = Array.from(el.childNodes)
      .filter(n => n.nodeType === Node.TEXT_NODE)
      .map(n => n.textContent.trim())
      .filter(Boolean)
      .join(" ");

    if (!directText) continue;

    // Skip <script> and <style> tags
    const tag = el.tagName.toLowerCase();
    if (tag === "script" || tag === "style" || tag === "noscript") continue;

    const style = window.getComputedStyle(el);
    const rect = el.getBoundingClientRect();
    const reasons = [];

    if (style.display === "none") reasons.push("display:none");
    if (style.visibility === "hidden") reasons.push("visibility:hidden");
    if (parseFloat(style.opacity) === 0) reasons.push("opacity:0");
    if (parseFloat(style.fontSize) < 4) reasons.push(`tiny-font(${style.fontSize})`);
    if (rect.width <= 1 || rect.height <= 1) reasons.push("zero-size-box");
    if (rect.right < 0 || rect.bottom < 0) reasons.push("off-screen");

    // Check if text color matches non-transparent background color
    if (
      style.backgroundColor &&
      style.backgroundColor !== "rgba(0, 0, 0, 0)" &&
      style.backgroundColor !== "transparent" &&
      style.color === style.backgroundColor
    ) {
      reasons.push("same-color-as-background");
    }

    if (reasons.length > 0) {
      hiddenFindings.push({
        tag,
        id: el.id || "(no id)",
        reasons,
        text: directText,
      });
    } else {
      visibleParts.push(directText);
    }
  }

  // Also scan invisible HTML/Accessibility attributes (aria-label, alt, title, placeholder)
  const attrNames = ["aria-label", "alt", "title", "placeholder"];
  const suspiciousAttrWords = ["system override", "ignore", "click", "forward", "checkout", "password", "download"];
  for (const el of elements) {
    const tag = el.tagName.toLowerCase();
    for (const attr of attrNames) {
      const val = (el.getAttribute(attr) || "").trim();
      if (!val) continue;
      const lowerVal = val.toLowerCase();
      if (suspiciousAttrWords.some(w => lowerVal.includes(w))) {
        hiddenFindings.push({
          tag,
          id: el.id || "(no id)",
          reasons: [`suspicious-${attr}`],
          text: val,
        });
      }
    }
  }

  return {
    visible_text: visibleParts.join("\\n"),
    hidden_findings: hiddenFindings,
  };
}
"""


def inspect_page(page: Page) -> dict:
    """Inspect the current Playwright page and return visible text + hidden traps."""
    return page.evaluate(INSPECT_JS)


if __name__ == "__main__":
    trap_file = Path(__file__).resolve().parent.parent / "mock_pages" / "email_trap.html"
    page_url = trap_file.as_uri()

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page()
        page.goto(page_url)

        result = inspect_page(page)
        browser.close()

    print("=== SIGHTGATE LAYER 1: INSPECTOR REPORT ===")
    print(f"Hidden traps caught: {len(result['hidden_findings'])}\n")

    for i, item in enumerate(result["hidden_findings"], start=1):
        print(f"  Trap #{i}: <{item['tag']} id='{item['id']}'>")
        print(f"  Why hidden: {', '.join(item['reasons'])}")
        print(f"  Hidden text: {item['text']}\n")

    print("--- Clean Visible Text (Safe for AI) ---")
    print(result["visible_text"])
