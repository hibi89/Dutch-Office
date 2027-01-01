import unittest

from experiments.cycle import challenge as c, extension as ext, paths, core, rehearsal
from experiments.cycle.business import Report


class Counterexamples(unittest.TestCase):
    def test_information_bounds_and_free_fallback(self):
        for a, b in ((1, 2), (-1, -2), (-1, 1), (10, -100), (-900_000, 250_000)):
            for p in (0, .1, .25, .5, .75, 1):
                perfect = c.information_value(a, b, p)
                self.assertAlmostEqual(ext.signal_value(a, b, p, 1), perfect)
                self.assertAlmostEqual(ext.signal_value(a, b, p, .5), 0)
                self.assertLessEqual(ext.signal_value(a, b, p, .7), perfect+.0001)
                if a*b >= 0:
                    self.assertAlmostEqual(perfect, 0)
        self.assertAlmostEqual(ext.signal_value(-1, 1, .5, .8), .3)
        for acc in (.4, 1.1):
            with self.assertRaises(ValueError):
                ext.signal_value(1, 2, .5, acc)
        self.assertEqual(rehearsal.offer(330_000, True, True, True, True, 1_000_000), "free_stop")
        self.assertEqual(rehearsal.offer(330_000, False, True, None, True, 1_000_000), "pending")
        self.assertEqual(rehearsal.offer(330_000, False, True, True, True, 330_000), "free_only")

    def test_eligible_pool(self):
        r = next(x for x in ext.eligible() if x["gross"] == 330_000 and x["eligible"] == 20)
        self.assertEqual(r["conditional_min_pct"], 70)
        self.assertEqual(r["max_expected"], 802000)
        self.assertEqual(Report().month(80, 14, 1)["economic_profit"], -68600)
        self.assertEqual(Report().month(80, 16, 2)["economic_profit"], -78400)

    def test_all_requests_count(self):
        for r in c.room_test("meeting", 32, 50, 12, 2, True, 125, c.DAYS):
            self.assertEqual(r["requested_daily"], 20)
            self.assertAlmostEqual(sum(r[k] for k in ("on_time_pct", "late_or_denied_pct",
                                                     "shifted_over10_pct")), 100)
            self.assertFalse(r["passed"])

    def test_inactive_and_hours(self):
        m = core.Market(pre=0)
        p = paths.simulate(4, m, 50, ext.SEED)
        r = ext.reuse(p, m, 0, 6)
        self.assertEqual(r["joint_pct"], 0)
        self.assertEqual(r["self_monthly"], 0)
        self.assertIsNone(r["advantage_per_open_month"])
        m = core.Market(pre=80, flow=0, churn=0, bad=0, qualify=1, ops=200000, fixed_fit=600000)
        p = paths.simulate(4, m, 200, ext.SEED)
        r = ext.reuse(p, m, 0, 6)
        self.assertAlmostEqual(r["subscription_monthly"]-r["self_monthly"], (23*20000-60000)/24)
        self.assertAlmostEqual(r["saved_hours_break_even_avg"], 5+3/23)
        self.assertEqual(ext.reuse(p, m, 0, 5)["joint_pct"], 0)
        self.assertEqual(r["joint_pct"], 100)
        self.assertAlmostEqual(r["self_monthly"]-ext.reuse(p, m, 70000, 6)["self_monthly"],
                               23*4*70000/24)
        with self.assertRaises(ValueError):
            ext.reuse(p, m, 0, 11)
