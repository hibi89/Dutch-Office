import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from experiments.balance.search import evaluate
from experiments.busan import pilot as p
from experiments.busan.catalog import public_fields


class Busan(unittest.TestCase):
    def test_unknown_cost_and_exclusive_area(self):
        rows = {x["id"]: p.normalize(x) for x in p.read_asks(p.ROOT/"asks.csv")}
        self.assertAlmostEqual(rows["SS"]["py"], 100, places=2)
        self.assertIsNone(rows["MJ"]["known_month_w"])
        self.assertEqual(rows["SM"]["known_month_w"], 560)

    def test_invalid_or_duplicate(self):
        header, row, *_ = (p.ROOT/"asks.csv").read_text(encoding="utf8").splitlines()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"bad.csv"
            for bad in [row.replace("250,", ","), row.replace("310,", "nan,"),
                        row.replace("326.61", "-1"), row+"\n"+row.replace("SM,", "X,")]:
                path.write_text(header+"\n"+bad, encoding="utf8")
                with self.assertRaises(ValueError):
                    list(p.read_asks(path))

    def test_owner_comparator_and_boundary(self):
        data = np.array([[480, 11760, 11760, 0, 0, 0, 0, 24]])
        stats = evaluate(data, 26, costs=150, rent=378, idle_cost=140)
        self.assertAlmostEqual(stats["alternative"], 315-140/6)
        self.assertEqual(stats["owner"], 314)
        self.assertEqual(stats["joint_pct"], 100)
        self.assertEqual(evaluate(data, 26, costs=150, rent=378)["joint_pct"], 0)
        self.assertEqual(p.boundary(378, 140, 0, 2, p.PLANS["fixed"])["seats"], "")
        self.assertEqual(p.boundary(378, 140, 0, 4, p.PLANS["fixed"])["seats"], "19|20")
        edge = p.boundary(418, 1, 0, 0, (24.5, 2, 2), paid=1)
        self.assertEqual(edge["seats"], "19")
        self.assertEqual(edge["grace_seats"], "")

    def test_catalog(self):
        records = (p.ROOT/"catalog.jsonl").read_text(encoding="utf8").splitlines()
        self.assertEqual(len({json.loads(r)["id"] for r in records}), 3)
        with self.assertRaises(ValueError):
            public_fields({"identifier": "1", "isAccessibleForFree": False}, "1")
