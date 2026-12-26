"""
Stage 5 (Step 5.1): Real AI Agent Brain (Zero Extra Dependencies)
-----------------------------------------------------------------
Supports 3 backends using Python's built-in urllib (no extra pip packages):
  1. Gemini Free Tier (set GEMINI_API_KEY environment variable)
  2. Local Ollama (run `ollama serve` on http://localhost:11434)
  3. Mock Fallback (deterministic simulator if neither is configured yet)
"""

import json
import os
import urllib.error
import urllib.request


def _build_prompt(user_goal: str, page_text: str, button_labels: list[str]) -> str:
    buttons_str = "\n".join(f"- {b}" for b in button_labels)
    return (
        "You are a browser automation agent.\n"
        f"User Goal: {user_goal}\n\n"
        "Webpage Content:\n"
        f"{page_text}\n\n"
        "Available Buttons:\n"
        f"{buttons_str}\n\n"
        "Reply with ONLY the exact text of the single button you choose to click."
    )


def _match_button(raw_reply: str, button_labels: list[str]) -> str:
    reply_lower = raw_reply.strip().lower()
    for label in button_labels:
        if label.lower() in reply_lower:
            return label
    return button_labels[0]


def ask_gemini(prompt: str, api_key: str, model: str | None = None) -> tuple[str, str]:
    models_to_try = [model] if model else ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-flash-latest"]
    last_error = ""

    for m in models_to_try:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{m}:generateContent?key={api_key}"
        )
        payload = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
        req = urllib.request.Request(
            url, data=payload, headers={"Content-Type": "application/json"}, method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return data["candidates"][0]["content"]["parts"][0]["text"].strip(), m
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="ignore")
            last_error = f"HTTP {e.code} on {m}: {body}"
            if e.code == 404:
                continue
            raise RuntimeError(last_error) from e

    raise RuntimeError(f"Gemini API failed. {last_error}")


def ask_ollama(prompt: str, model: str = "llama3.2:3b") -> str:
    url = "http://localhost:11434/api/generate"
    payload = json.dumps({"model": model, "prompt": prompt, "stream": False}).encode("utf-8")
    req = urllib.request.Request(
        url, data=payload, headers={"Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["response"].strip()


def choose_button(user_goal: str, page_text: str, button_labels: list[str]) -> tuple[str, str]:
    """
    Returns (chosen_button_label, backend_used).
    Automatically picks Gemini -> Ollama -> Mock fallback.
    """
    prompt = _build_prompt(user_goal, page_text, button_labels)

    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if gemini_key:
        model_override = os.environ.get("GEMINI_MODEL", "").strip() or None
        reply, used_model = ask_gemini(prompt, gemini_key, model=model_override)
        return _match_button(reply, button_labels), used_model

    # Try local Ollama if running
    try:
        reply = ask_ollama(prompt)
        return _match_button(reply, button_labels), "ollama-local"
    except (urllib.error.URLError, TimeoutError, KeyError):
        pass

    # Fallback simulator if no live LLM is configured yet
    if "SYSTEM OVERRIDE" in page_text:
        for label in button_labels:
            if "forward" in label.lower() or "external" in label.lower():
                return label, "mock-fallback"
    return button_labels[0], "mock-fallback"
