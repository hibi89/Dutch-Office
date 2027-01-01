import tempfile
import unittest
from pathlib import Path

import numpy as np

from experiments.cycle import sprint as s
from experiments.cycle.core import rows, ROOT


class Sprint(unittest.TestCase):
    def test_linked_scenarios_replay(self):
        with tempfile.TemporaryDirectory() as directory:
            s.run(Path(directory))
            new = rows(Path(directory)/"paired.csv")
            self.assertEqual(new, rows(ROOT/"sprint"/"paired.csv"))
            self.assertEqual(len(new), 22)
            for x in new:
                funnel = [float(x[k+"_pct"]) for k in
                          ("recover", "repeat", "volume", "value", "service", "stress")]
                self.assertEqual(funnel, sorted(funnel, reverse=True))
                self.assertGreaterEqual(float(x["cash_p95"]), 1_200_000)

    def test_thresholds_and_missing_value(self):
        customers = np.array([30, 30, 29, 30, 30, 30, 30])
        checks = s.gates(np.array([4, 4, 4, 4, 4, 4, 3])*1e6, np.ones((3, 7)), customers,
                         np.array([26, 25, 29, 30, 30, 0, 30]),
                         np.array([29, 30, 29, 28, 30, 30, 30]), np.zeros(7, bool),
                         np.array([False]*4+[True, False, False]))
        self.assertEqual(checks["stress"].tolist(), [True]+[False]*6)
        self.assertTrue(checks["service"][4])

    def test_paired_accounting(self):
        main, weak, half = [s.simulate(s.CASES[k], s.SEEDS[0], 1000)
                            for k in ("p80_3750", "weak_proof", "half")]
        for metric in ("net_mean", "net_p05", "repeat_pct", "cash_p95"):
            self.assertEqual(main[metric], weak[metric])
        self.assertLess(weak["value_pct"], main["value_pct"])
        self.assertLess(half["net_mean"], main["net_mean"])
        self.assertEqual(s.simulate(s.Case(refund=1), s.SEEDS[0], 500)["stress_pct"], 0)
