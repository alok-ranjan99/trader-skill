"""Guardrails: the LLM proposes, this code disposes. Recomputes size and fees, rejects bad geometry."""
from .costs import size_position, net_pnl

def _lv(p):
    """Levels the model proposed, kept for rejected picks so the dashboard can show why."""
    d = {}
    try:
        for k in ("entry", "sl1", "sl2", "t1", "t2"):
            d[k] = round(float(p[k]), 2)
        risk = d["entry"] - d["sl2"]
        if risk > 0:
            d["rr_t1"] = round((d["t1"] - d["entry"]) / risk, 2)
            d["rr_t2"] = round((d["t2"] - d["entry"]) / risk, 2)
    except Exception:
        pass
    return d

def validate(resp, feats_by_sym, cfg):
    out, rejected = [], []
    for p in resp.get("picks", [])[: cfg["max_trades_per_day"]]:
        s = p.get("symbol"); f = feats_by_sym.get(s)
        try:
            e, sl1, sl2, t1, t2 = (float(p[k]) for k in ("entry", "sl1", "sl2", "t1", "t2"))
        except Exception:
            rejected.append((s, "missing levels", _lv(p))); continue
        if not f: rejected.append((s, "not in shortlist", _lv(p))); continue
        if not (sl2 < sl1 < e < t1 < t2): rejected.append((s, "level order wrong", _lv(p))); continue
        if abs(e/f["last_price"]-1) > 0.01: rejected.append((s, "entry >1% from last price", _lv(p))); continue
        if (e-sl2) > 1.5*f["atr14"]: rejected.append((s, "stop wider than 1.5 ATR", _lv(p))); continue
        if (t1-e) < cfg["min_reward_risk_t1"]*(e-sl2): rejected.append((s, "t1 reward/risk too low", _lv(p))); continue
        sh = size_position(e, sl2, cfg)
        if sh < 1: rejected.append((s, "cannot size within capital", _lv(p))); continue
        out.append({**p, "shares": sh, "notional": round(sh*e, 2),
            "max_loss_net": round(net_pnl(e, sl2, sh, cfg), 2),
            "gain_t1_net": round(net_pnl(e, t1, sh, cfg), 2),
            "gain_t2_net": round(net_pnl(e, t2, sh, cfg), 2),
            "gain_t2_pct_of_capital": round(net_pnl(e, t2, sh, cfg)/cfg["capital_usd"]*100, 2)})
    return out, rejected
