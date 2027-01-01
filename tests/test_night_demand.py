import tempfile
import unittest
from pathlib import Path

from experiments.cycle import night_demand as n
from experiments.cycle.core import INPUT, ROOT, rows


class NightDemand(unittest.TestCase):
    def test_snapshot_replay(self):
        with tempfile.TemporaryDirectory() as temp:
            n.run(Path(temp))
            folder = ROOT / "night_demand"
            self.assertEqual({p.name for p in folder.glob("*.csv")},
                             {p.name for p in Path(temp).iterdir()})
            for src in folder.glob("*.csv"):
                self.assertEqual(src.read_text(encoding="utf8"),
                                 (Path(temp) / src.name).read_text(encoding="utf8"))

    def test_board_is_a_funnel_of_posts(self):
        raw = rows(INPUT / "night_board.csv")
        counts = n.board_counts(raw)
        self.assertEqual((counts["distinct_posts"], counts["busan"],
                          counts["night_only"], counts["half_rent"]), (197, 6, 0, 0))
        self.assertRaises(ValueError, n.board_counts, raw + raw[:1])
        self.assertRaises(ValueError, n.board_counts, [dict(raw[-1], daily_whole="1")])
        self.assertRaises(ValueError, n.board_counts, [dict(raw[0], repeat_rows="-1")])

    def test_sectors_remain_separate(self):
        raw = rows(INPUT / "night_sectors.csv")
        sizes = n.size_counts(raw)
        self.assertEqual({r["ksic"]: r["n5_19"] for r in sizes},
                         {"75991": 13, "75320": 8, "75290": 22})
        self.assertRaises(ValueError, n.size_counts, [dict(raw[0], n1_4="0")])
        self.assertRaises(ValueError, n.size_counts, raw + raw[:1])

    def test_one_shift_does_not_count_as_an_applicant(self):
        raw = rows(INPUT / "night_shifts.csv")
        shifts = n.shift_counts(raw)
        self.assertEqual([sum(r[k] for r in shifts)
                          for k in ("fits_20_06", "fits_19_07", "fits_18_08")], [3, 5, 7])
        self.assertEqual([r["posting"] for r in shifts if r["fits_20_06"]],
                         ["listed", "archived", "archived"])
        self.assertEqual(shifts[3]["min_gap_minutes"], -60)
        self.assertEqual(n.shift_counts([dict(raw[0], end="06:01")])[0]["fits_20_06"], 0)
        for val in ("21:00", "24:01", "01:60"):
            self.assertRaises(ValueError, n.shift_counts, [dict(raw[0], end=val)])
        self.assertRaises(ValueError, n.shift_counts, raw + raw[:1])
