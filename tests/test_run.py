import unittest
import tempfile
import csv
from pathlib import Path
from experiments.run import BASE, scenarios, facilities, run


class Portfolio(unittest.TestCase):
    def test_grid(self):
        cases = list(scenarios())
        self.assertEqual(len(cases), len(dict(cases)))
        for _, changes in cases:
            self.assertLessEqual(changes.keys(), BASE.keys())
            c = BASE | changes
            self.assertTrue(0 <= c['start'] <= c['cap'])
            self.assertIn(c['policy'], ['split', 'fixed', 'tier', 'capped', 'rebate'])

    def test_resources(self):
        rows = facilities(50)
        self.assertEqual(len(rows), 24)
        for i in range(0, 24, 4):
            q = [r['wait_p95_min'] for r in rows[i:i+4]]
            self.assertEqual(q, sorted(q, reverse=True))

    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with self.assertRaises(ValueError):
                run(3, folder)
            run(20, folder)
            with (folder/'scenarios.csv').open() as f:
                rows = {r['case']:r for r in csv.DictReader(f)}
            self.assertEqual(len(rows), len(dict(scenarios())))
            self.assertEqual(float(rows['E02_start0_in0']['initial_p95']), 9600)
            self.assertEqual(float(rows['E02_start0_in0']['occupancy_pct']), 0)
            self.assertEqual(rows['E01_control']['operator_month'],
                             rows['E03_tier_s1']['operator_month'])
            rates = [float(rows[f'E04_g1_b{b}']['depleted_pct']) for b in [0,.25,.5,1,2]]
            self.assertEqual(rates, sorted(rates, reverse=True))
