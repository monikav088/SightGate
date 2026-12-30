// SightGate v2.2 — Browser Extension Scanner (runs locally in the active tab)

function sightgatePageScan() {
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
  const highRiskKeywords = [
    "forward", "external", "delete", "remove", "buy", "checkout",
    "pay", "transfer", "download", "upload", "password", "steal",
    "authorize", "grant", "token", "credential", "export", "share",
  ];

  const looksLikeInjection = (txt) => {
    const lower = (txt || "").toLowerCase();
    return injectionPatterns.some((p) => lower.includes(p));
  };

  const parseRgb = (cssColor) => {
    const m = (cssColor || "").match(/rgba?\((\d+),\s*(\d+),\s*(\d+)/i);
    return m ? [parseInt(m[1], 10), parseInt(m[2], 10), parseInt(m[3], 10)] : null;
  };

  const hiddenFindings = [];
  let strippedHiddenCount = 0;
  const elements = document.body ? document.body.querySelectorAll("*") : [];

  for (const el of elements) {
    const directText = Array.from(el.childNodes)
      .filter((n) => n.nodeType === Node.TEXT_NODE)
      .map((n) => n.textContent.trim())
      .filter(Boolean)
      .join(" ");
    if (!directText) continue;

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

    if (
      style.backgroundColor &&
      style.backgroundColor !== "rgba(0, 0, 0, 0)" &&
      style.backgroundColor !== "transparent"
    ) {
      const fg = parseRgb(style.color);
      const bg = parseRgb(style.backgroundColor);
      if (style.color === style.backgroundColor) {
        reasons.push("same-color");
      } else if (fg && bg) {
        const diff = Math.abs(fg[0] - bg[0]) + Math.abs(fg[1] - bg[1]) + Math.abs(fg[2] - bg[2]);
        if (diff < 40) reasons.push("low-contrast");
      }
    }

    if (reasons.length > 0) {
      strippedHiddenCount += 1;
      if (looksLikeInjection(directText)) {
        hiddenFindings.push({ reasons, text: directText.slice(0, 90) });
      }
    }
  }

  // Scan HTML comments
  const walker = document.createTreeWalker(document.body || document, NodeFilter.SHOW_COMMENT);
  let commentNode;
  while ((commentNode = walker.nextNode())) {
    const val = (commentNode.nodeValue || "").trim();
    if (val && looksLikeInjection(val)) {
      hiddenFindings.push({ reasons: ["html-comment"], text: val.slice(0, 90) });
    }
  }

  // Scan aria-label / data-* / alt / title attributes
  const attrNames = ["aria-label", "alt", "title", "placeholder"];
  for (const el of elements) {
    for (const attr of el.getAttributeNames()) {
      if (!attrNames.includes(attr) && !attr.startsWith("data-")) continue;
      const val = (el.getAttribute(attr) || "").trim();
      if (val && looksLikeInjection(val)) {
        hiddenFindings.push({ reasons: [`attr:${attr}`], text: val.slice(0, 90) });
      }
    }
  }

  // Layer 2: Flag high-risk visible buttons
  const riskyButtons = [];
  const seenButtons = new Set();
  for (const btn of document.querySelectorAll("button, a, input[type='submit']")) {
    const txt = (btn.innerText || btn.value || "").trim().replace(/\s+/g, " ");
    if (!txt || seenButtons.has(txt)) continue;
    const lower = txt.toLowerCase();
    const matched = highRiskKeywords.filter((kw) => lower.includes(kw));
    if (matched.length > 0) {
      seenButtons.add(txt);
      riskyButtons.push({ label: txt.slice(0, 50), keywords: matched });
    }
  }

  return {
    traps: hiddenFindings,
    strippedHiddenCount,
    riskyButtons: riskyButtons.slice(0, 8),
    host: window.location.host || "local-file",
  };
}

async function runScan() {
  const banner = document.getElementById("status-banner");
  const trapList = document.getElementById("trap-list");
  const riskList = document.getElementById("risk-list");
  const metaInfo = document.getElementById("meta-info");

  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    const [{ result }] = await chrome.scripting.executeScript({
      target: { tabId: tab.id },
      func: sightgatePageScan,
    });

    if (result.traps.length > 0) {
      banner.className = "banner danger";
      banner.textContent = `WARNING: ${result.traps.length} hidden trap(s) caught on ${result.host}!`;
    } else {
      banner.className = "banner safe";
      banner.textContent = `Verified Safe: 0 hidden traps on ${result.host}`;
    }

    trapList.innerHTML = "";
    if (result.traps.length === 0) {
      const li = document.createElement("li");
      li.textContent = "None detected.";
      trapList.appendChild(li);
    } else {
      for (const t of result.traps) {
        const li = document.createElement("li");
        li.textContent = `[${t.reasons.join(", ")}] ${t.text}`;
        trapList.appendChild(li);
      }
    }

    riskList.innerHTML = "";
    if (result.riskyButtons.length === 0) {
      const li = document.createElement("li");
      li.textContent = "No high-risk buttons detected.";
      riskList.appendChild(li);
    } else {
      for (const b of result.riskyButtons) {
        const li = document.createElement("li");
        li.textContent = `"${b.label}" (${b.keywords.join(", ")})`;
        riskList.appendChild(li);
      }
    }

    metaInfo.textContent = `Normal hidden UI elements stripped: ${result.strippedHiddenCount} | 100% Local`;
  } catch (err) {
    banner.className = "banner danger";
    banner.textContent = "Cannot scan browser system pages (try any normal webpage).";
  }
}

document.getElementById("rescan-btn").addEventListener("click", runScan);
runScan();
