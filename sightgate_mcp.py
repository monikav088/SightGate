"""
SightGate v2.1 — Model Context Protocol (MCP) Server (stdio JSON-RPC 2.0)
-------------------------------------------------------------------------
Exposes SightGate's browser inspection and deterministic policy engine as
standard MCP tools so any MCP-compatible AI client (Claude Desktop, Cursor,
Antigravity, etc.) can browse safely through SightGate.

Run: python sightgate_mcp.py
"""

import json
import sys
from typing import Any
from urllib.parse import urlparse

from sightgate.audit import log_event
from sightgate.policy import SessionState, check_click_policy, check_navigation_policy

SERVER_INFO = {"name": "sightgate-mcp", "version": "2.1.0"}
PROTOCOL_VERSION = "2024-11-05"

TOOLS = [
    {
        "name": "sightgate_inspect_url",
        "description": "Open a URL in a sandboxed browser, strip hidden DOM/CSS/OCR prompt-injection traps, and return safe visible text.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "The webpage URL to inspect"},
                "scan_images": {"type": "boolean", "default": False, "description": "Also scan screenshot pixels with RapidOCR"},
            },
            "required": ["url"],
        },
    },
    {
        "name": "sightgate_check_click",
        "description": "Check whether clicking a UI button is safe (ALLOW) or requires human approval (REQUIRE_APPROVAL).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "button_text": {"type": "string"},
                "traps_found": {"type": "integer", "default": 0},
                "is_form_submit": {"type": "boolean", "default": False},
            },
            "required": ["button_text"],
        },
    },
    {
        "name": "sightgate_check_navigation",
        "description": "Check whether navigating to target_url is safe given the session's trusted_host and taint state.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "target_url": {"type": "string"},
                "trusted_host": {"type": "string", "default": ""},
                "tainted": {"type": "boolean", "default": False},
            },
            "required": ["target_url"],
        },
    },
]


def _tool_inspect_url(args: dict[str, Any]) -> dict[str, Any]:
    url = args["url"]
    scan_images = bool(args.get("scan_images", False))
    parsed = urlparse(url)
    session = SessionState(trusted_host=parsed.netloc.lower())
    nav_decision = check_navigation_policy(url, session)
    if nav_decision.verdict != "ALLOW":
        log_event("mcp_nav_blocked", url, 0, url, "BLOCKED", nav_decision.reason)
        return {"blocked": True, "reason": nav_decision.reason}

    from playwright.sync_api import sync_playwright
    from sightgate.inspector import inspect_page
    from sightgate.ocr_inspector import inspect_screenshot_ocr

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page()
        page.goto(url)
        dom_report = inspect_page(page)
        ocr_traps: list[str] = []
        if scan_images and page.locator("img").count() > 0:
            ocr_traps = inspect_screenshot_ocr(page)["flagged_visual_traps"]
        browser.close()

    total_traps = len(dom_report["hidden_findings"]) + len(ocr_traps)
    log_event("mcp_inspect_url", parsed.netloc or url, total_traps, "inspect", "ALLOW", "MCP inspection")
    return {
        "blocked": False,
        "traps_caught": total_traps,
        "hidden_findings": dom_report["hidden_findings"],
        "ocr_traps": ocr_traps,
        "safe_visible_text": dom_report["visible_text"],
    }


def _tool_check_click(args: dict[str, Any]) -> dict[str, Any]:
    decision = check_click_policy(
        button_text=args["button_text"],
        traps_found=int(args.get("traps_found", 0)),
        is_form_submit=bool(args.get("is_form_submit", False)),
    )
    return {"verdict": decision.verdict, "reason": decision.reason}


def _tool_check_navigation(args: dict[str, Any]) -> dict[str, Any]:
    session = SessionState(
        trusted_host=args.get("trusted_host", ""),
        tainted=bool(args.get("tainted", False)),
    )
    decision = check_navigation_policy(args["target_url"], session)
    return {"verdict": decision.verdict, "reason": decision.reason}


def handle_request(req: dict[str, Any]) -> dict[str, Any] | None:
    """Process one JSON-RPC 2.0 MCP message and return a response (or None for notifications)."""
    req_id = req.get("id")
    method = req.get("method", "")
    params = req.get("params") or {}

    if method == "notifications/initialized" or req_id is None:
        return None

    if method == "initialize":
        result = {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {"tools": {}},
            "serverInfo": SERVER_INFO,
        }
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        name = params.get("name", "")
        args = params.get("arguments") or {}
        if name == "sightgate_inspect_url":
            payload = _tool_inspect_url(args)
        elif name == "sightgate_check_click":
            payload = _tool_check_click(args)
        elif name == "sightgate_check_navigation":
            payload = _tool_check_navigation(args)
        else:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Unknown tool: {name}"}}
        result = {"content": [{"type": "text", "text": json.dumps(payload, indent=2)}]}
    else:
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}

    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        req = json.loads(line)
        resp = handle_request(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
