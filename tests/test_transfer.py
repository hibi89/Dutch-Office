import contextlib
import io
import math
import tempfile
import unittest
from pathlib import Path

import numpy as np

from experiments.cycle import core as c, paths as p, transfer as t


class TransferBounds(unittest.TestCase):
    def test_reconcile_independent_cashflow_and_interval_counts(self):
        site = t.anonymous(333.89, 50_000_000, 3_000_000, 970_000)
        for m in t.MARKETS:
            sample = p.simulate(29, m, 700, 910074)
            for discount in (False, True):
                before = t.income_before_fee(sample, site, m, discount)
                for terms in t.MODELS.values():
                    active = sample.active.sum(axis=0)
                    joins = sample.new.sum(axis=0)
                    low, high = t.intervals(before, active, joins, terms)
                    for fee in (terms["fee"], 73_000, 92_000, 280_000, 420_000):
                        ref = p.evaluate(sample, site, m, discount, **{**terms, "fee": fee})
                        self.assertEqual(ref["joint"], np.sum((low <= fee) & (fee <= high)))
                        self.assertAlmostEqual(ref["delta_all"], np.mean(before-fee*active)/24)
                    self.assertFalse(np.any((active == 0) & (low <= high)))

    def test_integer_endpoints_and_non_launch(self):
        active = np.array([3, 3, 0, 7])
        reg = np.array([1, 1, 0, 2])
        lower = 85_000+math.ceil(31_000/3)
        owner = 24*c.PREMIUM + np.array([lower*3, lower*3-.01, 0, 2_000_000.])
        lo, hi = t.intervals(owner, active, reg, p.LIGHT)
        self.assertEqual(lo.tolist(), [lower, lower, 1, 85_000+math.ceil(32_000/7)])
        self.assertEqual(hi.tolist(), [lower, lower-1, 0, 285714])
        rng = np.random.default_rng(7777)
        for _ in range(30):
            a, b = rng.integers(1, 10, size=(2, 20))
            expected = max(np.sum((a <= x) & (x <= b)) for x in range(1, 10))
            self.assertEqual(t.peak_overlap(a, b), expected)

    def test_multicell_coverage_and_presale_boundary(self):
        y = t.anonymous(333.89, 50_000_000, 3_000_000, 970_000)
        rows = list(t.analyze((y,), 30))
        self.assertEqual(len(rows), 144)
        for r in rows:
            self.assertEqual(r["cells"], len(rows))
            self.assertLessEqual(r["current_pass"], r["best_common_pass"])
            self.assertLessEqual(r["best_common_pass"], r["any_fee_pass"])
            self.assertLessEqual(r["any_fee_pass"], r["launched"])
            self.assertAlmostEqual(r["upper95_pct"], min(100, r["any_fee_pct"]+
                                   100*math.sqrt(math.log(144/.05)/60)))
        row, = [r for r in rows if r["cap"] == 32 and r["plan"] == "fixed" and
                r["model"] == "C_light" and r["case"] == "base"]
        self.assertEqual((row["steady_min"], row["viable_at_or_above_launch"], row["pre_rate_bound"]),
                         (24, 26, 27))

    def test_invalid_private_inputs_and_existing_file(self):
        for args in [(190, 0, 0, 1), (5, 0, 1, 1), (float("nan"), 0, 1, 1),
                     (200, 1, 3.1, 10), (320, 0, 500_000, -1)]:
            with self.assertRaises(ValueError):
                t.anonymous(*args)
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stderr(io.StringIO()):
            out = Path(folder)/"private.csv"
            out.write_bytes(b"prior work")
            for target in (out, c.ROOT/"unsafe.csv"):
                with self.assertRaises(SystemExit):
                    t.main(["--m2", "190", "--rent", "100", "--deposit", "0",
                            "--management", "50", "--out", str(target)])
            self.assertEqual(out.read_bytes(), b"prior work")
