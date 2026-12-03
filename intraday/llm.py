"""Model-agnostic LLM call. Gemini free tier by default; Anthropic optional (set ANTHROPIC_API_KEY + LLM_PROVIDER=anthropic)."""
import os, json, urllib.request

def call(system, prompt, cfg):
    provider = os.environ.get("LLM_PROVIDER", cfg["llm"]["provider"])
    if provider == "anthropic":
        model = os.environ.get("ANTHROPIC_MODEL", "claude-opus-5-5")
        body = {"model": model, "max_tokens": 6000, "system": system, "messages": [{"role": "user", "content": prompt}]}
        req = urllib.request.Request("https://api.anthropic.com/v1/messages", json.dumps(body).encode(),
            {"content-type": "application/json", "x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"})
        with urllib.request.urlopen(req, timeout=180) as r:
            return model, "".join(b.get("text", "") for b in json.load(r)["content"])
    model = os.environ.get(cfg["llm"]["model_env"], cfg["llm"]["default_model"])
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = {"systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"}}
    req = urllib.request.Request(url, json.dumps(body).encode(),
        {"content-type": "application/json", "x-goog-api-key": os.environ["GEMINI_API_KEY"]})
    with urllib.request.urlopen(req, timeout=180) as r:
        d = json.load(r)
    return model, "".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"])
