import unittest, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from intraday.costs import size_position, round_trip_cost, net_pnl
from intraday.validate import validate
from intraday.evaluate import score
import json
CFG = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config.json")))

class T(unittest.TestCase):
    def test_size_risk_capped(self):
        self.assertEqual(size_position(100, 98, CFG), 5)   # $10 risk / $2 = 5, cap 500/100=5
        self.assertEqual(size_position(10, 9.5, CFG), 20)  # risk allows 20 sh
    def test_min_fee(self):
        c = round_trip_cost(100, 100, 1, CFG["broker"])
        self.assertGreater(c, 1.2)  # two $0.60 minimums
    def test_validate_rejects_bad_order(self):
        f = {"AAA": {"last_price": 100, "atr14": 2}}
        out, rej = validate({"picks": [{"symbol": "AAA", "entry": 100, "sl1": 101, "sl2": 98, "t1": 103, "t2": 105}]}, f, CFG)
        self.assertEqual(out, []); self.assertEqual(rej[0][1], "level order wrong")
    def test_validate_accepts(self):
        f = {"AAA": {"last_price": 100, "atr14": 2}}
        out, rej = validate({"picks": [{"symbol": "AAA", "entry": 100, "sl1": 99, "sl2": 98, "t1": 103.2, "t2": 105}]}, f, CFG)
        self.assertEqual(len(out), 1); self.assertLess(out[0]["max_loss_net"], 0)
    def test_stop_first_when_same_bar(self):
        p = dict(entry=100, sl1=99, sl2=98, t1=103, t2=105, shares=5)
        o, _ = score(p, [{"h": 106, "l": 97, "c": 100}], CFG)
        self.assertEqual(o, "SL2")
if __name__ == "__main__": unittest.main()
