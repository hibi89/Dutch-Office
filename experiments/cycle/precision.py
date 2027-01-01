"""Paired numerical error for the one near-price case. See docs/cycle/PRECISION.md."""
from math import sqrt
import numpy as np

from .core import (INPUT, HORIZON, PREMIUM, Site, Market, evidence, rows, save)
from .diagnostic import self_managed
from .extension import CHECK, signal_value
from .business import Report
from .market_fit import maximum_price, price_floor
from .frontier import exact_month
from .paths import simulate
from .replicate import normalize

SEED, BATCHES, RUNS = 130270101, 282, 10_000


def moments(batches=BATCHES, runs=RUNS):
    src, = [r for r in normalize(rows(INPUT/"replication.csv")) if r["site"] == "Y1"]
    _, prices = evidence()
    site = Site("Y1", src["exclusive_py"], src["deposit"], src["rent"],
                src["management"], prices["desk"]+prices["chair"])
    m = Market()
    first, second = np.zeros(2), np.zeros((2, 2))
    n = batches*runs
    if not 1 < n <= 3_000_000:
        raise ValueError("unsupported sample")
    for batch in range(batches):
        p = simulate(28, m, runs, [SEED, batch])
        b = (self_managed(p, site, m, False)-PREMIUM)*HORIZON
        a = b-(12_000_000-m.fixed_fit)*p.start.sum(axis=0)
        v = np.array([a, b])
        first += v.sum(axis=1)
        second += (v[:, None]*v[None, :]).sum(axis=2)
    mean = first/n
    cov_mean = (second-n*np.outer(mean, mean))/(n-1)/n
    return n, mean, cov_mean


def analyze(n, mean, cov_mean, accuracy=.90):
    """Use the chosen linear form only if every branch's interval avoids zero."""
    branches = []
    def choose(rate):
        weights = np.array([[rate, 1-rate], [1-rate, rate]])/2
        out = np.zeros(2)
        for j, w in enumerate(weights):
            est = float(w @ mean)
            se = sqrt(max(0., float(w @ cov_mean @ w)))
            branches.append(dict(rate=rate, signal=j, expected=est, se=se,
                                 stable=int(abs(est) > 1.96*se), convert=int(est > 0)))
            if est > 0:
                out += w
        return out
    free, paid = choose(.7), choose(accuracy)
    w = paid-free
    ceiling = float(w @ mean)-CHECK
    independent = signal_value(*mean, .5, accuracy)-signal_value(*mean, .5, .7)-CHECK
    if abs(ceiling-independent) > .001:
        raise ArithmeticError("wrong branch")
    stable = all(b["stable"] for b in branches)
    se = sqrt(max(0., float(w @ cov_mean @ w))) if stable else None
    width = 1.96*se if stable else None
    return dict(seed=SEED, paths=n, low=mean[0], high=mean[1], accuracy=accuracy, free=.70,
                check_cost=CHECK, advantage=ceiling, se=se,
                lower=ceiling-width if stable else None, upper=ceiling+width if stable else None,
                net_330=ceiling-330_000, stable=int(stable)), branches


def refined(records):
    for r in records:
        for orders in (14, 15, 16, 20, 21, 22, 27):
            low = price_floor(Report(), 80, orders)
            for recovery in (False, True):
                top = maximum_price(r["low"], r["high"], .5, .70, r["accuracy"], CHECK, recovery)
                yield dict(orders=orders, inquiries=80, accuracy=r["accuracy"], vat_recovered=int(recovery),
                           floor=low, ceiling=top, headroom=top-low, share_needed=100*orders/80,
                           enough_at_25pct_eligible=int(orders <= 20))


def run(out):
    stats = moments()
    key, branches = analyze(*stats)
    cases = [analyze(*stats, a)[0] for a in (.85, .89, .91, .95)]
    save(out/"precision.csv", [key, *cases])
    save(out/"precision_branches.csv", branches)
    save(out/"refined_window.csv", list(refined([key, *cases])))
    small = Report(gross=280_000)
    save(out/"buyer_ceiling.csv", [
        dict(gross=small.gross, inquiries=80, conversion_pct=100*p,
             required=small.threshold(80)["paid_needed"], **exact_month(small, 80, p))
        for p in (.15, .20, .25, .275, .30)])


if __name__ == "__main__":
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    run(parser.parse_args().out)
