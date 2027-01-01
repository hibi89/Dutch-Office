import unittest
from dataclasses import replace

from experiments.cycle.business import Report
from experiments.cycle.frontier import exact_month
from experiments.cycle.market_fit import cost_envelope, conditioned


class ConditionedFunnel(unittest.TestCase):
    def test_only_eligible_can_buy_but_all_inquiries_cost_money(self):
        r = Report(gross=280_000)
        self.assertEqual(exact_month(r, 80, 1, 0), dict(expected=-1_800_000, loss_pct=100.))
        self.assertEqual(exact_month(r, 80, .2, 80), exact_month(r, 80, .2))
        for p in (0, .5, .8, 1):
            self.assertAlmostEqual(exact_month(r, 80, p, 20)["expected"], 20*p*r.unit-1_800_000)
        self.assertAlmostEqual(exact_month(r, 80, 1, 40)["expected"], 27*r.unit-1_800_000)
        self.assertEqual(len(list(conditioned())), 90)

    def test_single_cost_frontiers(self):
        r = Report(gross=280_000)
        limits = cost_envelope(r, 80, 16)
        self.assertAlmostEqual(limits["max_hours"], 3.697273, places=6)
        self.assertAlmostEqual(limits["max_traffic"], 2683.636364, places=6)
        for key in ("hours", "traffic"):
            limit = limits["max_"+key]
            on_edge = replace(r, **{key: limit})
            self.assertAlmostEqual(16*on_edge.unit, on_edge.fixed+80*on_edge.lead)
            above = replace(r, **{key: limit+.01})
            self.assertLess(16*above.unit, above.fixed+80*above.lead)
        self.assertEqual(cost_envelope(Report(gross=900_000), 80, 16)["max_hours"], 125/16)
        self.assertLess(cost_envelope(Report(gross=280_000, hours=6), 80, 16)["max_traffic"], 0)

    def test_invalid_pool_and_orders(self):
        for n in (-1, 81, 5.2, True):
            with self.assertRaises(ValueError):
                exact_month(Report(), 80, .8, n)
        for n in (0, 28, 100, 5.2, True):
            with self.assertRaises(ValueError):
                cost_envelope(Report(), 80, n)
        with self.assertRaises(ValueError):
            cost_envelope(Report(wage=0), 80, 16)
