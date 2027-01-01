"""Annual B2B service, conditional on customers and including the pre-sale funnel."""
import argparse
from pathlib import Path

import numpy as np

from .core import save

TRAIN, VERIFY = 190270101, 190270102
N = 30_000
PRICE, SETUP = 55_000, 30_000


def qualify(hours, rival=80_000, tax=1):
    return (12*PRICE+SETUP)*tax+20_000 <= .8*12*min(hours*20_000, rival)


def operate(sites, firms, n, seed, *, support=1, exit_rate=.01, lost=0, development=3_000_000):
    rng, payment = [np.random.default_rng(s) for s in np.random.SeedSequence(seed).spawn(2)]
    active = np.full(n, firms-lost, dtype=np.int64)
    hours, margin = np.zeros((2, 12, n))
    bank = np.full(n, -1_200_000., dtype=float)
    need = -bank
    for t in range(12):
        billed = sites*active*(PRICE+(SETUP if t == 0 else 0))
        bad = payment.binomial(active, .03)
        paid = sites*(active-bad)*(PRICE+(SETUP if t == 0 else 0))
        hours[t] = 15+support*active*(.25+.15*sites)+(firms*(1+sites) if t == 0 else 0)
        cash_cost = 150_000+4000*sites*active+.033*billed
        need = np.maximum(need, cash_cost-bank)
        bank += paid-cash_cost
        margin[t] = paid-cash_cost-hours[t]*30000
        if t < 11:
            active -= rng.binomial(active, exit_rate)
    net = margin.sum(axis=0)-development
    last = margin[-3:].mean(axis=0)
    viable = (margin[-3:] > .01).all(axis=0) & (hours.max(axis=0) <= 160)
    return net, last, viable, need, active, hours.max(axis=0)


def report(values, selling):
    net, last, viable, need, active, hours = values
    total = net-selling
    win = (total > 0) & viable
    return dict(mean=total.mean(), p05=np.percentile(total, 5), median=np.median(total),
                end_mean=last.mean(), end_count=active.mean(), max_hours=hours.max(),
                recovery_pct=100*win.mean(), target_pct=100*(win & (last >= 1_000_000)).mean(),
                reserve_ex_sales=np.percentile(need, 95))


def presales(sites, firms, values, limit, prob, stop, seed=VERIFY+100):
    # Count every contact, not just the ones that result in a commitment.
    n = len(values[0])
    rng = np.random.default_rng(seed)
    eligible = sum(qualify(h) for h in (2, 4, 6, 8))/4
    count, costs, used = np.zeros((3, n), dtype=np.int64)
    for j in range(limit):
        expense = 45_000+(600_000 if j % 12 == 0 else 0)
        try_next = (count < firms) & (costs+expense <= stop)
        used += try_next
        costs += expense*try_next
        count += (rng.random(n) < eligible*prob) & try_next
    start = count >= firms
    net, last, viable, *_ = values
    total = net*start-costs
    target = start & (total > 0) & viable & (last >= 1_000_000)
    return dict(sites=sites, firms=firms, max_contacts=limit, eligible=eligible,
                conditional=prob, budget=stop, used_mean=used.mean(), cost_mean=costs.mean(),
                launch_pct=100*start.mean(), goal_pct=100*target.mean(),
                profitable_pct=100*(total > 0).mean(), mean=total.mean(),
                median=np.median(total), p05=np.percentile(total, 5))


def run(out):
    table, stress, funnel = [], [], []
    for sites in (5, 10, 15):
        pick = None
        for firms in range(2, 11):
            v = operate(sites, firms, 10_000, TRAIN)
            result = report(v, firms*360_000)
            table.append(dict(sites=sites, firms=firms, **result))
            if pick is None and result["target_pct"] >= 80:
                pick = firms
        if pick is None:
            continue
        for name, params in (("base", {}), ("lose_one", dict(lost=1)),
                             ("exit", dict(exit_rate=.04)), ("support", dict(support=2)),
                             ("cost", {}), ("build", dict(development=9_000_000)),
                             ("combined", dict(support=2, lost=1, exit_rate=.04))):
            v = operate(sites, pick, N, VERIFY, **params)
            if name == "base":
                for limit in (12, 24, 36):
                    for prob in (.125, .25, .5):
                        for stop in (1_500_000, 3_420_000):
                            funnel.append(presales(sites, pick, v, limit, prob, stop))
            selling = pick*360_000*(2 if name in ("cost", "combined") else 1)
            stress.append(dict(sites=sites, firms=pick, case=name, sales_cost=selling,
                               **report(v, selling)))
    save(out/"anchor_grid.csv", table)
    save(out/"anchor_stress.csv", stress)
    save(out/"anchor_funnel.csv", funnel)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    run(parser.parse_args().out)
