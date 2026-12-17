"""Minimal HTTP clients for several LLM APIs (stdlib only, no extra packages).

Each provider is used only if its API key is set as an environment variable:
  ANTHROPIC_API_KEY, OPENAI_API_KEY, GEMINI_API_KEY, PERPLEXITY_API_KEY
"""
import json
import os
import urllib.request

TIMEOUT = 90


def _post(url, headers, payload):
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                 headers={"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return json.loads(r.read().decode("utf-8"))


def ask_anthropic(prompt, system=None):
    base = os.environ.get("ANTHROPIC_BASE_URL", "https://api.anthropic.com").rstrip("/")
    payload = {"model": os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5-5"),
               "max_tokens": 1500, "messages": [{"role": "user", "content": prompt}]}
    if system:
        payload["system"] = system
    data = _post(base + "/v1/messages",
                 {"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"},
                 payload)
    return "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text"), []


def ask_openai(prompt, system=None):
    msgs = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
    data = _post("https://api.openai.com/v1/chat/completions",
                 {"Authorization": "Bearer " + os.environ["OPENAI_API_KEY"]},
                 {"model": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"), "messages": msgs})
    return data["choices"][0]["message"]["content"], []


def ask_gemini(prompt, system=None):
    model = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")
    url = (f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
           f"?key={os.environ['GEMINI_API_KEY']}")
    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    if system:
        payload["systemInstruction"] = {"parts": [{"text": system}]}
    data = _post(url, {}, payload)
    parts = data["candidates"][0]["content"]["parts"]
    return "".join(p.get("text", "") for p in parts), []


def ask_perplexity(prompt, system=None):
    msgs = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
    data = _post("https://api.perplexity.ai/chat/completions",
                 {"Authorization": "Bearer " + os.environ["PERPLEXITY_API_KEY"]},
                 {"model": os.environ.get("PERPLEXITY_MODEL", "sonar"), "messages": msgs})
    return data["choices"][0]["message"]["content"], data.get("citations", [])


PROVIDERS = {
    "anthropic": ("ANTHROPIC_API_KEY", ask_anthropic),
    "openai": ("OPENAI_API_KEY", ask_openai),
    "gemini": ("GEMINI_API_KEY", ask_gemini),
    "perplexity": ("PERPLEXITY_API_KEY", ask_perplexity),
}


def available(names):
    return [n for n in names if n in PROVIDERS and os.environ.get(PROVIDERS[n][0])]
