import tempfile
import unittest
from pathlib import Path

from experiments.cycle import launch2027 as sim


class YearEnd(unittest.TestCase):
    def test_whole_ledger_replay(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            sim.run(out)
            for key, count in (("space", 12), ("pilot", 36), ("proof", 18), ("runway", 21)):
                path = out/(key+".csv")
                self.assertEqual(len(sim.rows(path)), count)
                self.assertEqual((sim.ROOT/"plan2027"/path.name).read_text(encoding="utf8"),
                                 path.read_text(encoding="utf8"))

    def test_stop_and_observation_clock(self):
        no_sales = list(sim.pilot("zero", sim.LEAN, 0, 0, 0, 100))
        self.assertEqual(no_sales[0]["repeat_pct"], 0)
        self.assertEqual(no_sales[-1]["mean_profit"], -3*sim.LEAN.fixed)
        self.assertEqual(no_sales[-1]["stopped_pct"], 100)
        self.assertEqual(no_sales[-1]["mean_orders"], 0)
        self.assertEqual(list(sim.pilot(*sim.SCENARIOS[6], 100))[0]["repeat_pct"], 0)

    def test_economic_limits_and_order(self):
        self.assertAlmostEqual(sim.LEAN.unit, 133418.181818, places=5)
        self.assertAlmostEqual(sim.lower(100, 100), 100/(100+1.96**2))
        self.assertEqual(sim.lower(0, 120), 0)
        for r in sim.rows(sim.ROOT/"plan2027"/"runway.csv"):
            self.assertLessEqual(float(r["ready_pct"]), float(r["recovered_pct"]))
            self.assertLessEqual(float(r["ready_pct"])+float(r["stopped_pct"]), 100.00001)
            self.assertLessEqual(float(r["after_setup_p05"]), float(r["after_setup_mean"]))
