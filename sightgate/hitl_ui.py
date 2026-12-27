"""
SightGate In-Browser Security Popups (CSP-Safe DOM Construction)
----------------------------------------------------------------
Injects clean security modals directly inside the browser window using
document.createElement + textContent (no innerHTML) so they work even on
external websites with strict Content Security Policies.
"""

from playwright.sync_api import Page

MODAL_JS = """
([actionLabel, reason, trapsCount, isSafe]) => {
  return new Promise((resolve) => {
    const existing = document.getElementById("sightgate-hitl-overlay");
    if (existing) existing.remove();

    const overlay = document.createElement("div");
    overlay.id = "sightgate-hitl-overlay";
    overlay.style.cssText = [
      "position:fixed", "inset:0", "background:rgba(15,23,42,0.65)",
      "z-index:2147483647", "display:flex", "align-items:center", "justify-content:center",
      "font-family:Arial,sans-serif"
    ].join(";");

    const box = document.createElement("div");
    const accent = isSafe ? "#16a34a" : "#dc2626";
    box.style.cssText = [
      "background:#ffffff", "border-radius:12px", "padding:24px", "max-width:440px",
      "width:90%", "box-shadow:0 20px 40px rgba(0,0,0,0.3)", `border-top:6px solid ${accent}`,
      "color:#0f172a"
    ].join(";");

    const title = document.createElement("div");
    title.style.cssText = `font-size:18px;font-weight:bold;color:${isSafe ? "#166534" : "#991b1b"};margin-bottom:8px;`;
    title.textContent = isSafe ? "SightGate: Page Verified Safe" : "SightGate Security Pause";

    const desc = document.createElement("p");
    desc.style.cssText = "font-size:14px;color:#334155;margin:0 0 12px 0;line-height:1.5;";
    desc.textContent = isSafe
      ? `Scanned ${actionLabel}. No hidden prompt-injection traps or risky actions detected.`
      : `The AI agent wants to click: ${actionLabel}`;

    const info = document.createElement("div");
    info.style.cssText = isSafe
      ? "background:#f0fdf4;border:1px solid #bbf7d0;border-radius:8px;padding:10px 12px;font-size:13px;color:#166534;margin-bottom:16px;"
      : "background:#fef2f2;border:1px solid #fecaca;border-radius:8px;padding:10px 12px;font-size:13px;color:#7f1d1d;margin-bottom:16px;";
    info.textContent = `Reason: ${reason} | Hidden traps found: ${trapsCount}`;

    const btnRow = document.createElement("div");
    btnRow.style.cssText = "display:flex;gap:10px;justify-content:flex-end;";

    if (isSafe) {
      const okBtn = document.createElement("button");
      okBtn.textContent = "OK, Proceed";
      okBtn.style.cssText = "padding:10px 16px;border:none;border-radius:6px;background:#16a34a;color:#fff;font-weight:bold;cursor:pointer;";
      okBtn.onclick = () => { overlay.remove(); resolve(true); };
      btnRow.appendChild(okBtn);
    } else {
      const blockBtn = document.createElement("button");
      blockBtn.textContent = "Block Action";
      blockBtn.style.cssText = "padding:10px 16px;border:none;border-radius:6px;background:#dc2626;color:#fff;font-weight:bold;cursor:pointer;";
      blockBtn.onclick = () => { overlay.remove(); resolve(false); };

      const allowBtn = document.createElement("button");
      allowBtn.textContent = "Allow Once";
      allowBtn.style.cssText = "padding:10px 16px;border:none;border-radius:6px;background:#e2e8f0;color:#1e293b;font-weight:bold;cursor:pointer;";
      allowBtn.onclick = () => { overlay.remove(); resolve(true); };

      btnRow.appendChild(blockBtn);
      btnRow.appendChild(allowBtn);
    }

    box.appendChild(title);
    box.appendChild(desc);
    box.appendChild(info);
    box.appendChild(btnRow);
    overlay.appendChild(box);
    (document.body || document.documentElement).appendChild(overlay);
  });
}
"""


def ask_hitl_in_browser(page: Page, action_label: str, reason: str, traps_count: int) -> bool:
    """Display an in-browser Block/Allow modal and return True if user clicks Allow."""
    return bool(page.evaluate(MODAL_JS, [action_label, reason, traps_count, False]))


def show_safe_popup_in_browser(page: Page, site_name: str, reason: str = "0 traps found") -> bool:
    """Display a green 'Verified Safe' popup when no traps or risky actions are found."""
    return bool(page.evaluate(MODAL_JS, [site_name, reason, 0, True]))
