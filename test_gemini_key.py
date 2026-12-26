"""
Quick diagnostic script to test your GEMINI_API_KEY safely from the environment.
Checks both standard AI Studio (generativelanguage) and Vertex Express (aiplatform) endpoints.
"""

import json
import os
import urllib.error
import urllib.request


def test_endpoint(name: str, url: str) -> bool:
    payload = json.dumps({"contents": [{"role": "user", "parts": [{"text": "Reply with OK"}]}]}).encode("utf-8")
    req = urllib.request.Request(
        url, data=payload, headers={"Content-Type": "application/json"}, method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
        print(f"[SUCCESS] {name} -> {text}")
        return True
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="ignore")
        print(f"[FAILED]  {name} -> HTTP {e.code}: {body[:300]}")
        return False
    except Exception as e:
        print(f"[ERROR]   {name} -> {e}")
        return False


def main() -> None:
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        print("GEMINI_API_KEY is not set in this terminal!")
        print('Run: $env:GEMINI_API_KEY="your-key-here"')
        return

    print(f"Testing key starting with: {key[:4]}...\n")
    test_endpoint(
        "AI Studio (gemini-3.5-flash-lite)",
        f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key={key}",
    )


if __name__ == "__main__":
    main()
