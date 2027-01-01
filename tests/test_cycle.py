import unittest
from dataclasses import replace

import numpy as np

from experiments.cycle import business, core as c, paths as p
from experiments.cycle.demography import extract


class Cycle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ss = c.sites()["SS"]

    def test_data(self):
        items, costs = c.evidence()
        self.assertEqual(costs["chair"] + costs["desk"], 279_000)
        self.assertLess(costs["wage_floor"], 20_000)
        with self.assertRaises(ValueError):
            c.check_sources(items + [items[0]])
        with self.assertRaises(ValueError):
            extract(b"not the verified edition")
        comps = {r["id"]: r for r in c.desk_comparison()}
        self.assertEqual(comps["SS1"]["listed_plus_management"], 450_000)
        self.assertIsNone(comps["SS6"]["listed_plus_management"])
        self.assertEqual(comps["HD1"]["headline_after_known_vat"], 275_000)

    def test_static_boundary(self):
        m = c.Market()
        self.assertAlmostEqual(c.alternative(self.ss, m), (3_780_000+210_000)*10/12-700_000*2/12)
        self.assertEqual(c.setup(self.ss, m, 20), 7_980_000)
        self.assertAlmostEqual(c.unit_rate(.01), .99*.97-1/11)
        self.assertEqual(c.boundary(self.ss, m, 20)["occupied_all"], "")
        self.assertEqual(c.boundary(self.ss, m, 32)["occupied_all"], "30|31|32")
        self.assertIsNone(c.boundary(self.ss, replace(m, bad=1), 20)["gross_floor_full"])
        for kw in (dict(churn=1.5), dict(flow=-1), dict(ops=float("nan"))):
            with self.assertRaises(ValueError):
                c.Market(**kw)
        with self.assertRaises(ValueError):
            c.boundary(self.ss, m, 36)

    def test_funnel(self):
        m = c.Market()
        self.assertAlmostEqual(p.launch_probability(2, 2, 4, replace(m, qualify=1), 1),
                               (1-np.exp(-2))**2)
        self.assertIsNone(p.min_rate(32, 30, replace(m, call_share=1)))
        self.assertEqual(p.min_rate(32, 30, m), 33)
        self.assertLess(p.launch_probability(32, 30, 32, m), .8)
        self.assertGreaterEqual(p.launch_probability(32, 30, 33, m), .8)

    def test_no_start_no_fit_or_provider_revenue(self):
        m = c.Market(pre=0)
        paths = p.simulate(20, m, 40, c.TRAIN)
        self.assertEqual(paths.active.sum(), 0)
        r = p.evaluate(paths, self.ss, m)
        self.assertEqual(r["joint_pct"], 0)
        self.assertIsNone(r["cm_open"])
        self.assertAlmostEqual(r["delta_all"], -3*(700_000+c.alternative(self.ss, m))/24)

    def test_full_paths_bill_and_transition(self):
        m = c.Market(pre=100, flow=0, qualify=1, churn=0, bad=0, cancel=0)
        paths = p.simulate(20, m, 25, c.TRAIN)
        np.testing.assert_array_equal(paths.occupied[1:], 20)
        self.assertEqual(paths.occupied[0].sum(), 0)
        self.assertEqual(paths.new.sum(), 20*25)
        fixed, disc = [p.evaluate(paths, self.ss, m, d) for d in (False, True)]
        self.assertAlmostEqual(fixed["delta_all"]-disc["delta_all"], 23/24*20*c.CUT*c.unit_rate(0))
        self.assertAlmostEqual(fixed["cm_open"], 60_000-(60_000+100_000)/23)
        n = np.array([[20], [19], [19], [19], [20], [0]])
        self.assertEqual(p.tariff(n, 20, True).ravel().tolist(),
                         [242500, 242500, 242500, 245000, 242500, 242500])

    def test_no_double_count_subscriptions(self):
        m = c.Market()
        sim = p.simulate(32, m, 100, c.VERIFY)
        base = p.evaluate(sim, self.ss, m)
        less = p.evaluate(sim, self.ss, m, fee=c.FEE-10_000)
        self.assertAlmostEqual(base["cm_open"]-less["cm_open"], 10_000)
        self.assertAlmostEqual(less["delta_all"]-base["delta_all"], 10_000*sim.active.mean())
        fee = p.evaluate(sim, self.ss, m, upfront=300_000)
        self.assertAlmostEqual(base["delta_all"]-fee["delta_all"], 12_500)
        self.assertEqual(len(business.models(self.ss, 20, 20)), 7)

    def test_report_risk_and_ceiling(self):
        r = business.Report()
        self.assertEqual(r.threshold(80)["paid_needed"], 14)
        self.assertEqual(r.capacity(80), 27)
        self.assertFalse(replace(r, gross=220_000).threshold(80)["attainable"])
        self.assertAlmostEqual(r.month(80, 16, 0)["economic_profit"], 521600)
        self.assertAlmostEqual(r.month(80, 16, 1)["economic_profit"], 221600)
        self.assertEqual(business.sales_case(r, 80, 0, runs=10)["profit_mean"], -1_800_000)
        with self.assertRaises(ValueError):
            r.month(80, 28, 0)
        with self.assertRaises(ValueError):
            r.month(80, 1, 2)
