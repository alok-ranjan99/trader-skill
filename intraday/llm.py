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
    import urllib.error
    first = os.environ.get(cfg["llm"]["model_env"]) or cfg["llm"]["default_model"]
    chain = [first] + [m for m in ("gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite") if m != first]
    body = {"systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"}}
    last = None
    for model in chain:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        req = urllib.request.Request(url, json.dumps(body).encode(),
            {"content-type": "application/json", "x-goog-api-key": os.environ["GEMINI_API_KEY"]})
        for attempt in (1, 2):   # one retry for a busy model
            try:
                with urllib.request.urlopen(req, timeout=75) as r:
                    d = json.load(r)
                return model, "".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"])
            except urllib.error.HTTPError as e:
                last = f"{model}: HTTP {e.code} {e.read().decode()[:200]}"
                print("LLM error", last)
                if e.code not in (404, 429, 500, 503):
                    raise RuntimeError("Gemini request rejected. " + last)
                if e.code == 404: break
            except Exception as e:   # timeouts, dropped connections, odd responses
                last = f"{model}: {type(e).__name__} {e}"
                print("LLM error", last)
                break
    raise RuntimeError("all Gemini models failed. " + str(last))
