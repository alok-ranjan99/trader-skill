"""After the close: score each logged pick on 5-minute bars. Conservative: if stop and target are in the same bar, count the stop."""
import json, os, datetime as dt
from zoneinfo import ZoneInfo
from . import data
from .run import ROOT, load_cfg
from .costs import net_pnl

def score(p, bars, cfg):
    e, sl1, sl2, t1, t2, sh = p["entry"], p["sl1"], p["sl2"], p["t1"], p["t2"], p["shares"]
    entered = False
    for b in bars:
        if not entered:
            if b["l"] <= e <= b["h"]: entered = True
            else: continue
        if b["l"] <= sl2: return "SL2", net_pnl(e, sl2, sh, cfg)
        if b["h"] >= t2: return "T2", net_pnl(e, t2, sh, cfg)
        if b["l"] <= sl1: return "SL1", net_pnl(e, sl1, sh, cfg)
        if b["h"] >= t1: return "T1", net_pnl(e, t1, sh, cfg)
    if not entered: return "NO_FILL", 0.0
    return "EOD", net_pnl(e, bars[-1]["c"], sh, cfg)

def main():
    cfg = load_cfg()
    log = os.path.join(ROOT, "data", "paper_log.jsonl")
    if not os.path.exists(log): return
    res_path = os.path.join(ROOT, "data", "results.jsonl")
    done = {(r["date_ny"], r["session"], r["symbol"]) for r in map(json.loads, open(res_path))} if os.path.exists(res_path) else set()
    today = dt.datetime.now(ZoneInfo("America/New_York")).date().isoformat()
    with open(res_path, "a") as out:
        for line in open(log):
            p = json.loads(line); k = (p["date_ny"], p["session"], p["symbol"])
            if k in done or p["date_ny"] > today: continue
            d = data.chart(p["symbol"], "5d", "5m")
            if not d: continue
            ny = ZoneInfo("America/New_York")
            bars = [b for b in d["bars"] if dt.datetime.fromtimestamp(b["t"], ny).date().isoformat() == p["date_ny"]
                    and (dt.datetime.fromtimestamp(b["t"], ny).hour, dt.datetime.fromtimestamp(b["t"], ny).minute) >= (9, 30)]
            if not bars: continue
            outcome, pnl = score(p, bars, cfg)
            out.write(json.dumps({"date_ny": p["date_ny"], "session": p["session"], "symbol": p["symbol"], "model": p.get("model"), "outcome": outcome, "net_pnl_usd": round(pnl, 2)}) + "\n")

if __name__ == "__main__":
    main()
