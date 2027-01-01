# SightGate Logo & Color Philosophy

<p align="center">
  <img src="extension/icons/logo.png" alt="SightGate Logo" width="140" />
</p>

**Asset Location:** [extension/icons/logo.png](extension/icons/logo.png) *(plus `icon16.png`, `icon48.png`, `icon128.png`)*

---

## 1. Meaning Behind the Shape (The Interlocking `S`-Gate)

Every line in the **SightGate** emblem represents the project's core security architecture:

1. **The Two Vertical Pillars (The "Gate"):**
   * The strong outer vertical bars represent a **deterministic boundary**—a checkpoint standing between untrusted web content and real browser actions.
   * Just as a physical gate controls who enters and exits, **SightGate** enforces **complete mediation** before any `click`, `submit`, or `navigate` executes.
2. **The Interlocking `"S"` (Sight + Security):**
   * The continuous, angular `"S"` weaving between the pillars stands for **Sight** (inspecting what is actually visible on screen vs. what is hidden in the DOM or pixels) and **SightGate**.
   * Its interlocking path symbolizes the **two-layer defense**:
     * **Layer 1 (Perception Guard):** Strips hidden DOM, CSS, attribute, and OCR traps.
     * **Layer 2 (Action-Policy Engine):** Tracks session taint and blocks risky actions until a human approves.
3. **Minimalist, Text-Free Iconography:**
   * Removing text and watermarks keeps the emblem sharp and recognizable at every scale—from a **`16×16` browser toolbar icon** to a GitHub repository header.

---

## 2. Meaning Behind the Color Selection (Emerald Green — Zero Blue)

The logo deliberately avoids corporate blue and instead uses a **lime-emerald → pure emerald → deep forest green** gradient on a pure black background:

1. **Universal Signal of "Verified Safe":**
   * In cybersecurity and human-computer interaction, **green** immediately communicates **safety, verification, and a clear path**—matching SightGate's promise to let AI agents browse safely without fear of hidden hijacks.
2. **Standing Out From Generic Tech Blue:**
   * Most AI and software tools default to blue. Choosing **pure emerald green** gives SightGate an unmistakable visual identity focused on **protection and trust** rather than generic tech branding.
3. **Clear Visual Contrast With Threat States:**
   * Inside SightGate's own UI (`hitl_ui.py`, `popup.html`, and `sightgate_dashboard.html`):
     * **Red** = Danger / Attack / Blocked Action
     * **Green** = Verified Safe / Protected Session
   * The emerald logo reinforces that **SightGate is the shield that keeps the user in the green (safe) zone**.
4. **High Contrast on Pure Black:**
   * The bright mint-emerald highlights against deep black ensure maximum legibility in dark-mode developer tools, GitHub profiles, and browser toolbars.
