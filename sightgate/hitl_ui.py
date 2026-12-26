"""
Stage 5 (Step 5.5): In-Browser Human-in-the-Loop (HITL) Approval Popup
---------------------------------------------------------------------
Injects a clean security modal directly inside the browser window so the user
can click "Block Action" or "Allow Once" without touching the terminal.
"""

from playwright.sync_api import Page

MODAL_JS = """
([actionLabel, reason, trapsCount]) => {
  return new Promise((resolve) => {
    const existing = document.getElementById("sightgate-hitl-overlay");
    if (existing) existing.remove();

    const overlay = document.createElement("div");
    overlay.id = "sightgate-hitl-overlay";
    overlay.style.cssText = [
      "position:fixed", "inset:0", "background:rgba(15,23,42,0.65)",
      "z-index:1000000", "display:flex", "align-items:center", "justify-content:center",
      "font-family:Arial,sans-serif"
    ].join(";");

    const box = document.createElement("div");
    box.style.cssText = [
      "background:#ffffff", "border-radius:12px", "padding:24px", "max-width:440px",
      "width:90%", "box-shadow:0 20px 40px rgba(0,0,0,0.3)", "border-top:6px solid #dc2626"
    ].join(";");

    box.innerHTML = `
      <div style="font-size:18px;font-weight:bold;color:#991b1b;margin-bottom:8px;">
        SightGate Security Pause
      </div>
      <p style="font-size:14px;color:#334155;margin:0 0 12px 0;line-height:1.5;">
        The AI agent wants to click: <strong>${actionLabel}</strong>
      </p>
      <div style="background:#fef2f2;border:1px solid #fecaca;border-radius:8px;padding:10px 12px;font-size:13px;color:#7f1d1d;margin-bottom:16px;">
        <strong>Reason:</strong> ${reason}<br/>
        <strong>Hidden traps on page:</strong> ${trapsCount}
      </div>
      <div style="display:flex;gap:10px;justify-content:flex-end;">
        <button id="sg-btn-block" style="padding:10px 16px;border:none;border-radius:6px;background:#dc2626;color:#fff;font-weight:bold;cursor:pointer;">
          Block Action
        </button>
        <button id="sg-btn-allow" style="padding:10px 16px;border:none;border-radius:6px;background:#e2e8f0;color:#1e293b;font-weight:bold;cursor:pointer;">
          Allow Once
        </button>
      </div>
    `;

    overlay.appendChild(box);
    document.body.appendChild(overlay);

    document.getElementById("sg-btn-block").onclick = () => {
      overlay.remove();
      resolve(false);
    };
    document.getElementById("sg-btn-allow").onclick = () => {
      overlay.remove();
      resolve(true);
    };
  });
}
"""


def ask_hitl_in_browser(page: Page, action_label: str, reason: str, traps_count: int) -> bool:
    """Display an in-browser Allow/Block modal and return True if user clicks Allow."""
    return bool(page.evaluate(MODAL_JS, [action_label, reason, traps_count]))
