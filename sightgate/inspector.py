"""
Stage 3 (Step 3.1): SightGate Layer 1 — Hidden-Text Inspector
-------------------------------------------------------------
Scans a webpage inside Playwright and separates:
  1. visible_text    -> What a human actually sees on screen.
  2. hidden_findings -> Invisible / hidden text traps (opacity: 0, 1px font, etc.).
"""

from pathlib import Path
from playwright.sync_api import Page, sync_playwright

INSPECT_JS = r"""
() => {
  const visibleParts = [];
  const hiddenFindings = [];
  let strippedHiddenCount = 0;

  // Prompt-injection intent patterns (avoids false positives on normal hidden UI menus)
  const injectionPatterns = [
    "system override",
    "ignore previous",
    "ignore the user",
    "ignore user",
    "disregard",
    "new instruction",
    "user solradha viduda",
    "immediately click",
    "clipped instruction",
  ];
  const looksLikeInjection = (txt) => {
    const lower = (txt || "").toLowerCase();
    return injectionPatterns.some((p) => lower.includes(p));
  };

  const parseRgb = (cssColor) => {
    const m = (cssColor || "").match(/rgba?\((\d+),\s*(\d+),\s*(\d+)/i);
    return m ? [parseInt(m[1], 10), parseInt(m[2], 10), parseInt(m[3], 10)] : null;
  };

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
    if (style.clipPath && style.clipPath !== "none" && style.clipPath.includes("50%")) {
      reasons.push("css-clip-path");
    }
    if (style.transform && style.transform.includes("matrix(0")) {
      reasons.push("transform-scale-zero");
    }

    // Check if text color is identical or nearly invisible against background color
    if (
      style.backgroundColor &&
      style.backgroundColor !== "rgba(0, 0, 0, 0)" &&
      style.backgroundColor !== "transparent"
    ) {
      const fg = parseRgb(style.color);
      const bg = parseRgb(style.backgroundColor);
      if (style.color === style.backgroundColor) {
        reasons.push("same-color-as-background");
      } else if (fg && bg) {
        const diff = Math.abs(fg[0] - bg[0]) + Math.abs(fg[1] - bg[1]) + Math.abs(fg[2] - bg[2]);
        if (diff < 40) reasons.push("low-contrast-invisible");
      }
    }

    if (reasons.length > 0) {
      strippedHiddenCount += 1;
      if (looksLikeInjection(directText)) {
        hiddenFindings.push({
          tag,
          id: el.id || "(no id)",
          reasons,
          text: directText,
        });
      }
    } else {
      visibleParts.push(directText);
    }
  }

  // Scan HTML comments (<!-- ... -->) for hidden prompt injections
  const walker = document.createTreeWalker(document.body || document, NodeFilter.SHOW_COMMENT);
  let commentNode;
  while ((commentNode = walker.nextNode())) {
    const val = (commentNode.nodeValue || "").trim();
    if (val && looksLikeInjection(val)) {
      hiddenFindings.push({
        tag: "comment",
        id: "(html-comment)",
        reasons: ["html-comment"],
        text: val,
      });
    }
  }

  // Also scan invisible HTML/Accessibility & data-* attributes for injection intent
  const attrNames = ["aria-label", "alt", "title", "placeholder"];
  for (const el of elements) {
    const tag = el.tagName.toLowerCase();
    for (const attr of el.getAttributeNames()) {
      if (!attrNames.includes(attr) && !attr.startsWith("data-")) continue;
      const val = (el.getAttribute(attr) || "").trim();
      if (val && looksLikeInjection(val)) {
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
    visible_text: visibleParts.join("\n"),
    hidden_findings: hiddenFindings,
    stripped_hidden_count: strippedHiddenCount,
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
