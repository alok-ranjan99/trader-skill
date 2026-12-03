"""python -m intraday.run premarket|open   -> writes data/latest.json and appends to data/paper_log.jsonl"""
import sys, json, os, datetime as dt
from zoneinfo import ZoneInfo
from . import data, features as F, prompt, llm, validate

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def load_cfg(): return json.load(open(os.path.join(ROOT, "config.json")))

def market_context():
    ctx = {}
    for s in ("SPY", "QQQ", "^VIX"):
        d = data.chart(s, "10d", "1d")
        if d and len(d["bars"]) >= 2:
            b = d["bars"]; ctx[s] = {"last": round(b[-1]["c"], 2), "day_chg_pct": round((b[-1]["c"]/b[-2]["c"]-1)*100, 2)}
    return ctx

def gather(cfg):
    feats = []
    for s in cfg["universe"]:
        d = data.chart(s, "4mo", "1d", False)
        if not d: continue
        meta_px = d["meta"].get("regularMarketPrice")
        bars = d["bars"]
        today = dt.datetime.now(ZoneInfo("America/New_York")).date()
        if bars and dt.datetime.fromtimestamp(bars[-1]["t"], ZoneInfo("America/New_York")).date() == today and not os.environ.get("KEEP_TODAY"):
            bars = bars[:-1]  # drop forming/incomplete today bar
        pre = data.chart(s, "1d", "5m", True)
        px = pre["bars"][-1]["c"] if pre and pre["bars"] else meta_px
        f = F.features(s, bars, px)
        if f: feats.append(f)
    return feats

def main():
    session = sys.argv[1] if len(sys.argv) > 1 else "premarket"
    cfg = load_cfg()
    max_px = cfg["capital_usd"] * cfg["max_position_pct"] / 100   # one share must fit the position cap
    feats = [f for f in gather(cfg) if f["last_price"] <= max_px]
    feats = sorted(feats, key=F.shortlist_score, reverse=True)
    feats = [f for f in feats if F.shortlist_score(f) > 0][: cfg["shortlist_size"]]
    ctx = market_context()
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes")
    result = {"session": session, "generated_utc": now, "capital_usd": cfg["capital_usd"], "market_context": ctx,
              "shortlist": feats, "paper_only": True}
    if os.environ.get("DRY_RUN") or not (os.environ.get("GEMINI_API_KEY") or os.environ.get("ANTHROPIC_API_KEY")):
        result.update(model=None, market_view="DRY RUN: no LLM key set, showing the data shortlist only.", no_trade=True, picks=[], rejected=[])
    else:
        sysm, user = prompt.build(feats, session, ctx, cfg)
        model, text = llm.call(sysm, user, cfg)
        resp = json.loads(text)
        picks, rej = validate.validate(resp, {f["symbol"]: f for f in feats}, cfg)
        result.update(model=model, market_view=resp.get("market_view"), no_trade=not picks, picks=picks, rejected=rej)
    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    json.dump(result, open(os.path.join(ROOT, "data", f"latest_{session}.json"), "w"), indent=1)
    json.dump(result, open(os.path.join(ROOT, "data", "latest.json"), "w"), indent=1)
    if result["picks"]:
        with open(os.path.join(ROOT, "data", "paper_log.jsonl"), "a") as fh:
            for p in result["picks"]:
                fh.write(json.dumps({"date_ny": dt.datetime.now(ZoneInfo("America/New_York")).date().isoformat(), "session": session, "model": result["model"], **p}) + "\n")
    print(json.dumps({k: result[k] for k in ("session", "model", "no_trade")}), len(result["picks"]), "picks")

if __name__ == "__main__":
    main()
