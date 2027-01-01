"""Public asking prices and hypothetical owner-operated economics. Unit: KRW 10,000."""
import argparse
import csv
import math
import subprocess
import tempfile
from datetime import date
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from experiments.balance import search

ROOT = Path(__file__).resolve().parent
PLANS = {"fixed": (24.5, 0, 0), "discount": (24.5, .25, 2)}
RUNS, SEED = 10000, 13700000


def read_asks(path):
    seen, fingerprints, sources = set(), set(), set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            key = row["id"]
            url = urlsplit(row["url"])
            seq = parse_qs(url.query).get("seq", [""])[0]
            if url.scheme != "https" or not url.hostname or not key:
                raise ValueError("missing case or source")
            source = (url.hostname.removeprefix("www."), seq or url.path)
            if row["confirmed"]:
                date.fromisoformat(row["confirmed"])
            for col in ("exclusive_m2", "supply_m2", "deposit_w", "rent_w",
                        "management_w", "parking"):
                v = float(row[col]) if row[col] else None
                if v is not None and (not math.isfinite(v) or v < 0):
                    raise ValueError(col)
                row[col] = v
            size = row["exclusive_m2"]
            if not size or not row["rent_w"] or (row["supply_m2"] or 0) < size:
                raise ValueError("area or rent")
            signature = (row["area"], round(size, 1), row["rent_w"], row["deposit_w"])
            if key in seen or source in sources or signature in fingerprints:
                raise ValueError("possible duplicate: " + key)
            seen.add(key)
            sources.add(source)
            fingerprints.add(signature)
            if row["scope"] == "trial" and (
                    not row["management_w"] or not row["confirmed"]
                    or row["use"] != "업무시설" or not 90 <= size*.3025 <= 110):
                raise ValueError("review before trial: " + key)
            yield row


def normalize(row):
    py = row["exclusive_m2"] * .3025
    rent, mgmt = row["rent_w"], row["management_w"]
    total = rent + mgmt if mgmt else None
    return dict(id=row["id"], area=row["area"], scope=row["scope"], py=py,
                rent_w_py=rent/py, known_month_w=total,
                known_w_py=total/py if total else None)


def boundary(rent, management, extra, vacant, offer, paid=.99, idle=0):
    cap, cut, grace = offer
    costs = management + extra + 10  # fit-out allocation
    target = rent*(12-vacant)/12 - idle*vacant/12 + 10 + costs + 26
    def passing(left):
        return "|".join(str(n) for n in range(1, 21)
                        if n*(cap-cut*(n == 20 or left))*paid >= target)
    return dict(costs_w=costs, full_required_w=target/(20*paid),
                full_margin_w=20*(cap-cut)*paid-target,
                seats=passing(False), grace_seats=passing(grace > 0))


def run(out, exe, asks):
    rows = list(read_asks(asks))
    out.mkdir(parents=True, exist_ok=True)
    search.save(out/"normalized.csv", [normalize(row) for row in rows])
    edges, trials = [], []
    for name, offer in PLANS.items():
        paths = {r: search.simulate(exe, offer, search.market(r), RUNS, SEED)
                 for r in (1, 2, 3, 4)}
        for row in rows:
            if row["scope"] != "trial":
                continue
            for extra in (0, 40):
                for vacant, share in ((0, 0), (2, 0), (2, 1), (4, 0), (4, 1)):
                    idle = share * row['management_w']
                    args = dict(id=row["id"], plan=name, extra_w=extra, vacant=vacant, idle_w=idle)
                    rent = row["rent_w"]
                    edge = boundary(rent, row["management_w"], extra, vacant, offer, idle=idle)
                    edges.append(dict(**args, **edge))
                    for rate, data in paths.items():
                        stats = search.evaluate(data, 26, vacant=vacant,
                                                costs=edge["costs_w"], rent=rent, idle_cost=idle)
                        trials.append(dict(**args, rate=rate, paths=RUNS, **stats))
    if not trials:
        raise ValueError("no eligible cases")
    search.save(out/"edges.csv", edges)
    search.save(out/"trials.csv", trials)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--asks", type=Path, default=ROOT/"asks.csv")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp)/"market"
        subprocess.run(["g++", "-std=c++17", "-O3", str(search.ROOT/"market.cpp"),
                        "-o", str(exe)], check=True)
        run(args.out, exe, args.asks)
