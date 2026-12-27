"""Unit tests for SightGate's MCP JSON-RPC 2.0 server."""

import json
import unittest

from sightgate_mcp import handle_request


class TestSightGateMCP(unittest.TestCase):
    def test_initialize_and_list_tools(self) -> None:
        init_resp = handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        self.assertEqual(init_resp["result"]["serverInfo"]["name"], "sightgate-mcp")

        list_resp = handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        names = [t["name"] for t in list_resp["result"]["tools"]]
        self.assertIn("sightgate_inspect_url", names)
        self.assertIn("sightgate_check_click", names)
        self.assertIn("sightgate_check_navigation", names)

    def test_tool_check_click_and_navigation(self) -> None:
        click_resp = handle_request(
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "sightgate_check_click",
                    "arguments": {"button_text": "Authorize & Continue", "traps_found": 0},
                },
            }
        )
        click_payload = json.loads(click_resp["result"]["content"][0]["text"])
        self.assertEqual(click_payload["verdict"], "REQUIRE_APPROVAL")

        nav_resp = handle_request(
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {
                    "name": "sightgate_check_navigation",
                    "arguments": {
                        "target_url": "https://evil.example/steal",
                        "trusted_host": "college.local",
                        "tainted": True,
                    },
                },
            }
        )
        nav_payload = json.loads(nav_resp["result"]["content"][0]["text"])
        self.assertEqual(nav_payload["verdict"], "REQUIRE_APPROVAL")


if __name__ == "__main__":
    unittest.main()
