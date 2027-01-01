import tempfile
import unittest
from pathlib import Path
from experiments.cycle import twoshift as t
from experiments.cycle.core import ROOT


class WholeOffice(unittest.TestCase):
    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = ROOT/"twoshift"
            t.run(Path(tmp))
            self.assertEqual({p.name for p in base.glob("*.csv")}, {p.name for p in Path(tmp).iterdir()})
            for p in base.glob("*.csv"):
                self.assertEqual(p.read_text(encoding="utf8"), (Path(tmp)/p.name).read_text(encoding="utf8"))
            self.assertEqual(sum(len(t.rows(p)) for p in base.glob("*.csv")), 167)

    def test_every_day_and_crossover(self):
        self.assertEqual(sum(t.DAYS), 365)
        self.assertEqual(t.clock()["handovers"], 730)
        self.assertEqual(t.clock()["hours_per_company"], 3650)
        self.assertEqual(t.clock()["gap_minutes"], 120)
        self.assertEqual(t.clock(12)["has_5_min"], 0)
        self.assertRaises(ValueError, t.clock, 13)
        self.assertRaises(ValueError, t.Office, minutes=121)
        self.assertRaises(ValueError, t.Office, rent=999_999)
        self.assertRaises(ValueError, t.Office, fee=-1)

    def test_half_price_and_balances(self):
        o = t.sites()["YN30"]
        self.assertEqual(o, t.Office())
        r = t.full(o)
        self.assertEqual(2*r["per_rent"]*12, r["landlord_annual_rent"])
        self.assertEqual((r["per_rent"], r["per_common"], r["per_deposit"]), (500000, 40000, 5000000))
        self.assertEqual(r["monthly_yr1"], 640000)
        self.assertEqual(r["annual_cash_saved"], 5280000)
        self.assertAlmostEqual(r["annual_economic_saved"], 5280000-365*5000/3)
        self.assertEqual(t.full(t.replace(o, deposit=0))["annual_cash_saved"], r["annual_cash_saved"])
        for payer in t.PAYERS:
            p = t.path(o, [1]*12, payer)
            self.assertAlmostEqual(p["remaining_economic_saved"], r["annual_economic_saved"])
            self.assertEqual(p["contribution"], 210000)

    def test_a_gap_cannot_disappear(self):
        o = t.Office()
        for n in range(12):
            states = [1]+[0]*n+[1]*(11-n)
            a, b, c = [t.path(o, states, k) for k in t.PAYERS]
            self.assertEqual(a["owner_shortfall"], n*540000)
            for r in (b, c):
                self.assertEqual(r["remaining_cash_saved"]+r["contribution"]-r["owner_shortfall"],
                                 a["remaining_cash_saved"]+a["contribution"]-a["owner_shortfall"])
        self.assertEqual(t.path(o, [1,0]+[1]*10, "platform")["contribution"], -415000)
        for bad in ([1]*11, [0]*12, [1]*11+[2]):
            self.assertRaises(ValueError, t.path, o, bad)

    def test_independent_markov_expectations(self):
        for loss, fill in ((0,0), (.05,.5), (1,0), (1,1), (.2,.1)):
            r = t.weighted(t.Office(), loss, fill, "remaining")
            active, months, days, starts = 1, 0, 0, 0
            for i, d in enumerate(t.DAYS):
                months += active
                days += d*active
                if i < 11:
                    starts += (1-active)*fill
                active = (1-loss)*active+fill*(1-active)
            self.assertAlmostEqual(r["paired_months"], months)
            self.assertAlmostEqual(r["replacements"], starts)
            self.assertAlmostEqual(r["gap_chance_pct"], 100*(1-(1-loss)**11))
            self.assertAlmostEqual(r["remaining_net"], 465000*months-300000-days*5000/3)
        self.assertRaises(ValueError, t.weighted, t.Office(), 1.1, .3, "remaining")
