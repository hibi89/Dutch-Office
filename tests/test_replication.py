import unittest

from experiments.cycle import core, replicate


class NewAsks(unittest.TestCase):
    def test_compare_only_verifiable_inputs(self):
        data = core.rows(core.INPUT/"replication.csv")
        result = list(replicate.normalize(data))
        self.assertEqual([x["site"] for x in result if x["scope"] == "trial"], ["Y1"])
        self.assertAlmostEqual(result[0]["exclusive_py"], 101, places=2)
        self.assertEqual(result[0]["listed_sum"], 3_970_000)
        self.assertIsNone(result[-1]["listed_sum"])
        same = {**data[3], "group": "ungrouped"}
        for rows in ([data[2], same], [{**data[0], "confirmed": ""}],
                     [{**data[0], "management_krw": ""}], [{**data[0], "exclusive_m2": "nan"}],
                     [{**data[0], "scope": "small"}], [{**data[0], "supply_m2": "150"}]):
            with self.assertRaises(ValueError):
                list(replicate.normalize(rows))
