import unittest

from experiments.cycle import frontier as f
from experiments.cycle.business import Report, sales_case


class Frontiers(unittest.TestCase):
    def test_comparable_and_reverse_vacancy(self):
        self.assertEqual(f.benchmark("GP1"), 198_900)
        with self.assertRaises(ValueError):
            f.benchmark("SS6")
        rows = list(f.competition())
        self.assertLess(max(r["owner_margin"] for r in rows if r["gross"] == 198_900), 0)
        r, = [r for r in rows if r["site"] == "SS" and r["model"] == "C" and
              r["cap"] == 20 and r["gross"] == 245_000]
        self.assertAlmostEqual(r["owner_margin"]+(r["vacancy_needed"]-2)*4690000/12, 0, places=5)

    def test_exact_and_replicated_loss(self):
        r = Report()
        exact = f.exact_month(r, 80, .2)
        self.assertEqual(f.exact_month(r, 80, 0)["expected"], -1_800_000)
        self.assertLessEqual(exact["expected"], 16*r.unit-1_800_000)
        sample = sales_case(r, 80, .2)
        self.assertLess(abs(exact["loss_pct"]-sample["loss_pct"]), 1.5)
        self.assertLess(abs(exact["expected"]-sample["profit_mean"]), 25_000)

    def test_recurring_accounting(self):
        table = [r for r in f.saas() if r["desks"] == 32 and r["site_churn"] == .05
                 and r["acquisition"] == 450_000]
        self.assertEqual([r["sites_required"] for r in table], [59, 18, 28])
        self.assertAlmostEqual(table[0]["steady_cm"], 260000-200000-8580-.95*8000-.05*670000)
