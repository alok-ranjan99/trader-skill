"""Render the dashboard to docs/index.html (real data) or docs/demo.html (--demo, clearly labelled sample data). Static HTML, inline SVG, no libraries."""
import json, os, sys, html, math, random, datetime as dt
from collections import defaultdict
from .run import ROOT

E = html.escape

def rd(p):
    p = os.path.join(ROOT, p)
    return json.load(open(p)) if os.path.exists(p) else None

def rd_jsonl(p):
    p = os.path.join(ROOT, p)
    return [json.loads(l) for l in open(p) if l.strip()] if os.path.exists(p) else []

# ---------- demo data (sample only, never written to index.html) ----------
def demo():
    random.seed(7)
    syms = ["NVDA", "AMD", "TSLA", "META", "AAPL", "MSFT", "AVGO", "PLTR"]
    res = []
    d0 = dt.date(2026, 11, 2)
    for i in range(24):
        day = d0 + dt.timedelta(days=i + (i // 5) * 2)
        for k in range(random.choice([1, 2, 2, 3])):
            o = random.choices(["T2", "T1", "SL2", "SL1", "EOD", "NO_FILL"], [14, 26, 24, 8, 20, 8])[0]
            pnl = {"T2": random.uniform(16, 26), "T1": random.uniform(8, 14), "SL2": -random.uniform(10, 12.5),
                   "SL1": -random.uniform(4, 7), "EOD": random.uniform(-6, 7), "NO_FILL": 0}[o]
            res.append({"date_ny": day.isoformat(), "session": random.choice(["premarket", "open"]), "symbol": random.choice(syms),
                        "model": random.choice(["gemini-4-hydrogen"] * 3 + ["claude-opus-5-5"]), "outcome": o, "net_pnl_usd": round(pnl, 2)})
    latest = {"session": "premarket", "generated_utc": "2026-12-03T13:00+00:00", "model": "gemini-4-hydrogen", "capital_usd": 1000,
        "market_context": {"SPY": {"last": 738.9, "day_chg_pct": 0.31}, "QQQ": {"last": 670.0, "day_chg_pct": 0.52}, "^VIX": {"last": 17.9, "day_chg_pct": -3.1}},
        "market_view": "Indexes are firm and VIX is falling. Semiconductors are holding above their 20-day averages with gaps under 1%, so two long setups near yesterday's highs are worth watching. Skip the high-gap earnings names until the first 15 minutes settle.",
        "no_trade": False,
        "picks": [
            {"symbol": "AVGO", "entry": 412.40, "sl1": 409.80, "sl2": 407.60, "t1": 419.60, "t2": 426.80, "shares": 2, "notional": 824.8, "confidence": 68,
             "reason": "Gap of +0.6% above the 20-day average with RSI 58 and the highest dollar volume on the list. Entry sits just over yesterday's high, so a hold above it confirms buyers.",
             "risk": "A close back under 409.80 in the first 30 minutes means the breakout failed.", "max_loss_net": -11.9, "gain_t1_net": 12.1, "gain_t2_net": 25.3, "gain_t2_pct_of_capital": 1.67},
            {"symbol": "PLTR", "entry": 61.20, "sl1": 60.50, "sl2": 59.90, "t1": 63.20, "t2": 65.10, "shares": 7, "notional": 428.4, "confidence": 57,
             "reason": "Up 4% over five days on above-average volume, trading over both moving averages. ATR of 3.1% leaves room for the 1.5R first target.",
             "risk": "Weak QQQ at the open would drag the whole group.", "max_loss_net": -10.3, "gain_t1_net": 11.4, "gain_t2_net": 23.8, "gain_t2_pct_of_capital": 1.89}],
        "rejected": [["TSLA", "stop wider than 1.5 ATR", {"entry": 241.0, "sl1": 236.5, "sl2": 228.0, "t1": 250.0, "t2": 258.0, "rr_t1": 0.69, "rr_t2": 1.31}], ["SMCI", "t1 reward/risk too low", {"entry": 25.5, "sl1": 25.0, "sl2": 24.3, "t1": 26.2, "t2": 27.0, "rr_t1": 0.58, "rr_t2": 1.25}]],
        "shortlist": [{"symbol": s, "last_price": p, "gap_pct": g, "atr_pct": a, "rsi14": r, "ret_5d_pct": w, "dollar_vol_m": v} for s, p, g, a, r, w, v in
            [("AVGO", 412.4, 0.6, 3.4, 58.1, 2.9, 4100), ("PLTR", 61.2, 0.9, 3.1, 61.4, 4.0, 2300), ("NVDA", 150.4, -0.4, 3.0, 49.0, -1.2, 21000), ("AMD", 154.8, 0.2, 3.3, 52.6, 1.1, 6200),
             ("TSLA", 331.5, 1.9, 4.6, 55.0, 3.2, 14500), ("META", 612.3, -0.1, 2.2, 47.3, -0.6, 5200)]]}
    return latest, res, True

# ---------- helpers ----------
def smooth_path(pts):
    if len(pts) < 2: return ""
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for i in range(len(pts) - 1):
        p0 = pts[i - 1] if i else pts[i]; p1 = pts[i]; p2 = pts[i + 1]; p3 = pts[i + 2] if i + 2 < len(pts) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    return d

def equity_chart(results, cap):
    by = defaultdict(float)
    for r in results:
        if r["outcome"] != "NO_FILL": by[r["date_ny"]] += r["net_pnl_usd"]
    days = sorted(by)
    if len(days) < 2:
        return '<div class="empty">The equity curve appears after the first two scored trading days.</div>', cap
    eq, tot = [cap], cap
    for d in days: tot += by[d]; eq.append(tot)
    W, H, L, B = 640, 220, 44, 26
    lo, hi = min(eq), max(eq); pad = max((hi - lo) * .2, 5); lo -= pad; hi += pad
    xs = lambda i: L + i * (W - L - 10) / (len(eq) - 1)
    ys = lambda v: 10 + (hi - v) * (H - B - 10) / (hi - lo)
    pts = [(xs(i), ys(v)) for i, v in enumerate(eq)]
    line = smooth_path(pts)
    area = line + f" L{pts[-1][0]:.1f},{H-B} L{pts[0][0]:.1f},{H-B} Z"
    grid = "".join(f'<line x1="{L}" x2="{W-10}" y1="{ys(v):.1f}" y2="{ys(v):.1f}" class="gl"/><text x="{L-8}" y="{ys(v)+4:.1f}" class="ax" text-anchor="end">${v:,.0f}</text>'
                   for v in [lo + (hi - lo) * k / 4 for k in range(5)])
    lab = "".join(f'<text x="{xs(i+1):.1f}" y="{H-6}" class="ax" text-anchor="middle">{days[i][5:]}</text>' for i in range(0, len(days), max(1, len(days) // 6)))
    dots = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" class="dot"><title>${eq[i]:,.2f}</title></circle>' for i, (x, y) in enumerate(pts))
    svg = f'''<svg viewBox="0 0 {W} {H}" class="chart" role="img" aria-label="Paper equity curve"><defs><linearGradient id="ag" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#7c6cff" stop-opacity=".25"/><stop offset="1" stop-color="#7c6cff" stop-opacity="0"/></linearGradient></defs>{grid}{lab}<path d="{area}" fill="url(#ag)"/><path d="{line}" class="ln"/>{dots}</svg>'''
    return svg, eq[-1]

def gauge(results):
    c = defaultdict(int)
    for r in results:
        if r["outcome"] == "NO_FILL": continue
        k = "win" if r["net_pnl_usd"] > 0 else ("loss" if r["net_pnl_usd"] < 0 else "flat")
        c[k] += 1
    n = sum(c.values())
    if not n: return '<div class="empty">No scored trades yet.</div>', c, 0
    segs = [("win", "#3fb618", c["win"]), ("flat", "#27b4f5", c["flat"]), ("loss", "#ff9500", c["loss"])]
    R, cx, cy = 90, 110, 110; a0 = math.pi; out = ""
    for name, col, v in segs:
        if not v: continue
        a1 = a0 - math.pi * v / n * 0.97
        x0, y0, x1, y1 = cx + R * math.cos(a0), cy - R * math.sin(a0), cx + R * math.cos(a1), cy - R * math.sin(a1)
        out += f'<path d="M{x0:.1f},{y0:.1f} A{R},{R} 0 0 1 {x1:.1f},{y1:.1f}" stroke="{col}" stroke-width="14" fill="none" stroke-linecap="round"/>'
        a0 = a1 - math.pi * 0.03 / max(1, len(segs))
    wr = c["win"] / n * 100
    return f'<svg viewBox="0 0 220 125" class="gauge">{out}<text x="110" y="88" text-anchor="middle" class="gl1">Trades</text><text x="110" y="112" text-anchor="middle" class="gl2">{n}</text></svg>', c, wr

def ladder(p):
    lo, hi = p["sl2"], p["t2"]; span = hi - lo
    pos = lambda v: (v - lo) / span * 100
    marks = [("SL2", p["sl2"], "r"), ("SL1", p["sl1"], "r"), ("Entry", p["entry"], "n"), ("T1", p["t1"], "g"), ("T2", p["t2"], "g")]
    m = "".join(f'<div class="mk {c}" style="left:{pos(v):.1f}%"><i></i><b>{n}</b><span>{v:g}</span></div>' for n, v, c in marks)
    return f'<div class="lad"><div class="bar"><u class="rz" style="width:{pos(p["entry"]):.1f}%"></u><u class="gz" style="left:{pos(p["entry"]):.1f}%;width:{100-pos(p["entry"]):.1f}%"></u></div>{m}</div>'

def kpi(title, val, sub, tone="n"):
    return f'<div class="kpi"><div class="kt">{title}</div><div class="kv">{val}</div><div class="ks {tone}">{sub}</div></div>'

def fmt_usd(v): return f"{'-' if v < 0 else ''}${abs(v):,.2f}"

CSS = """
*{box-sizing:border-box}body{margin:0;font:14px/1.45 Inter,system-ui,Segoe UI,sans-serif;background:#cfd1d8;color:#12163a}
.app{display:flex;min-height:100vh;width:100%;background:#fff}
.side{width:236px;position:sticky;top:0;height:100vh;align-self:flex-start;background:#161b38;color:#aab0d0;padding:20px 14px;display:flex;flex-direction:column;flex-shrink:0}
.brand{display:flex;gap:10px;align-items:center;padding:4px 8px 18px;border-bottom:1px solid #262c50;margin-bottom:12px}.logo{width:38px;height:38px;border-radius:10px;background:#7c6cff;color:#fff;display:grid;place-items:center;font-weight:700}
.brand b{color:#fff;display:block}.brand small{font-size:12px;color:#7f86ab}
.nl{font-size:11px;letter-spacing:.08em;color:#6f769b;margin:14px 10px 6px}
.side a{display:flex;align-items:center;gap:10px;padding:10px 12px;border-radius:10px;color:#aab0d0;text-decoration:none;cursor:pointer;margin-bottom:2px}.side a:hover{background:#1e2447}
.side a.on{background:#232a55;color:#8f83ff}.badge{margin-left:auto;background:#ff5a45;color:#fff;border-radius:99px;font-size:11px;padding:1px 7px}
.sf{margin-top:auto;border-top:1px solid #262c50;padding:14px 8px 0;font-size:12px;color:#7f86ab}.sf b{color:#dfe2f5;display:block}
.main{flex:1;padding:24px clamp(20px,3vw,56px);min-width:0}
.top{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}h1{font-size:24px;margin:0}
.btn{background:#7c6cff;color:#fff;border:0;border-radius:10px;padding:10px 16px;font:600 14px inherit;cursor:pointer}
.chips{display:flex;gap:10px;flex-wrap:wrap;margin:16px 0}.chip{background:#f3f4f8;border-radius:10px;padding:8px 12px;font-size:13px;display:flex;gap:8px;align-items:center}
.chip b{font-weight:600}.up{color:#2e9e0f}.dn{color:#e5483a}.n{color:#6b7194}
.live{background:#eaf7e4;color:#2e9e0f}.paper{background:#efecff;color:#6b5cf0}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}.kpi{border:1px solid #eceef4;border-radius:12px;padding:14px 16px}
.kt{color:#4a5072;font-size:13px}.kv{font-size:28px;font-weight:700;margin:6px 0 2px}.ks{font-size:12px;font-weight:600}
.grid{display:grid;grid-template-columns:2fr 1fr;gap:14px;margin-top:14px}.card{border:1px solid #eceef4;border-radius:12px;padding:18px}
.card h3{margin:0 0 10px;font-size:17px}.row{display:flex;justify-content:space-between;align-items:center;gap:8px}
.chart{width:100%;height:auto}.gl{stroke:#eceef4;stroke-dasharray:3 3}.ax{font-size:11px;fill:#8a90ad}.ln{fill:none;stroke:#7c6cff;stroke-width:3}.dot{fill:#7c6cff;stroke:#fff;stroke-width:2}
.gauge{width:100%;max-width:260px;display:block;margin:0 auto}.gl1{font-size:11px;fill:#6b7194}.gl2{font-size:22px;font-weight:700;fill:#12163a}
.lg div{display:flex;justify-content:space-between;padding:7px 0;border-top:1px solid #f1f2f7}.dtg{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:8px}
.empty{color:#8a90ad;padding:40px 10px;text-align:center;background:#fafbfd;border-radius:10px}
.picks{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:14px;margin-top:14px}
.pick h4{margin:0;font-size:20px}.pick .sub{color:#6b7194;font-size:13px}.pill{border-radius:99px;padding:3px 10px;font-size:12px;font-weight:600}
.pg{background:#eaf7e4;color:#2e9e0f}.pr{background:#ffe9e5;color:#e5483a}.pv{background:#efecff;color:#6b5cf0}
.lad{position:relative;height:78px;margin:18px 6px 8px}.bar{position:absolute;top:30px;left:0;right:0;height:8px;border-radius:9px;background:#f1f2f7;overflow:hidden}
.bar u{position:absolute;top:0;bottom:0}.rz{background:#ffb4aa;left:0}.gz{background:#a9e08d}
.mk{position:absolute;top:0;transform:translateX(-50%);text-align:center;font-size:11px}.mk i{display:block;width:3px;height:34px;margin:0 auto;border-radius:2px;background:#6b7194}
.mk.r i{background:#e5483a}.mk.g i{background:#3fb618}.mk b{display:block;position:absolute;top:44px;left:50%;transform:translateX(-50%);font-weight:600}.mk span{position:absolute;top:58px;left:50%;transform:translateX(-50%);color:#6b7194}
.mk:nth-child(odd) b{top:-2px;transform:translate(-50%,-100%)}.mk:nth-child(odd) span{display:none}.mk:nth-child(odd){}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:6px 0 12px}.stats div{background:#f7f8fb;border-radius:10px;padding:8px 10px;font-size:12px;color:#6b7194}.stats b{display:block;font-size:15px;color:#12163a}
.why{font-size:13px;color:#2b3055}.why b{color:#12163a}.cf{height:6px;background:#eceef4;border-radius:9px;overflow:hidden;margin:6px 0 10px}.cf i{display:block;height:100%;background:#7c6cff}
.cp{background:#f3f4f8;border:0;border-radius:8px;padding:7px 12px;font:600 12px inherit;cursor:pointer;color:#12163a}
table{width:100%;border-collapse:collapse}th{text-align:left;color:#6b7194;font-weight:500;font-size:12px;padding:8px 6px}td{padding:11px 6px;border-top:1px solid #f1f2f7;font-size:13px}
.view{display:none}.view.on{display:block}.note{color:#8a90ad;font-size:12px;margin-top:14px}
.stale{background:#ffe9e6;color:#a1281a;border-radius:10px;padding:10px 14px;margin-bottom:14px;font-weight:600}.cp[disabled]{opacity:.4;cursor:not-allowed}
.demo{background:#fff4d6;color:#8a6200;border-radius:10px;padding:10px 14px;margin-bottom:14px;font-weight:600}
.warn{background:#fff4f2;border:1px solid #ffd5cf;color:#9b2c1f;border-radius:10px;padding:10px 14px;font-size:13px;margin-top:12px}
.bars i{display:block;height:6px;border-radius:9px;background:#eceef4;position:relative;overflow:hidden;width:90px}.bars i b{position:absolute;left:0;top:0;bottom:0;background:#7c6cff}
@media(max-width:900px){.app{flex-direction:column}.side{position:static;height:auto;width:auto;flex-direction:row;flex-wrap:wrap;padding:10px;gap:4px;}.brand,.nl,.sf{display:none}.side a{padding:8px 10px}
.main{padding:16px 14px}.kpis{grid-template-columns:1fr 1fr}.grid{grid-template-columns:1fr}.stats{grid-template-columns:1fr 1fr}.picks{grid-template-columns:1fr}}
"""

JS = """
const V=[...document.querySelectorAll('.view')],A=[...document.querySelectorAll('.side a[data-v]')];
function show(id){V.forEach(v=>v.classList.toggle('on',v.id==='v-'+id));A.forEach(a=>a.classList.toggle('on',a.dataset.v===id));history.replaceState(null,'','#'+id)}
A.forEach(a=>a.onclick=()=>show(a.dataset.v));show((location.hash||'#overview').slice(1).replace(/^v-/,''));
document.querySelectorAll('.cp').forEach(b=>b.onclick=()=>{navigator.clipboard.writeText(b.dataset.t).then(()=>{b.textContent='Copied';setTimeout(()=>b.textContent='Copy order ticket',1500)})});
function nyNow(){return new Date(new Date().toLocaleString('en-US',{timeZone:'America/New_York'}))}
function tick(){const n=nyNow(),d=n.getDay(),m=n.getHours()*60+n.getMinutes();let o=new Date(n);o.setHours(9,30,0,0);let t=o-n;
 if(d==6||d==0||m>=16*60||(m>=9*60+30)){let k=1;do{o=new Date(n);o.setDate(n.getDate()+k);o.setHours(9,30,0,0);k++}while([0,6].includes(o.getDay()));t=o-n}
 const open=d>0&&d<6&&m>=9*60+30&&m<16*60;const h=Math.floor(t/36e5),mi=Math.floor(t%36e5/6e4);
 document.getElementById('cd').textContent=open?'US market open now':'Next US open in '+h+'h '+mi+'m';document.getElementById('cd').className='chip '+(open?'live':'');}
tick();setInterval(tick,30000);
function stale(){const el=document.getElementById('stale');if(!el||!el.dataset.gen)return;const g=new Date(el.dataset.gen);if(isNaN(g))return;
 const f=x=>x.toLocaleDateString('en-CA',{timeZone:'America/New_York'});const n=nyNow(),m=n.getHours()*60+n.getMinutes();
 if(f(g)!==f(new Date())||m>=16*60){el.hidden=false;document.querySelectorAll('.cp').forEach(b=>{b.disabled=true;b.textContent='Out of date'})}}
stale();setInterval(stale,60000);
"""

def main():
    is_demo = "--demo" in sys.argv
    if is_demo:
        L, results, _ = demo()
    else:
        L = rd("data/latest.json") or {"picks": [], "shortlist": [], "market_view": "No run yet.", "session": "-", "generated_utc": "-", "capital_usd": 1000}
        results = rd_jsonl("data/results.jsonl")
    cfg = json.load(open(os.path.join(ROOT, "config.json")))
    cap = cfg["capital_usd"]
    scored = [r for r in results if r["outcome"] != "NO_FILL"]
    wins = [r for r in scored if r["net_pnl_usd"] > 0]
    net = sum(r["net_pnl_usd"] for r in scored)
    wr = (len(wins) / len(scored) * 100) if scored else None
    gw = sum(r["net_pnl_usd"] for r in wins); gl = -sum(r["net_pnl_usd"] for r in scored if r["net_pnl_usd"] < 0)
    pf = (gw / gl) if gl else None
    chart, eq_end = equity_chart(results, cap)
    gsvg, gc, _ = gauge(results)
    picks = L.get("picks", [])
    risk_today = sum(abs(p["max_loss_net"]) for p in picks)

    kpis = "".join([
        kpi("Paper equity", f"${cap + net:,.2f}", f"{net/cap*100:+.2f}% since start" if scored else "Starting capital, fixed", "up" if net > 0 else ("dn" if net < 0 else "n")),
        kpi("Win rate", f"{wr:.0f}%" if wr is not None else "n/a", f"{len(wins)} of {len(scored)} filled trades" if scored else "No scored trades yet", "n"),
        kpi("Net profit after fees", fmt_usd(net), f"Profit factor {pf:.2f}" if pf else "Fees and slippage included", "up" if net > 0 else ("dn" if net < 0 else "n")),
        kpi("Risk used today", f"${risk_today:,.0f}", f"of ${cap*cfg['risk_per_trade_pct']/100*cfg['max_trades_per_day']:,.0f} daily budget", "n"),
    ])
    ctx = L.get("market_context") or {}
    chips = "".join(f'<div class="chip"><b>{E(k.replace("^",""))}</b> {v["last"]} <span class="{"up" if v["day_chg_pct"]>=0 else "dn"}">{v["day_chg_pct"]:+.2f}%</span></div>' for k, v in ctx.items())
    chips = f'<div class="chip paper"><b>PAPER MODE</b></div><div id="cd" class="chip">...</div>' + chips

    cards = ""
    for p in picks:
        risk = p["entry"] - p["sl2"]; rr1 = (p["t1"] - p["entry"]) / risk; rr2 = (p["t2"] - p["entry"]) / risk
        ticket = f"BUY {p['symbol']} x{p['shares']} LIMIT {p['entry']}  |  SL {p['sl2']}  |  T1 {p['t1']}  |  T2 {p['t2']}  (paper; place manually)"
        cards += f'''<div class="card pick"><div class="row"><div><h4>{E(p["symbol"])}</h4><div class="sub">BUY {p["shares"]} shares, about ${p["notional"]:,.0f}</div></div><span class="pill pv">Confidence {p["confidence"]}</span></div>
{ladder(p)}
<div class="stats"><div>Risk to SL2<b class="dn">{fmt_usd(p["max_loss_net"])}</b></div><div>At T1<b class="up">{fmt_usd(p["gain_t1_net"])}</b></div><div>At T2<b class="up">{fmt_usd(p["gain_t2_net"])}</b></div><div>Reward : risk<b>{rr1:.1f} / {rr2:.1f}</b></div></div>
<div class="cf"><i style="width:{p["confidence"]}%"></i></div>
<p class="why"><b>Why:</b> {E(p["reason"])}</p><p class="why"><b>Invalid if:</b> {E(p["risk"])}</p>
<button class="cp" data-t="{E(ticket)}">Copy order ticket</button></div>'''
    if not cards:
        cards = '<div class="card" style="grid-column:1/-1"><h3>No trade today</h3><p class="why">The model found nothing worth risking money on. Standing aside is a valid call and protects the $1,000.</p></div>'

    def _rrow(x):
        s, r = x[0], x[1]
        lv = x[2] if len(x) > 2 and isinstance(x[2], dict) else {}
        def g(k, f="{:.2f}"):
            return f.format(lv[k]) if k in lv else "-"
        return (f"<tr><td>{E(str(s))}</td><td>{E(r)}</td><td>{g('entry')}</td><td>{g('sl2')}</td><td>{g('t1')}</td>"
                f"<td>{g('rr_t1', '{:.2f}')+(' : 1' if 'rr_t1' in lv else '')}</td></tr>")
    rej = "".join(_rrow(x) for x in L.get("rejected", []))
    rejb = f'<div class="card" style="margin-top:14px"><h3>Rejected by the safety checks</h3><table><tr><th>Stock</th><th>Reason</th><th>Entry</th><th>Stop (SL2)</th><th>T1</th><th>T1 reward : risk (needs 1.5)</th></tr>{rej}</table></div>' if rej else ""

    srows = "".join(f'<tr><td><b>{s["symbol"]}</b></td><td>{s["last_price"]}</td><td class="{"up" if s["gap_pct"]>=0 else "dn"}">{s["gap_pct"]:+.2f}%</td><td><div class="bars"><i><b style="width:{min(100,s["atr_pct"]*10):.0f}%"></b></i></div> {s["atr_pct"]}%</td><td>{s["rsi14"]}</td><td class="{"up" if s["ret_5d_pct"]>=0 else "dn"}">{s["ret_5d_pct"]:+.2f}%</td></tr>' for s in L.get("shortlist", []))
    short = f'<div class="card" style="margin-top:14px"><div class="row"><h3>Shortlist the model saw</h3><span class="n">ranked by range and gap</span></div><table><tr><th>Stock</th><th>Last</th><th>Gap</th><th>Daily range (ATR)</th><th>RSI</th><th>5-day</th></tr>{srows}</table></div>'

    jrows = "".join(f'<tr><td>{r["date_ny"]}</td><td><b>{r["symbol"]}</b></td><td>{r["session"]}</td><td>{E(str(r.get("model","")))}</td><td><span class="pill {"pg" if r["net_pnl_usd"]>0 else ("pr" if r["net_pnl_usd"]<0 else "pv")}">{r["outcome"]}</span></td><td class="{"up" if r["net_pnl_usd"]>0 else ("dn" if r["net_pnl_usd"]<0 else "n")}">{fmt_usd(r["net_pnl_usd"])}</td></tr>' for r in sorted(results, key=lambda r: r["date_ny"], reverse=True)[:30])
    journal = f'<div class="card"><h3>Paper trade journal</h3><table><tr><th>Date</th><th>Stock</th><th>Run</th><th>Model</th><th>Outcome</th><th>Net P&amp;L</th></tr>{jrows or "<tr><td colspan=6 class=empty>Nothing scored yet.</td></tr>"}</table><p class="note">Scored on 5-minute bars after the close. If a stop and a target are hit in the same bar, the stop counts. NO_FILL means price never reached the entry.</p></div>'

    bym = defaultdict(list)
    for r in scored: bym[r.get("model") or "?"].append(r)
    mrows = "".join(f'<tr><td><b>{E(m)}</b></td><td>{len(v)}</td><td>{sum(1 for x in v if x["net_pnl_usd"]>0)/len(v)*100:.0f}%</td><td class="{"up" if sum(x["net_pnl_usd"] for x in v)>=0 else "dn"}">{fmt_usd(sum(x["net_pnl_usd"] for x in v))}</td></tr>' for m, v in bym.items())
    models = f'<div class="card"><h3>Model scorecard</h3><p class="why">Every call is logged with the model that made it, so a free model and a paid one can be compared on the same rules after enough trades.</p><table><tr><th>Model</th><th>Trades</th><th>Win rate</th><th>Net P&amp;L</th></tr>{mrows or "<tr><td colspan=4 class=empty>No scored trades yet.</td></tr>"}</table><p class="note">Need 100+ trades before reading anything into these numbers.</p></div>'

    b = cfg["broker"]
    riskv = f'''<div class="card"><h3>Risk and fee rules in force</h3><table>
<tr><td>Capital (fixed)</td><td><b>${cap:,}</b></td></tr><tr><td>Risk per trade</td><td><b>{cfg["risk_per_trade_pct"]}% = ${cap*cfg["risk_per_trade_pct"]/100:,.0f}</b> to the hard stop (SL2)</td></tr>
<tr><td>Trades per day</td><td><b>{cfg["max_trades_per_day"]}</b> at most, long only, out by the close</td></tr><tr><td>Largest position</td><td><b>{cfg["max_position_pct"]}%</b> of capital</td></tr>
<tr><td>Minimum reward : risk at T1</td><td><b>{cfg["min_reward_risk_t1"]}</b></td></tr><tr><td>Fee model</td><td>{b["name"]}: {b["fee_pct"]}% per side, min ${b["fee_min_usd"]}, max ${b["fee_max_usd"]}, slippage {b["slippage_pct"]}%</td></tr></table>
<div class="warn">Fees are an estimate. On a $500 trade a round trip costs about $1.70, which is roughly 11% of a $15 first-target gain. Check them against your INDmoney plan.</div></div>'''

    side = '''<div class="brand"><div class="logo">ID</div><div><b>Intraday Desk</b><small>US stocks, paper mode</small></div></div><div class="nl">MENU</div>
<a data-v="overview">Overview</a><a data-v="picks">Today's picks</a><a data-v="journal">Journal</a><div class="nl">INSIGHTS</div><a data-v="models">Model scorecard</a><a data-v="risk">Risk and fees</a>
<div class="sf"><b>Capital $1,000 fixed</b>Not financial advice.<br>Orders are always placed by you.</div>'''

    now = L.get("generated_utc", "-")
    runtxt = (f'{L.get("session")} run, {now} UTC, model {L.get("model")}' if L.get("session") not in (None, "-") else "Waiting for the first run (6:30 PM IST)")
    banner = '<div class="demo">SAMPLE DATA for design review only. Nothing here is a real result.</div>' if is_demo else (
        f'<div class="stale" id="stale" data-gen="{E(str(L.get("generated_utc","")))}" hidden>This run is out of date (from {E(str(now))} UTC). Do not place its orders. The next run replaces it.</div>' if L.get("picks") or L.get("session") not in (None, "-") else "")
    page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Intraday Desk</title><style>{CSS}</style></head><body><div class="app"><nav class="side">{side}</nav><main class="main">{banner}
<div class="top"><h1>Dashboard</h1><span class="n">{runtxt}</span></div><div class="chips">{chips}</div>
<section class="view" id="v-overview"><div class="kpis">{kpis}</div>
<div class="card" style="margin-top:14px"><h3>Today's market view</h3><p class="why">{E(str(L.get("market_view")))}</p></div>
<div class="grid"><div class="card"><div class="row"><h3>Paper equity curve</h3><span class="n">daily, after fees</span></div>{chart}</div>
<div class="card"><h3>Outcome mix</h3>{gsvg}<div class="lg"><div><span><i class="dtg" style="background:#3fb618"></i>Winners</span><b>{gc.get("win",0)}</b></div><div><span><i class="dtg" style="background:#27b4f5"></i>Flat</span><b>{gc.get("flat",0)}</b></div><div><span><i class="dtg" style="background:#ff9500"></i>Losers</span><b>{gc.get("loss",0)}</b></div></div></div></div>
<div class="picks">{cards}</div></section>
<section class="view" id="v-picks"><div class="picks">{cards}</div>{rejb}{short}</section>
<section class="view" id="v-journal">{journal}</section><section class="view" id="v-models">{models}</section><section class="view" id="v-risk">{riskv}</section>
<p class="note">Paper trading only. Targets are hypotheses, and most days the realistic outcome is small or negative.</p></main></div><script>{JS}</script></body></html>'''
    out = os.path.join(ROOT, "docs", "demo.html" if is_demo else "index.html")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w").write(page)
    print("wrote", out)

if __name__ == "__main__":
    main()
