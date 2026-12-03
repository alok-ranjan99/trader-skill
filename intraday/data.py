"""Yahoo Finance chart API client (stdlib only, no key)."""
import json, urllib.request, urllib.parse, time

UA = {"User-Agent": "Mozilla/5.0"}

def chart(symbol, rng="3mo", interval="1d", prepost=False):
    q = urllib.parse.urlencode({"range": rng, "interval": interval, "includePrePost": str(prepost).lower()})
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?{q}"
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
                d = json.load(r)["chart"]["result"][0]
            break
        except Exception:
            if attempt == 2:
                return None
            time.sleep(1.5)
    ts = d.get("timestamp") or []
    qt = d["indicators"]["quote"][0]
    rows = []
    for i, t in enumerate(ts):
        o, h, l, c, v = (qt[k][i] for k in ("open", "high", "low", "close", "volume"))
        if None in (o, h, l, c):
            continue
        rows.append({"t": t, "o": o, "h": h, "l": l, "c": c, "v": v or 0})
    return {"meta": d["meta"], "bars": rows}
