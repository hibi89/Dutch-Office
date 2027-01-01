"""Pre-launch feasibility and evidence burden, not observed 2027 sales."""
import argparse
from dataclasses import replace
from pathlib import Path

import numpy as np

from .business import Report
from .core import ROOT, save, rows
from .paths import CASES, LIGHT, simulate, evaluate
from .transfer import study_sites

SEED = 150270101
N = 50_000
BASE = Report(gross=280_000)
LEAN = replace(BASE, hours=3, traffic=0, review_hours=.1)
SCENARIOS = (
    ("manual", BASE, 80, .25, .50),
    ("short", replace(BASE, hours=3), 80, .25, .50),
    ("organic", replace(BASE, hours=3, traffic=0), 80, .25, .50),
    ("lean", LEAN, 80, .25, .50),
    ("thin", LEAN, 40, .25, .50),
    ("scarce", LEAN, 80, .10, .50),
    ("strong", LEAN, 80, .25, .80),
    ("rework", replace(LEAN, hours=4.5, refund=.1), 80, .25, .50),
    ("channel_cost", replace(LEAN, traffic=3750), 80, .25, .50),
)


def space():
    site, = [s for s in study_sites() if s.key == "Y1"]
    for i, case in enumerate((CASES[0], CASES[1], CASES[3], CASES[5])):
        for j, (pre, flow) in enumerate(((24, 4), (32, 6), (40, 8))):
            m = replace(case, pre=pre, flow=flow)
            p = simulate(30, m, 20_000, SEED+i*3+j)
            yield evaluate(p, site, m, **LIGHT)


def pilot(name, r, volume, q, pay, n=N, *, seed=SEED+100, end=9, slump=False, setup=0):
    # Reuse each scenario's prefix across the different lengths. Equivalent
    # funnels use common draws. A stopped business is never allowed to restart.
    rng = [np.random.default_rng(s) for s in np.random.SeedSequence(seed).spawn(4)]
    balance = np.zeros(n)
    lowest = np.zeros(n)
    stopped = np.zeros(n, dtype=bool)
    streak = np.zeros(n, dtype=int)
    delivered = np.zeros(n, dtype=int)
    for t in range(1, end+1):
        leads = rng[0].poisson(volume//2 if slump and t > end-3 else volume, n)
        valid = rng[1].binomial(leads, q)
        demand = rng[2].binomial(valid, pay)
        remaining = r.limit-r.fixed_hours-r.review_hours*leads
        if (remaining < 0).any():
            raise ArithmeticError("lead volume exceeds time budget")
        sold = np.minimum(demand, np.floor(remaining/r.hours).astype(int))
        refunds = rng[3].binomial(sold, r.refund)
        margin = ((sold-refunds)*r.net-sold*(r.hours*r.wage+r.artifact+r.gross*r.processing)
                  - leads*r.lead-r.fixed)
        delivered += np.where(stopped, 0, sold)
        balance += np.where(stopped, 0, margin)
        lowest = np.minimum(lowest, balance)
        stopped |= balance <= -1_500_000
        streak = np.where((margin > .01) & ~stopped, streak+1, 0)
        if setup and t == end:
            yield dict(months=t, seed=seed, paths=n, pay=pay, extra_hours=r.fixed_hours-15,
                       traffic=r.traffic, slump=int(slump), setup=setup,
                       after_setup_mean=balance.mean()-setup,
                       after_setup_p05=np.percentile(balance, 5)-setup,
                       stopped_pct=100*stopped.mean(),
                       recovered_pct=100*(balance > setup).mean(),
                       ready_pct=100*((streak >= 3) & (balance > setup)).mean())
        elif not setup and t in (2, 3, 6, 9):
            yield dict(scenario=name, months=t, paths=n, inquiries=volume, eligible=q,
                       pay=pay, hours=r.hours, traffic=r.traffic, review=r.review_hours,
                       refund=r.refund, gross=r.gross, mean_orders=delivered.mean(),
                       mean_profit=balance.mean(), p05_profit=np.percentile(balance, 5),
                       loss_reserve_p95=np.percentile(-lowest, 95),
                       stopped_pct=100*stopped.mean(), positive_pct=100*(balance > .01).mean(),
                       repeat_pct=100*((streak >= 3) & (balance > .01)).mean())


def lower(hits, n):
    z = 1.96
    p = hits/n
    return np.maximum(0, (p+z*z/(2*n)-z*np.sqrt(p*(1-p)/n+z*z/(4*n*n)))/(1+z*z/n))


def proof(n=N):
    base = rows(ROOT/"results"/"precision.csv")[0]
    loss, gain = float(base["low"]), float(base["high"])
    # At a 70% free signal both decisions retain the original lease.
    if .7*gain+.3*loss >= 0:
        raise ArithmeticError("recalculate free alternative first")
    for i, size in enumerate((15, 30, 60, 120, 240, 480)):
        for j, accuracy in enumerate((.90, .95, .98)):
            rng = np.random.default_rng(SEED+200+i*3+j)
            sensitivity, specificity = lower(rng.binomial(size, accuracy, (2, n)), size)
            net = .5*(sensitivity*gain+(1-specificity)*loss)-100_000-BASE.gross
            yield dict(per_state=size, total=size*2, assumed_accuracy=accuracy,
                       simulations=n, pass_pct=100*(net > 0).mean(),
                       median_net_lower=np.median(net))


def runway():
    for months in (3, 6, 9):
        for pay in (.5, .8):
            for hours, traffic in ((0, 0), (12, 0), (12, 3750)):
                r = replace(LEAN, fixed_hours=15+hours, traffic=traffic)
                for slump in ([False, True] if pay == .8 and traffic else [False]):
                    yield from pilot("cost", r, 80, .25, pay, seed=SEED+300+months,
                                     end=months, slump=slump, setup=3_000_000)


def run(out):
    save(out/"space.csv", list(space()))
    save(out/"pilot.csv", [row for scenario in SCENARIOS for row in pilot(*scenario)])
    save(out/"proof.csv", list(proof()))
    save(out/"runway.csv", list(runway()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    run(parser.parse_args().out)
