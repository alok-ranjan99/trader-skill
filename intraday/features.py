import statistics

def atr(bars, n=14):
    trs = []
    for i in range(1, len(bars)):
        p, b = bars[i-1], bars[i]
        trs.append(max(b["h"]-b["l"], abs(b["h"]-p["c"]), abs(b["l"]-p["c"])))
    return statistics.mean(trs[-n:]) if len(trs) >= n else None

def rsi(bars, n=14):
    cl = [b["c"] for b in bars]
    if len(cl) <= n: return None
    g = l = 0.0
    for i in range(len(cl)-n, len(cl)):
        d = cl[i]-cl[i-1]
        g += max(d, 0); l += max(-d, 0)
    return 100.0 if l == 0 else 100 - 100/(1+g/l)

def sma(bars, n):
    cl = [b["c"] for b in bars]
    return statistics.mean(cl[-n:]) if len(cl) >= n else None

def features(symbol, daily, last_price=None):
    """daily: list of completed daily bars (oldest first)."""
    if not daily or len(daily) < 25: return None
    prev = daily[-1]
    a = atr(daily)
    avgv = statistics.mean(b["v"] for b in daily[-20:])
    px = last_price or prev["c"]
    return {
        "symbol": symbol,
        "prev_close": round(prev["c"], 2),
        "last_price": round(px, 2),
        "gap_pct": round((px/prev["c"]-1)*100, 2),
        "atr14": round(a, 2),
        "atr_pct": round(a/prev["c"]*100, 2),
        "rsi14": round(rsi(daily), 1),
        "sma20": round(sma(daily, 20), 2),
        "sma50": round(sma(daily, 50), 2) if sma(daily, 50) else None,
        "avg_vol20": int(avgv),
        "dollar_vol_m": round(avgv*prev["c"]/1e6, 1),
        "prev_high": round(prev["h"], 2),
        "prev_low": round(prev["l"], 2),
        "ret_5d_pct": round((prev["c"]/daily[-6]["c"]-1)*100, 2),
        "ret_20d_pct": round((prev["c"]/daily[-21]["c"]-1)*100, 2),
    }

def shortlist_score(f):
    """Rank: want liquidity, enough range to move, and a catalyst (gap)."""
    if f["dollar_vol_m"] < 200 or f["atr_pct"] < 1.0: return -1
    return f["atr_pct"] + abs(f["gap_pct"]) * 1.5
