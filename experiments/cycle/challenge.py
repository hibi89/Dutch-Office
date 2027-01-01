"""Counterexamples after initial screening. See docs/cycle/COUNTERTEST.md."""
import math
from dataclasses import replace

import numpy as np

from .core import HORIZON, PREMIUM, Market, save, sites
from .paths import simulate, evaluate
from .paths import LIGHT, CASES

HOLDOUT, INFO, DAYS = 50270101, 60270101, 70270101


def demand():
    output = []
    spaces = sites()
    for initial, renew in ((24, 4), (36, 8), (40, 8), (48, 8)):
        for source in (CASES[0], CASES[3], CASES[4], CASES[5]):
            m = replace(source, pre=initial, flow=renew)
            sample = simulate(32, m, 10_000, HOLDOUT)
            for site in spaces.values():
                for label, terms in (("C", {}), ("C_light", LIGHT)):
                    output.append(dict(model=label, **evaluate(sample, site, m, **terms)))
    return output


def information_value(a, b, probability_b):
    """Expected uplift from perfect resolution of one state vs best uninformed action."""
    if not 0 <= probability_b <= 1:
        raise ValueError("invalid state weight")
    p = probability_b
    best_known = (1-p)*max(0, a) + p*max(0, b)
    default = max(0, (1-p)*a+p*b)
    return max(0, best_known-default)


def uncertainty():
    output = []
    spaces = sites()
    for pre, flow in ((24, 4), (40, 8)):
        for name, pair in (("capacity", ((28, .5), (32, .5))), ("idle_share", ((32, 0), (32, 1)))):
            outcomes = {}
            for cap, share in pair:
                m = Market(pre=pre, flow=flow, idle_share=share)
                sample = simulate(cap, m, 10_000, INFO)
                for site in spaces.values():
                    delta = evaluate(sample, site, m, fee=0, support=0, join=0, onboard=0)["delta_all"]
                    outcomes.setdefault(site.key, []).append((delta-PREMIUM)*HORIZON)
            for key, (a, b) in outcomes.items():
                for weight in (.1, .25, .5, .75, .9):
                    value = information_value(a, b, weight)
                    output.append(dict(site=key, pre=pre, flow=flow, check=name, seed=INFO, runs=10_000,
                                       low_value=a, high_value=b, high_weight=weight, evpi=value,
                                       required_fraction_330=330_000/value if value > 0 else None,
                                       required_fraction_440=440_000/value if value > 0 else None))
    return output


def room_test(resource, seats, duration, requests, units, peak, days, seed):
    """First-come, first-served compared with pre-booking up to ten minutes earlier.
    All requests remain in the denominator, including moves, rejections and overtime.
    """
    size = (days, math.ceil(requests*seats/20))
    rng = np.random.default_rng(seed)
    times = rng.uniform(0, 480, size)
    if peak:
        times[:, :size[1]//2] = rng.uniform(120, 180, (days, size[1]//2))
    times.sort(axis=1)
    lengths = rng.uniform(.5*duration, 1.5*duration, size)
    result = []
    for policy in ("walk_in", "prebook"):
        free = np.zeros((days, units))
        idx = np.arange(days)
        delay = np.zeros(size)
        overtime = np.zeros(size, dtype=bool)
        for i in range(size[1]):
            first = free.argmin(axis=1)
            start = free[idx, first]
            earliest = times[:, i] - (10 if policy == "prebook" else 0)
            start = np.maximum(start, earliest)
            delay[:, i] = start-times[:, i]
            end = start+lengths[:, i]
            overtime[:, i] = end > 480
            free[idx, first] = np.where(overtime[:, i] & (policy == "prebook"), start, end)
        within = (np.abs(delay) <= 10) & ~overtime
        result.append(dict(resource=resource, seats=seats, units=units, policy=policy,
                           peak=int(peak), days=days, requested_daily=size[1], seed=seed,
                           on_time_pct=100*within.mean(), late_or_denied_pct=100*overtime.mean(),
                           shifted_over10_pct=100*(~within & ~overtime).mean(),
                           absolute_shift_p95_min=np.percentile(np.abs(delay[~overtime]), 95)
                           if (~overtime).any() else None,
                           passed=int(within.mean() >= .90)))
    return result


def facilities():
    records = []
    for k, (resource, duration, requests, count) in enumerate(
            (("booth", 25, 32, (4, 6)), ("meeting", 50, 12, (2, 4)), ("printer", 4, 60, (2, 3)))):
        for seats in (20, 22, 32):
            for units in count:
                for peak in (False, True):
                    records.extend(room_test(resource, seats, duration, requests, units, peak,
                                             10_000, DAYS+k))
    return records


def run(out):
    save(out/"countertest.csv", demand())
    information = uncertainty()
    save(out/"information.csv", information)
    save(out/"rooms.csv", facilities())
    return information
