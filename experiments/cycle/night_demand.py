"""Audit Busan night-only office signals. The citywide buyer count is unobserved."""
import argparse
from pathlib import Path

from .core import INPUT, check_sources, rows, save


def board_counts(records):
    check_sources(records)
    fields = ("displayed", "repeat_rows", "busan", "evening_title",
              "night_only", "daily_whole", "half_rent")
    result = dict.fromkeys(fields, 0)
    for record in records:
        values = [int(record[key]) for key in fields]
        shown, repeated, local, evening, night, daily, split = values
        if not (0 <= repeated <= shown and 0 <= evening <= shown - repeated
                and 0 <= split <= daily <= night <= local <= shown - repeated):
            raise ValueError("invalid screen counts")
        for key, count in zip(fields, values):
            result[key] += count
    result["distinct_posts"] = result["displayed"] - result["repeat_rows"]
    return result


def size_counts(records):
    result = []
    seen = set()
    columns = ("n1_4", "n5_9", "n10_19", "n20_49", "n50_99",
               "n100_299", "n300_499", "n500_999", "n1000_plus")
    for row in records:
        bins = [int(row[k]) for k in columns]
        code = row["ksic"]
        if (code in seen or min(bins) < 0 or sum(bins) != int(row["establishments"])
                or row["year"] != "2024"):
            raise ValueError("inconsistent census rows")
        seen.add(code)
        result.append(dict(ksic=code, year=row["year"], total=sum(bins),
                           n1_19=sum(bins[:3]), n5_19=sum(bins[1:3])))
    return result


def minute(clock):
    h, m = map(int, clock.split(":"))
    if not (0 <= h < 24 and 0 <= m < 60):
        raise ValueError("bad clock")
    return (h * 60 + m - 12 * 60) % 1440  # noon through the following morning


def shift_counts(records):
    check_sources(records)
    result = []
    for row in records:
        start, end = minute(row["start"]), minute(row["end"])
        if start >= end or row["posting"] not in {"archived", "listed", "undated"}:
            raise ValueError("expected one shift within a noon-to-noon day")
        # Slack on each side of the night shift relative to day use 08-18.
        slack = min(start - minute("18:00"), minute("08:00") - end)
        result.append(dict(id=row["id"], posting=row["posting"], min_gap_minutes=slack,
                           fits_20_06=int(slack >= 120), fits_19_07=int(slack >= 60),
                           fits_18_08=int(slack >= 0)))
    return result


def run(out):
    counts = board_counts(rows(INPUT / "night_board.csv"))
    census = size_counts(rows(INPUT / "night_sectors.csv"))
    shifts = shift_counts(rows(INPUT / "night_shifts.csv"))
    save(out / "board.csv", [counts])
    save(out / "sectors.csv", census)
    save(out / "shifts.csv", shifts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    run(parser.parse_args().out)
