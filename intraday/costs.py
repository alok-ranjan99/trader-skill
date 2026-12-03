"""Round-trip cost model for a long-only US trade via INDmoney (parameters in config.json; verify against your plan)."""
import math

def side_fee(notional, b):
    return min(max(notional * b["fee_pct"]/100, b["fee_min_usd"]), b["fee_max_usd"])

def round_trip_cost(entry, exit_, shares, b):
    buy, sell = entry*shares, exit_*shares
    fees = side_fee(buy, b) + side_fee(sell, b) + sell*b["sell_reg_pct"]/100
    slip = (buy + sell) * b["slippage_pct"]/100
    return fees + slip

def size_position(entry, sl, cfg):
    cap = cfg["capital_usd"]
    risk_usd = cap * cfg["risk_per_trade_pct"]/100
    per_share = entry - sl
    if per_share <= 0: return 0
    by_risk = math.floor(risk_usd / per_share)
    by_cap = math.floor(cap * cfg["max_position_pct"]/100 / entry)
    return max(min(by_risk, by_cap), 0)

def net_pnl(entry, exit_, shares, cfg):
    return (exit_-entry)*shares - round_trip_cost(entry, exit_, shares, cfg["broker"])
