import tempfile
import unittest
from pathlib import Path

import numpy as np

from experiments.cycle import anchor as a, install as i
from experiments.cycle.core import ROOT, rows


class Portfolio(unittest.TestCase):
    def test_replays(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            i.run(out)
            a.run(out)
            for name, count in (("install_grid", 24), ("install_limits", 72),
                                ("install_stress", 36), ("anchor_grid", 27),
                                ("anchor_stress", 21), ("anchor_funnel", 54),
                                ("small_pool", 54)):
                actual = rows(out/(name+".csv"))
                self.assertEqual(len(actual), count)
                self.assertEqual(actual, rows(ROOT/"profit"/(name+".csv")))
                for r in actual:
                    if "goal_pct" in r:
                        self.assertLessEqual(float(r["goal_pct"]), float(r["launch_pct"]))
                    if "profit_pct" in r:
                        self.assertLessEqual(float(r["target_pct"]), float(r["profit_pct"]))
                        self.assertLessEqual(float(r["profit_pct"]), float(r["start_pct"]))

    def test_eligibility_and_no_launch(self):
        j = i.Job(5, 360000)
        self.assertEqual(j.hours, 20)
        self.assertEqual(j.contribution, 1000600)
        self.assertEqual(j.eligible, .75)
        r = i.simulate(i.replace(j, buy=0, presell=True, leads=0), 100, 7)
        self.assertEqual(r["year_mean"], -1_800_000)
        self.assertTrue(a.qualify(4))
        self.assertFalse(a.qualify(3))
        self.assertFalse(a.qualify(4, tax=1.1))
        self.assertFalse(a.qualify(8, rival=60_000))

    def test_invoice_loss_and_capacity(self):
        net, _, _, _, active, hrs = a.operate(15, 4, 1000, 991, exit_rate=0)
        # Upper bound from no bad debt, including setup and all labor.
        billed = 4*15*(12*55000+30000)
        costs = 12*(150000+60*4000)+30000*(64+12*25)
        self.assertLessEqual(net.max(), billed*.967-costs-3000000+.01)
        self.assertTrue(np.all(active == 4))
        self.assertTrue(np.all(hrs == 89))
        self.assertEqual(a.report(a.operate(15, 8, 100, 17), 0)["target_pct"], 0)

    def test_zero_acquisition_means_no_development(self):
        v = a.operate(15, 4, 100, 90)
        r = a.presales(15, 4, v, 36, 0, 1500000)
        self.assertEqual(r["used_mean"], 12)
        self.assertEqual(r["mean"], -1_140_000)
        self.assertEqual(r["goal_pct"], 0)
