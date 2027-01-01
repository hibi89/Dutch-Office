"""Compressed decision rehearsal. Never treat model outcomes as buyer evidence."""
from dataclasses import dataclass, replace
from pathlib import Path
import argparse

import numpy as np

from .core import save
from .launch2027 import LEAN, lower

N = 30_000
SEEDS = (160270101, 160270102)
SETUP = 3_000_000
STOP = 1_500_000


@dataclass(frozen=True)
class Case:
    pay: float = .8
    traffic: int = 3750
    qualified: float = .25
    verified: float = .9
    timely: float = .98
    hours: float = 3
    refund: float = .05
    slump: bool = False


CASES = {f"p{round(100*p)}_{fee}": Case(pay=p, traffic=fee)
         for p in (.5, .65, .8) for fee in (0, 3750)}
CASES.update(half=Case(slump=True), weak_proof=Case(verified=.75),
             late=Case(timely=.95), rework=Case(hours=4.5, refund=.1),
             scarce=Case(qualified=.1))


def gates(balance, profits, customers, good, timely, stopped, shock_stop):
    if np.any((good > customers) | (timely > customers) | (good < 0) | (timely < 0)):
        raise ValueError("invalid delivery counts")
    funds = (balance > SETUP) & ~stopped
    repeat = funds & (profits > .01).all(axis=0)
    enough = repeat & (customers >= 30)
    benefit = enough & (lower(good, np.maximum(customers, 1)) >= .70)
    service = benefit & (100*timely >= 95*customers)
    return dict(recover=funds, repeat=repeat, volume=enough, value=benefit,
                service=service, stress=service & ~shock_stop)


def simulate(case, seed, size=N):
    r = replace(LEAN, fixed_hours=27, traffic=case.traffic,
                hours=case.hours, refund=case.refund)
    streams = [np.random.default_rng(s) for s in np.random.SeedSequence(seed).spawn(6)]
    balance, cash, reserve = np.zeros((3, size))
    cash -= 1_200_000
    reserve += 1_200_000
    stopped = np.zeros(size, bool)
    counts = np.zeros((3, size), np.int64)
    profit = np.zeros((3, size))
    for t in range(6):
        # Independent Poisson halves allow the paired shock to remove one channel.
        a, b = streams[0].poisson(40, (2, size))
        available = streams[1].binomial(a, case.qualified)
        other = streams[1].binomial(b, case.qualified)
        want = streams[2].binomial(available, case.pay)
        more = streams[2].binomial(other, case.pay)
        if t == 3:
            shadow = balance.copy()
            shadow_stop = stopped.copy()

        def month(leads, orders, inactive):
            budget = r.limit-r.fixed_hours-r.review_hours*leads
            if (budget < 0).any():
                raise ValueError("review overload")
            sold = np.where(inactive, 0, np.minimum(orders, (budget/r.hours).astype(int)))
            return sold

        reduced = t >= 3 and case.slump
        inquiries = a if reduced else a+b
        sold = month(inquiries, want if reduced else want+more, stopped)
        first = month(a, want, np.zeros_like(stopped))
        returned = streams[3].binomial(first, r.refund)
        refunds = np.where(stopped, 0, returned + streams[3].binomial(np.maximum(0, sold-first), r.refund))
        cost = r.fixed_cash + inquiries*r.traffic + sold*(r.artifact+r.gross*r.processing)
        cost = np.where(stopped, 0, cost)
        hours = r.fixed_hours+r.review_hours*inquiries+sold*r.hours
        reserve = np.maximum(reserve, cost-cash)
        retained = (sold-refunds)*r.net
        cash += retained-cost
        margin = np.where(stopped, 0, retained-cost-r.wage*hours)
        balance += margin
        if t >= 3:
            profit[t-3] = margin
            counts[0] += sold
            counts[1] += streams[4].binomial(sold-refunds, case.verified)
            counts[2] += streams[5].binomial(sold, case.timely)
            shadow_margin = ((first-returned)*r.net - first*(r.artifact+r.gross*r.processing
                             + r.hours*r.wage) - r.fixed - a*r.lead)
            shadow += np.where(shadow_stop, 0, shadow_margin)
            shadow_stop |= shadow <= -STOP
        stopped |= balance <= -STOP
    steps = gates(balance, profit, *counts, stopped, shadow_stop)
    return dict(paths=size, net_mean=(balance-SETUP).mean(),
                net_p05=np.percentile(balance-SETUP, 5),
                cash_p95=np.percentile(reserve, 95), stop_pct=100*stopped.mean(),
                **{k+"_pct": 100*v.mean() for k, v in steps.items()})


def run(out):
    save(out/"paired.csv", [dict(scenario=k, seed=s, **simulate(c, s))
                            for s in SEEDS for k, c in CASES.items()])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    run(parser.parse_args().out)
