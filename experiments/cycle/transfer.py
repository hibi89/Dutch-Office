"""Upper bounds for any fee transfer and a stand-alone, anonymous building screen."""
import argparse
import math
from pathlib import Path

import numpy as np

from .core import (INPUT, FEE, HORIZON, JOIN, ONBOARD, PER_FIRM, PER_REQUEST, PLATFORM_MIN,
                   PREMIUM, PRICE, PROCESSING, SUPPORT, VAT, Site, alternative, boundary,
                   evidence, price, rows, save, setup, sites, unit_rate)
from .paths import CASES, LIGHT, min_rate, simulate, tariff
from .replicate import normalize


SEED, RUNS = 140270101, 10_000
MODELS = {"C": dict(fee=FEE, support=SUPPORT, join=JOIN, onboard=ONBOARD), "C_light": LIGHT}
MARKETS = CASES[:2]


def study_sites():
    found = sites()
    record, = [r for r in normalize(rows(INPUT/"replication.csv")) if r["site"] == "Y1"]
    found["Y1"] = Site("Y1", record["exclusive_py"], record["deposit"], record["rent"],
                       record["management"], found["SS"].furniture)
    return tuple(found.values())


def capacity_limit(site):
    return min(100, math.floor(.4*site.py/1.2))


def anonymous(area_m2, deposit, rent, management):
    if (not math.isfinite(area_m2) or not 0 < area_m2 <= 100_000 or
            any(type(v) is not int or not 0 <= v <= 10**12 for v in (deposit, rent, management))
            or not rent):
        raise ValueError("supply verified costs in whole KRW and exclusive area in square metres")
    _, costs = evidence()
    site = Site("local", area_m2*.3025, deposit, rent, management, costs["desk"]+costs["chair"])
    if capacity_limit(site) < 16:
        raise ValueError("not enough area for the 16-seat lower edge of this study")
    return site


def income_before_fee(p, site, m, discount):
    """Owner's incremental KRW across all 24 months including unsuccessful openings."""
    rates = tariff(p.occupied, p.cap, discount)
    if np.any(rates > PRICE) or np.any(np.diff(rates, axis=0) > 10_000):
        raise ValueError("tenant tariff violation")
    occupied = p.occupied.astype(np.int64)
    billed = (occupied*rates).sum(axis=0)
    paid = ((occupied-p.unpaid)*rates).sum(axis=0)
    common = p.active.sum(axis=0)*(site.management+m.ops)
    recruiting = p.pre.sum(axis=0)*site.management*m.idle_share
    return (paid*(1-PROCESSING) - billed*VAT/(1+VAT)
            - PER_FIRM*occupied.sum(axis=0) - PER_REQUEST*p.applications.sum(axis=0)
            - common - recruiting - setup(site, m, p.cap)*p.start.sum(axis=0)
            - alternative(site, m)*(p.pre | p.active).sum(axis=0))


def intervals(before, active, registrations, terms):
    """Closed, integer-KRW intervals. Sentinel [1, 0] for a non-launch."""
    months = np.maximum(1, active)
    direct = terms["onboard"]+registrations*terms["join"]
    lower = terms["support"]+PLATFORM_MIN+(direct+months-1)//months
    upper = np.floor((before-HORIZON*PREMIUM)/months+1e-7)
    return np.where(active, lower, 1), np.where(active, upper, 0).astype(np.int64)


def peak_overlap(lower, upper):
    """Largest number of paths sharing a single fee, without reporting a fitted price."""
    possible = lower <= upper
    k = np.count_nonzero(possible)
    if not k:
        return 0
    start = np.sort(lower[possible])
    end = np.sort(upper[possible])
    # At each left endpoint include all ties and remove only strictly earlier endings.
    return int(np.max(np.arange(1, k+1)-np.searchsorted(end, start, side="left")))


def summary(before, active, registrations, terms, tests):
    low, high = intervals(before, active, registrations, terms)
    fixed = int(np.count_nonzero((low <= terms["fee"]) & (terms["fee"] <= high)))
    best = peak_overlap(low, high)
    oracle = int(np.count_nonzero(low <= high))
    opened = int(np.count_nonzero(active))
    if not 0 <= fixed <= best <= oracle <= opened <= len(active):
        raise ArithmeticError("interval count ordering")
    correction = math.sqrt(math.log(tests/.05)/(2*len(active)))
    return dict(launched=opened, current_pass=fixed, best_common_pass=best,
                any_fee_pass=oracle, any_fee_pct=100*oracle/len(active),
                upper95_pct=min(100., 100*(oracle/len(active)+correction)),
                delta_at_current=np.mean(before-terms["fee"]*active)/HORIZON)

def static(site, market, cap, discount, terms, cache):
    edge = boundary(site, market, cap, discount)
    fixed = edge["monthly_fixed"]-FEE+terms["fee"]
    total = fixed+edge["alternative"]+PREMIUM
    unit = unit_rate(market.bad)
    required = math.ceil((total/cap+PER_FIRM)/unit)
    seats = [n for n in range(1, cap+1)
             if n*(price(n, cap, discount)*unit-PER_FIRM) >= total]
    launch = math.ceil(.8*cap)
    viable = next((n for n in seats if n >= launch), None)
    k = (cap, viable, market)
    if k not in cache:
        cache[k] = min_rate(cap, viable, market)
    return dict(full_gross_required=required, full_gross_charged=edge["price_full"],
                steady_min=min(seats, default=None), launch=launch, viable_at_or_above_launch=viable,
                pre_rate_bound=cache[k], steady_replacement_min=edge["monthly_requests_lower"])


def analyze(buildings, runs=RUNS):
    limits = {s.key: capacity_limit(s) for s in buildings}
    if len(limits) != len(buildings) or not limits or min(limits.values()) < 16:
        raise ValueError("a unique identifier and room for 16 seats required")
    tests = sum(v-15 for v in limits.values())*len(MARKETS)*2*len(MODELS)
    cache = {}
    for cap in range(16, max(limits.values())+1):
        for i, market in enumerate(MARKETS):
            seed = int(np.random.SeedSequence([SEED, cap, i]).generate_state(1)[0])
            p = simulate(cap, market, runs, seed)
            active = p.active.sum(axis=0)
            registrations = p.new.sum(axis=0)
            for s in buildings:
                if cap > limits[s.key]:
                    continue
                for discount in (False, True):
                    before = income_before_fee(p, s, market, discount)
                    for name, terms in MODELS.items():
                        yield dict(site=s.key, cap=cap, case=market.name,
                                   plan="discount" if discount else "fixed", model=name,
                                   fee=terms["fee"], seed=seed, paths=runs, cells=tests,
                                   **static(s, market, cap, discount, terms, cache),
                                   **summary(before, active, registrations, terms, tests))


def run(out):
    save(out/"fee_bounds.csv", list(analyze(study_sites())))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Offline fee limits for a hypothetical office. "
                                     "Use whole KRW excluding VAT. No address or identifying data.")
    parser.add_argument("--m2", type=float, required=True, help="exclusive area, not supply area")
    for key in ("deposit", "rent", "management"):
        parser.add_argument("--"+key, type=int, required=True)
    parser.add_argument("--out", type=Path, required=True, help="new .csv file outside the public repository")
    args = parser.parse_args(argv)
    if args.out.suffix.lower() != ".csv" or args.out.exists():
        parser.error("choose a new CSV filename")
    if Path(__file__).resolve().parents[2] in args.out.resolve().parents:
        parser.error("keep private material outside the public repository")
    try:
        site = anonymous(args.m2, args.deposit, args.rent, args.management)
    except ValueError as exc:
        parser.error(str(exc))
    result = list(analyze((site,)))
    save(args.out, result)
    print(f"{len(result)} synthetic scenarios. Upper bound, not a forecast or launch clearance.")
    for m in MARKETS:
        group = [r for r in result if r["case"] == m.name]
        print(m.name, "simultaneous upper bound across fees and capacities",
              f"{max(r['upper95_pct'] for r in group):.2f}%")


if __name__ == "__main__":
    main()
