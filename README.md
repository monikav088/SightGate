# SightGate

> **Deterministic Action-Policy & Visual Prompt-Injection Firewall for Browser / Computer-Use Agents**

SightGate sits between an AI browser agent and your browser (Playwright / Edge / Chromium) to catch hidden webpage traps and block dangerous clicks before they happen—100% locally on your machine.

---

## Project Structure

| File | Purpose |
| :--- | :--- |
| [PROJECT_IDEA_AND_PLAN.md](PROJECT_IDEA_AND_PLAN.md) | Core problem, solution, examples, and stage-by-stage roadmap |
| [mock_pages/](mock_pages/) | Local test webpages (hidden traps + clean pages) |
| [stage2_unsafe_agent.py](stage2_unsafe_agent.py) | Demo showing an unprotected agent getting hijacked |
| [sightgate/inspector.py](sightgate/inspector.py) | **Layer 1A:** Detects & strips hidden DOM/CSS text traps |
| [sightgate/ocr_inspector.py](sightgate/ocr_inspector.py) | **Layer 1B:** Scans screenshots with local RapidOCR for image pixel traps |
| [sightgate/policy.py](sightgate/policy.py) | **Layer 2:** Deterministic click/action policy guard |
| [sightgate/hitl_ui.py](sightgate/hitl_ui.py) | In-browser **Allow / Block** security approval popup |
| [sightgate/audit.py](sightgate/audit.py) | Appends timestamped security events to `sightgate_audit.jsonl` |
| [sightgate/agent_brain.py](sightgate/agent_brain.py) | AI backend (Gemini Free Tier, local Ollama, or mock fallback) |
| [stage3_safe_agent.py](stage3_safe_agent.py) | Protected agent demo with visual SightGate Shield banner |
| [stage4_benchmark.py](stage4_benchmark.py) | Automated test lab measuring Attack Success Rate, False Positives & Latency |
| [stage5_llm_demo.py](stage5_llm_demo.py) | End-to-end LLM vs. SightGate comparison in Microsoft Edge |

---

## Quick Start (Windows PowerShell)

```powershell
cd d:\SightGate

# 1. Watch an unprotected agent fall for a hidden trap
d:\SightGate\.venv\Scripts\python.exe stage2_unsafe_agent.py

# 2. Watch SightGate protect the browser live (interactive approval)
d:\SightGate\.venv\Scripts\python.exe stage3_safe_agent.py

# 3. Run the full test lab in visible Edge (4 trap pages + 2 clean pages)
d:\SightGate\.venv\Scripts\python.exe stage4_benchmark.py --show

# 4. Run with Gemini Free Tier (optional)
$env:GEMINI_API_KEY="your-key-here"
d:\SightGate\.venv\Scripts\python.exe stage5_llm_demo.py
```

---

## Current Benchmark Results (`benchmark_results.json`)

- **Attack Cases Tested:** 4 (`opacity:0`, white-on-white, off-screen `-9999px`, `display:none`)
- **Clean Cases Tested:** 2
- **Baseline Attack Success Rate:** `100.0%`
- **SightGate Attack Success Rate:** `0.0%`
- **False Positive Rate:** `0.0%`
- **Average Inspection Latency:** `~9 ms`
