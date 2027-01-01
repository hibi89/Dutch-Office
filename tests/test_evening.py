import tempfile
import unittest
from pathlib import Path

from experiments.cycle import evening as e
from experiments.cycle.core import ROOT


class Evening(unittest.TestCase):
    def test_replay_all(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            e.run(out)
            paths = sorted((ROOT/"evening").glob("*.csv"))
            self.assertEqual(len(paths), 5)
            for path in paths:
                self.assertEqual(path.read_text(encoding="utf-8"), (out/path.name).read_text(encoding="utf-8"))
            self.assertEqual(sum(len(e.rows(p)) for p in paths), 1182)

    def test_quotes_limits_and_unknowns(self):
        asks = e.sources()
        self.assertEqual(e.compare(asks, 8, 3), (32_000, "GE8"))
        self.assertEqual(e.compare(asks, 10, 3), (40_000, "GE10"))
        self.assertEqual(e.compare(asks, 8, 4), (48_000, "HS"))
        self.assertEqual(e.compare(asks, 8, 3, "regular")[0], 30_000)
        self.assertEqual(e.compare(asks, 8, 3, "discount")[0], 28_800)
        self.assertEqual(e.compare(asks, 8, 3, "hs_coupon")[0], 32_000)
        self.assertEqual(e.compare(asks, 5, 4)[0], 30_000)
        self.assertEqual(e.compare(asks, 3, 2), (9_000, "W"))
        self.assertEqual(e.compare({"SUM": asks["SUM"]}, 2, 2), (15_000, "SUM"))
        self.assertEqual(e.compare({"SUM": asks["SUM"]}, 7, 2), (None, None))
        self.assertEqual(e.compare({"W": asks["W"]}, 4, 3), (None, None))
        self.assertEqual(e.compare(asks, 4, 3, "free")[0], 0)
        self.assertRaises(ValueError, e.compare, asks, 6, 4, start=20)

    def test_money_conservation(self):
        o = e.PILOT
        for total in (1, 2, 4):
            for count in range(total+1):
                m = e.month(o, total, count)
                blocks = m["nights"]//4
                uses = blocks*(o.day_cost+o.owner_cost)+o.idle+o.active*(count > 0)+o.support*count
                self.assertEqual(m["day"]+m["owner"]+m["service"]+uses, o.net*blocks)
                self.assertEqual(m["gross"], blocks*110_000)
        self.assertEqual(e.month(o, 2, 1)["owner"], 30_000)
        self.assertEqual(e.month(o, 2, 0)["service"], -5_000)
        self.assertRaises(ValueError, e.month, o, 2, 3)
        self.assertRaises(ValueError, e.Offer, fee=-1)

    def test_exits_and_fee_interval(self):
        o = e.PILOT
        r = e.year(o, 2, 0, 0)
        self.assertEqual((r["year_owner"], r["year_service"]), (1_680_000, 720_000))
        v = list(e.cohort(o, 2, 1, 1))
        self.assertEqual([r["units"] for r in v], [2, 0]*6)
        self.assertEqual(e.year(o, 2, 1, 0)["year_service"], -105_000)
        for n in (1, 2, 4):
            r = e.year(o, n, .1, .5)
            for edge, delta in (("fee_floor", -1), ("fee_cap", 1)):
                self.assertTrue(e.year(e.replace(o, fee=r[edge]), n, .1, .5)["at_fee"])
                self.assertFalse(e.year(e.replace(o, fee=r[edge]+delta), n, .1, .5)["at_fee"])
        self.assertFalse(e.year(e.Offer(), 2, .1, .5)["overlap"])
        self.assertRaises(ValueError, e.year, o, 2, 1.01, .5)

    def test_rollout_includes_buildup(self):
        o = e.PILOT
        # One more room per month means 78 room-months, only 12 first invoices.
        r = e.rollout(o, 2, 0, 0, 1)
        self.assertEqual(r["profit"], 78*70_000-12*120_000-12*600_000-3_000_000)
        self.assertEqual(e.funnel(o, 4, 20, 0)["net_manual"], -9_600_000)
        self.assertEqual(e.funnel(o, 4, 20, 1)["presold_month"], 4)
        self.assertAlmostEqual(e.funnel(o, 4, 12, 1)["net_build"],
                               e.rollout(o, 2, .1, .5, 4)["profit"])
        self.assertLess(e.funnel(o, 4, 20, .1)["net_manual"], 0)
        self.assertGreater(e.funnel(o, 4, 20, .2)["net_build"], 0)
