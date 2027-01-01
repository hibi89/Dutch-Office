import tempfile
from pathlib import Path
import unittest

from experiments.cycle import profit as p
from experiments.cycle.core import ROOT, rows


class Operator(unittest.TestCase):
    def test_replay(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            p.run(out)
            for name, count in (("search",54),("stress",33),("frontier",60)):
                actual = rows(out/(name+".csv"))
                self.assertEqual(len(actual), count)
                self.assertEqual(actual, rows(ROOT/"profit"/(name+".csv")))
                for row in actual:
                    self.assertLessEqual(float(row["target_pct"]), float(row["win_pct"]))
                    self.assertLessEqual(float(row["retained_months"]), float(row["billed_months"]))

    def test_alternatives_and_support(self):
        o = p.Offer(3, 59000, 60000)
        self.assertEqual(o.eligible(), .5)
        self.assertEqual(p.stresses(o)["less_saved"].eligible(), 0)
        self.assertEqual(p.stresses(o)["rival"].eligible(), 0)
        self.assertEqual(p.Offer(1, 79000, 0).eligible(), 0)
        self.assertAlmostEqual(o.monthly_cm(), 3*(59000*.937-4000)-21000)

    def test_no_demand_stop_and_full_refunds(self):
        o = p.Offer(5, 59000, 60000, leads=0)
        r = p.sim(o, 100, 43)
        self.assertEqual(r["year_mean"], -4_800_000)
        self.assertEqual(r["stop_pct"], 100)
        refund = p.sim(p.replace(o, leads=8, buy=1, refund=1), 100, 43)
        self.assertEqual(refund["end_accounts"], 0)
        self.assertEqual(refund["win_pct"], 0)
        self.assertLess(refund["year_mean"], -4_500_000)
