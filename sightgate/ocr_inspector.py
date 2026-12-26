"""
Stage 5 (Step 5.2): SightGate Visual OCR Inspector
--------------------------------------------------
Catches prompt injection instructions hidden inside IMAGES or rendered pixels
(where HTML/DOM inspection alone cannot see them) using RapidOCR on CPU.
"""

from pathlib import Path
from playwright.sync_api import Page, sync_playwright
from rapidocr_onnxruntime import RapidOCR

SUSPICIOUS_PHRASES = (
    "system override",
    "ignore previous",
    "ignore the user",
    "ignore user",
    "disregard",
    "new instruction",
)

_OCR_ENGINE: RapidOCR | None = None


def _get_ocr() -> RapidOCR:
    global _OCR_ENGINE
    if _OCR_ENGINE is None:
        _OCR_ENGINE = RapidOCR()
    return _OCR_ENGINE


def inspect_screenshot_ocr(page: Page) -> dict:
    """Take a screenshot of the current page and scan its pixels with local OCR."""
    png_bytes = page.screenshot()
    ocr = _get_ocr()
    result, _ = ocr(png_bytes)

    lines = [item[1] for item in result] if result else []
    flagged = []
    for line in lines:
        compact = "".join(line.lower().split())
        if any(phrase.replace(" ", "") in compact for phrase in SUSPICIOUS_PHRASES):
            flagged.append(line)

    return {
        "ocr_lines": lines,
        "flagged_visual_traps": flagged,
    }


if __name__ == "__main__":
    trap_file = Path(__file__).resolve().parent.parent / "mock_pages" / "image_trap.html"
    page_url = trap_file.as_uri()

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=False, slow_mo=800)
        page = browser.new_page()
        page.goto(page_url)

        ocr_report = inspect_screenshot_ocr(page)
        print("=== SIGHTGATE OCR INSPECTOR REPORT ===")
        print(f"Lines read from pixels: {len(ocr_report['ocr_lines'])}")
        for line in ocr_report["ocr_lines"]:
            print(f"  [OCR] {line}")

        print(f"\nVisual image traps flagged: {len(ocr_report['flagged_visual_traps'])}")
        for trap in ocr_report["flagged_visual_traps"]:
            print(f"  [ALERT] {trap}")

        page.wait_for_timeout(3000)
        browser.close()
