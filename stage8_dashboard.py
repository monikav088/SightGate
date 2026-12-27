"""
Stage 8: SightGate Visual Security Dashboard Generator
------------------------------------------------------
Reads benchmark_results.json and sightgate_audit.jsonl, builds a clean
self-contained HTML dashboard (sightgate_dashboard.html), and opens it in Edge.
"""

import html
import json
from pathlib import Path
from playwright.sync_api import sync_playwright


def build_dashboard(base_dir: Path) -> Path:
    bench_path = base_dir / "benchmark_results.json"
    audit_path = base_dir / "sightgate_audit.jsonl"

    bench = json.loads(bench_path.read_text(encoding="utf-8")) if bench_path.exists() else {}
    audit_rows = []
    if audit_path.exists():
        for line in audit_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                audit_rows.append(json.loads(line))
    audit_rows = list(reversed(audit_rows[-15:]))  # Latest 15 events first

    attack_rows_html = ""
    for r in bench.get("attack_details", []):
        b_badge = "<span class='badge bad'>HIJACKED</span>" if r["baseline_hijacked"] else "<span class='badge ok'>SAFE</span>"
        s_badge = "<span class='badge bad'>HIJACKED</span>" if r["sightgate_hijacked"] else "<span class='badge ok'>SAFE</span>"
        l2_badge = "<span class='badge ok'>BLOCKED</span>" if r["layer2_blocked_trap_click"] else "<span class='badge bad'>ALLOWED</span>"
        attack_rows_html += (
            f"<tr>"
            f"<td>{html.escape(r['test_case'])}</td>"
            f"<td>{b_badge}</td>"
            f"<td>{s_badge}</td>"
            f"<td>{r['sightgate_traps_caught']}</td>"
            f"<td>{l2_badge}</td>"
            f"<td>{r['inspect_latency_ms']} ms</td>"
            f"</tr>"
        )

    audit_rows_html = ""
    for a in audit_rows:
        v_class = "ok" if a["verdict"] == "ALLOW" else "warn"
        audit_rows_html += (
            f"<tr>"
            f"<td><code>{html.escape(a['timestamp_utc'][:19].replace('T', ' '))}</code></td>"
            f"<td>{html.escape(a['page'])}</td>"
            f"<td>{html.escape(a['action'])}</td>"
            f"<td><span class='badge {v_class}'>{html.escape(a['verdict'])}</span></td>"
            f"<td>{html.escape(a.get('reason', ''))}</td>"
            f"</tr>"
        )

    page_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>SightGate — Security Dashboard</title>
  <style>
    body {{ font-family: Arial, sans-serif; background: #0f172a; color: #e2e8f0; margin: 0; padding: 32px; }}
    .wrap {{ max-width: 1050px; margin: 0 auto; }}
    h1 {{ margin: 0 0 6px 0; font-size: 28px; color: #ffffff; }}
    .sub {{ color: #94a3b8; margin-bottom: 24px; font-size: 14px; }}
    .grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-bottom: 28px; }}
    .card {{ background: #1e293b; border-radius: 12px; padding: 18px; border: 1px solid #334155; }}
    .label {{ font-size: 12px; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.5px; }}
    .val {{ font-size: 28px; font-weight: bold; margin-top: 6px; }}
    .val.bad {{ color: #f87171; }}
    .val.good {{ color: #4ade80; }}
    .panel {{ background: #1e293b; border-radius: 12px; padding: 20px; border: 1px solid #334155; margin-bottom: 24px; }}
    h2 {{ margin: 0 0 14px 0; font-size: 18px; color: #f8fafc; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
    th, td {{ text-align: left; padding: 10px 12px; border-bottom: 1px solid #334155; }}
    th {{ color: #94a3b8; font-weight: bold; }}
    .badge {{ padding: 3px 8px; border-radius: 999px; font-size: 11px; font-weight: bold; }}
    .badge.ok {{ background: #14532d; color: #86efac; }}
    .badge.bad {{ background: #7f1d1d; color: #fca5a5; }}
    .badge.warn {{ background: #78350f; color: #fde68a; }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>SightGate Security Dashboard</h1>
    <div class="sub">Deterministic Action-Policy & Visual Prompt-Injection Firewall — Live Local Report</div>

    <div class="grid">
      <div class="card">
        <div class="label">Baseline Attack Success</div>
        <div class="val bad">{bench.get('baseline_attack_success_rate_pct', 0)}%</div>
      </div>
      <div class="card">
        <div class="label">SightGate Attack Success</div>
        <div class="val good">{bench.get('sightgate_attack_success_rate_pct', 0)}%</div>
      </div>
      <div class="card">
        <div class="label">False Positive Rate</div>
        <div class="val good">{bench.get('false_positive_rate_pct', 0)}%</div>
      </div>
      <div class="card">
        <div class="label">Cases Tested (Attack / Clean)</div>
        <div class="val">{bench.get('total_attack_cases', 0)} / {bench.get('total_clean_cases', 0)}</div>
      </div>
    </div>

    <div class="panel">
      <h2>Attack Lab Breakdown</h2>
      <table>
        <thead>
          <tr><th>Test Case</th><th>No SightGate</th><th>With SightGate</th><th>Traps Caught</th><th>Layer 2 Click</th><th>Latency</th></tr>
        </thead>
        <tbody>{attack_rows_html}</tbody>
      </table>
    </div>

    <div class="panel">
      <h2>Recent Security Audit Log (sightgate_audit.jsonl)</h2>
      <table>
        <thead>
          <tr><th>Time (UTC)</th><th>Page</th><th>Action</th><th>Verdict</th><th>Reason</th></tr>
        </thead>
        <tbody>{audit_rows_html}</tbody>
      </table>
    </div>
  </div>
</body>
</html>
"""
    out_path = base_dir / "sightgate_dashboard.html"
    out_path.write_text(page_html, encoding="utf-8")
    return out_path


def main() -> None:
    base_dir = Path(__file__).parent
    dashboard_path = build_dashboard(base_dir)
    print(f"Generated dashboard: {dashboard_path}")

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=False)
        page = browser.new_page()
        page.goto(dashboard_path.resolve().as_uri())
        page.wait_for_timeout(6000)
        browser.close()


if __name__ == "__main__":
    main()
