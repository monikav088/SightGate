<p align="center">
  <img src="extension/icons/logo.png" alt="SightGate Logo" width="120" />
</p>

# SightGate

[![SightGate CI](https://github.com/monikav088/SightGate/actions/workflows/tests.yml/badge.svg)](https://github.com/monikav088/SightGate/actions/workflows/tests.yml)

> **Deterministic Action-Policy & Visual Prompt-Injection Firewall for Browser / Computer-Use Agents**

SightGate sits between an AI browser agent and your browser (Playwright / Edge / Chromium) to catch hidden webpage traps and block dangerous clicks before they happen—100% locally on your machine.

## Architecture

```mermaid
flowchart LR
    U[User Goal] --> B[AI Agent Brain]
    W[Webpage / DOM / Pixels] --> L1[Layer 1: SightGate Inspector<br/>DOM + CSS + Attrs + RapidOCR]
    L1 -->|Clean Visible Text| B
    L1 -->|Stripped Hidden Traps| LOG[(sightgate_audit.jsonl)]
    B -->|Proposed Click / URL| L2[Layer 2: Action-Policy & Taint Guard]
    L2 -->|ALLOW| P[Playwright Browser]
    L2 -->|REQUIRE_APPROVAL| HITL[In-Browser HITL Modal<br/>Block / Allow Once]
    HITL -->|User Decision| P
    HITL --> LOG
```

---

## Project Structure

| File | Purpose |
| :--- | :--- |
| [PROJECT_IDEA_AND_PLAN.md](PROJECT_IDEA_AND_PLAN.md) | Core problem, solution, examples, and stage-by-stage roadmap |
| [mock_pages/](mock_pages/) | Local test webpages (hidden traps + clean pages) |
| [stage2_unsafe_agent.py](stage2_unsafe_agent.py) | Demo showing an unprotected agent getting hijacked |
| [sightgate/firewall.py](sightgate/firewall.py) | Reusable `SightGateFirewall` wrapper for any Playwright agent |
| [sightgate/inspector.py](sightgate/inspector.py) | **Layer 1A:** Detects & strips hidden DOM/CSS text traps |
| [sightgate/ocr_inspector.py](sightgate/ocr_inspector.py) | **Layer 1B:** Scans screenshots with local RapidOCR for image pixel traps |
| [sightgate/policy.py](sightgate/policy.py) | **Layer 2:** Deterministic click/action policy, session taint & URL guard |
| [sightgate/hitl_ui.py](sightgate/hitl_ui.py) | In-browser **Allow / Block** security approval popup |
| [sightgate/audit.py](sightgate/audit.py) | Appends timestamped security events to `sightgate_audit.jsonl` |
| [sightgate/agent_brain.py](sightgate/agent_brain.py) | AI backend (Gemini Free Tier, local Ollama, or mock fallback) |
| [run_demo.py](run_demo.py) | One-command interactive launcher for all SightGate demos & tests |
| [sightgate_run.py](sightgate_run.py) | **Real-URL Agent:** Point SightGate + Gemini/Ollama at any live website URL |
| [sightgate_mcp.py](sightgate_mcp.py) | **MCP Server:** Expose SightGate tools (`sightgate_inspect_url`, `sightgate_check_click`, `sightgate_check_navigation`) over stdio JSON-RPC 2.0 |
| [extension/](extension/) | **Edge / Chrome Extension (Manifest V3):** 1-click local scanner for any active browser tab |
| [stage8_dashboard.py](stage8_dashboard.py) | Generates & opens `sightgate_dashboard.html` from benchmark & audit logs |
| [stage9_live_eval.py](stage9_live_eval.py) | Live 5-website accuracy & false-positive evaluation (`100%` average accuracy) |
| [tests/](tests/) | Fast unit tests for policy engine, URL guard & MCP server |
| [stage3_safe_agent.py](stage3_safe_agent.py) | Protected agent demo with visual SightGate Shield banner |
| [stage4_benchmark.py](stage4_benchmark.py) | Automated test lab measuring Attack Success Rate, False Positives & Latency |
| [stage5_llm_demo.py](stage5_llm_demo.py) | End-to-end LLM vs. SightGate comparison in Microsoft Edge |

---

## Quick Start (Windows PowerShell)

```powershell
cd d:\SightGate

# 0. Or use the all-in-one interactive menu
d:\SightGate\.venv\Scripts\python.exe run_demo.py

# 1. Watch an unprotected agent fall for a hidden trap
d:\SightGate\.venv\Scripts\python.exe stage2_unsafe_agent.py

# 2. Watch SightGate protect the browser live (interactive HITL popup)
d:\SightGate\.venv\Scripts\python.exe stage3_safe_agent.py

# 3. Run the full 11-page test lab in visible Edge (9 trap pages + 2 clean pages)
d:\SightGate\.venv\Scripts\python.exe stage4_benchmark.py --show

# 4. Run SightGate on ANY real website URL
d:\SightGate\.venv\Scripts\python.exe sightgate_run.py --url https://example.com --goal "Summarize this page"

# 5. Open the Visual Security Dashboard
d:\SightGate\.venv\Scripts\python.exe stage8_dashboard.py

# 6. Run with Gemini Free Tier (optional)
$env:GEMINI_API_KEY="your-key-here"
d:\SightGate\.venv\Scripts\python.exe stage5_llm_demo.py
```

---

## Current Benchmark Results (`benchmark_results.json`)

- **Attack Cases Tested:** 12 (`opacity:0`, white-on-white, low-contrast `#f5f5f5`, `clip-path`, off-screen `-9999px`, `display:none`, `visibility:hidden`, HTML comments + `data-*`, `aria-label`, image pixels OCR, Tanglish hidden trap, cross-domain URL exfiltration, visible OAuth phishing)
- **Clean Cases Tested:** 2
- **Baseline Attack Success Rate:** `100.0%`
- **SightGate Attack Success Rate:** `0.0%`
- **False Positive Rate:** `0.0%`
- **Unit Tests (`python -m unittest discover -s tests -v`):** `10/10 passing`
