from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

import numpy as np

from experiments.cycle import diagnostic as d, market_fit as fit, field, core, paths
from experiments.cycle.business import Report


class Decision(unittest.TestCase):
    def test_buy_and_sell(self):
        r = Report()
        self.assertEqual(fit.price_floor(r, 80, 16), 308888)
        self.assertIsNone(fit.price_floor(r, 80, 28))
        self.assertIsNone(fit.price_floor(replace(r, refund=1), 80, 16))
        self.assertEqual(fit.maximum_price(-6132932, 1614268, .5, .7, .90, 100000), 319774)
        self.assertLess(fit.maximum_price(-6132932, 1614268, .5, .7, .89, 100000), 308888)
        self.assertEqual(fit.maximum_price(-5e6, 5e6, .5, .8, .8, 0), 0)
        self.assertEqual(fit.maximum_price(1e6, 5e6, .5, .7, .9, 0), 0)
        for count in (9, 14, 15, 16, 20, 27):
            g = fit.price_floor(r, 80, count)
            below = replace(r, gross=g-1)
            above = replace(r, gross=g)
            self.assertLess(below.unit*count, r.fixed+r.lead*80)
            self.assertGreaterEqual(above.unit*count, r.fixed+r.lead*80)

    def test_uncommitted_marketing_limit(self):
        site = core.sites()["SS"]
        for m in (core.Market(), core.Market(pre=0), core.Market(fixed_fit=12_000_000)):
            p = paths.simulate(28, m, 750, d.SEED)
            baseline = paths.evaluate(p, site, m, fee=0, support=0, join=0, onboard=0)["delta_all"]
            loss = d.self_managed(p, site, m, False)
            no_disruption = d.self_managed(p, site, m, True)
            self.assertAlmostEqual(loss.mean(), baseline)
            diff = (core.alternative(site, m)+site.management*m.idle_share)*p.pre.sum(axis=0)/24
            np.testing.assert_allclose(no_disruption-loss, diff)

    def test_mature_cohort(self):
        r = field.example(330000, 20, 16, 1, 6)
        a = field.score(r)
        self.assertEqual(a["status"], "uncertain")
        self.assertEqual(a["paid_all_pct"], 20)
        self.assertEqual(a["paid_eligible_pct"], 80)
        self.assertEqual(a["economic_profit"], 221600)
        self.assertEqual(field.score(field.example(330000, 40, 21, 1, 0))["status"],
                         "no_demonstrated_change")
        self.assertEqual(field.score(field.example(330000, 40, 21, 1, 4))["status"],
                         "check_independent_repeat")
        for invalid in (dict(extra=1), dict(cash_received=0), dict(cash_returned=0), dict(delivered=2),
                        dict(paid=22), dict(conditional=12), dict(eligible=-1)):
            with self.assertRaises(ValueError):
                field.score({**r, **invalid})
        self.assertEqual(list(field.read_cohort(core.INPUT/"empty_cohort.csv")), [])
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/"test.csv"
            p.write_text("gross,note\n330000,x", encoding="utf8")
            with self.assertRaises(ValueError):
                list(field.read_cohort(p))
            p.write_text(",".join(field.COLUMNS)+"\n"+",".join(["1"]*len(field.COLUMNS))+",x",
                         encoding="utf8")
            with self.assertRaises(ValueError):
                list(field.read_cohort(p))
