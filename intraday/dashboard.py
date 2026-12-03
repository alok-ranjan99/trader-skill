"""Render data/latest.json + paper stats into docs/index.html (static, deploy anywhere)."""
import json, os, html
from .run import ROOT

def rd(p):
    p = os.path.join(ROOT, p)
    return json.load(open(p)) if os.path.exists(p) else None

def stats():
    p = os.path.join(ROOT, "data", "results.jsonl")
    if not os.path.exists(p): return None
    rs = [json.loads(l) for l in open(p)]
    f = [r for r in rs if r["outcome"] != "NO_FILL"]
    if not f: return None
    w = [r for r in f if r["net_pnl_usd"] > 0]
    return {"n": len(f), "win_rate": round(100*len(w)/len(f), 1), "net": round(sum(r["net_pnl_usd"] for r in f), 2)}

def main():
    L = rd("data/latest.json") or {"picks": [], "shortlist": [], "market_view": "No run yet.", "session": "-", "generated_utc": "-"}
    s = stats(); e = html.escape
    cards = ""
    for p in L["picks"]:
        cards += f"""<div class=c><h3>{e(p['symbol'])} <small>BUY {p['shares']} sh (~${p['notional']})</small></h3>
<table><tr><th>Entry</th><th>T1</th><th>T2</th><th>SL1</th><th>SL2</th></tr>
<tr><td>{p['entry']}</td><td class=g>{p['t1']}</td><td class=g>{p['t2']}</td><td class=r>{p['sl1']}</td><td class=r>{p['sl2']}</td></tr></table>
<p>Net after fees: T1 <b>${p['gain_t1_net']}</b>, T2 <b>${p['gain_t2_net']}</b> ({p['gain_t2_pct_of_capital']}% of capital), worst case <b>${p['max_loss_net']}</b>. Confidence {p['confidence']}/100.</p>
<p><b>Why:</b> {e(p['reason'])}</p><p><b>Invalid if:</b> {e(p['risk'])}</p></div>"""
    if not cards: cards = "<div class=c><h3>No trade today</h3><p>Standing aside is a valid call.</p></div>"
    rows = "".join(f"<tr><td>{f['symbol']}</td><td>{f['last_price']}</td><td>{f['gap_pct']}%</td><td>{f['atr_pct']}%</td><td>{f['rsi14']}</td><td>{f['ret_5d_pct']}%</td></tr>" for f in L["shortlist"])
    st = f"Paper record: {s['n']} trades, {s['win_rate']}% win rate, net ${s['net']} after fees" if s else "Paper record: no scored trades yet"
    ctx = " | ".join(f"{k} {v['last']} ({v['day_chg_pct']}%)" for k, v in (L.get("market_context") or {}).items())
    open(os.path.join(ROOT, "docs", "index.html"), "w").write(f"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Intraday desk</title>
<style>body{{font:15px system-ui;background:#0f1115;color:#e6e6e6;max-width:760px;margin:0 auto;padding:16px}}.c{{background:#181b22;border-radius:10px;padding:14px;margin:12px 0}}table{{width:100%;border-collapse:collapse}}td,th{{padding:4px;text-align:left}}.g{{color:#4ade80}}.r{{color:#f87171}}small,.m{{color:#9aa}}</style>
<h2>Intraday desk <small>PAPER ONLY, not advice</small></h2>
<p class=m>{e(L['session'])} run, {e(L['generated_utc'])} UTC, model {e(str(L.get('model')))}<br>{e(ctx)}<br>{e(st)}</p>
<p>{e(str(L.get('market_view')))}</p>{cards}
<h3>Shortlist the model saw</h3><table><tr><th>Sym</th><th>Last</th><th>Gap</th><th>ATR%</th><th>RSI</th><th>5d</th></tr>{rows}</table>
<p class=m>Capital ${L.get('capital_usd')} fixed, long only, same-day exit. Targets are hypotheses. Most days the realistic outcome is small or negative.</p>""")

if __name__ == "__main__":
    main()
