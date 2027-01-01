"""One-time installation with support expensed at delivery; no repeats or renewal upside."""
from dataclasses import dataclass, replace
from pathlib import Path
import argparse

import numpy as np

from .core import save

TRAIN, VERIFY = 180270101, 180270102


@dataclass(frozen=True)
class Job:
    sites: int
    price: int
    leads: float = 8
    buy: float = .25
    refund: float = .05
    time: float = 1
    rival: int = 100_000
    saving: float = 1
    development: int = 3_000_000
    slump: bool = False
    market: int = 100_000
    presell: bool = False
    attrition: float = 0

    @property
    def eligible(self):
        return sum(self.price+20_000 <= .8*6*min(h*20_000*self.saving, self.rival)
                   for h in (2, 4, 6, 8))/4

    @property
    def hours(self):
        return (5+3*self.sites)*self.time

    @property
    def contribution(self):
        return self.sites*(self.price*(1-self.refund-.033)-10_000)-self.hours*30_000


def simulate(j, n, seed):
    gen = [np.random.default_rng(x) for x in np.random.SeedSequence(seed).spawn(5)]
    out, total, orders, refunded, queue, unsold = np.zeros((6, n), np.int64)
    balance, worst = np.zeros((2, n))
    last = np.zeros((3, n))
    launched = np.full(n, not j.presell)
    stopped = np.zeros(n, bool)
    for t in range(12):
        rate = j.leads*(.5 if j.slump and t >= 9 else 1)
        contacts = np.minimum(gen[0].poisson(rate, n), j.market-total)
        contacts = np.where(stopped, 0, contacts)
        contacts = np.where(launched, contacts, np.minimum(contacts, 24-total))
        total += contacts
        fit = gen[1].binomial(contacts, j.eligible)
        demand = gen[2].binomial(fit, j.buy)
        queue += demand
        opening = ~launched & (queue >= 3)
        queue -= gen[3].binomial(queue, j.attrition)*opening
        launched |= opening
        budget = 160-15-contacts
        if (budget < 0).any():
            raise ArithmeticError("sales alone over capacity")
        sold = np.where(launched & ~stopped, np.minimum(queue, (budget/j.hours).astype(int)), 0)
        fail = gen[4].binomial(sold, j.refund)
        unsold += np.where(launched, queue-sold, 0)
        queue = np.where(launched, 0, queue)
        orders += sold
        refunded += fail
        out += contacts+15*~stopped
        month = (j.sites*((sold-fail)*j.price-.033*j.price*sold-10_000*sold)
                 -30_000*sold*j.hours - 45_000*contacts - 600_000*~stopped)
        balance += month
        worst = np.minimum(worst, balance)
        stopped |= (balance <= -1_500_000) | (~launched & ((total >= 24) | (t >= 2)))
        if t >= 9:
            last[t-9] = month
    net = balance-launched*j.development
    ok = launched & ~stopped & (net > 0) & (last > .01).all(axis=0)
    income = last.mean(axis=0)
    return dict(sites=j.sites, price=j.price, leads=j.leads, seed=seed, paths=n,
                eligible_pct=100*j.eligible, contribution=j.contribution,
                inquiries=total.mean(), delivered=orders.mean(), retained=(orders-refunded).mean(),
                rejected=unsold.mean(), hours=(out+orders*j.hours).mean(),
                launched_pct=100*launched.mean(), year_mean=net.mean(),
                year_p05=np.percentile(net, 5), year_median=np.median(net),
                draw_p95=np.percentile(-worst, 95), last_mean=income.mean(),
                stop_pct=100*stopped.mean(), win_pct=100*ok.mean(),
                target_pct=100*(ok & (income >= 1_000_000)).mean())


def cases(j):
    return dict(base=j, presale=replace(j, presell=True),
                cancellations=replace(j, presell=True, attrition=.25),
                low_buy=replace(j, buy=.125), slower=replace(j, time=1.5),
                rival=replace(j, rival=60_000), half_savings=replace(j, saving=.5),
                build=replace(j, development=9_000_000), refund=replace(j, refund=.15),
                slump=replace(j, slump=True), limited=replace(j, market=60),
                warm=replace(j, buy=.5))


def run(out):
    grid, limits, stress = [], [], []
    for s in (1, 3, 5):
        trial = {}
        for leads in (8, 12):
            for price in (180000, 240000, 300000, 360000):
                j = Job(s, price, leads)
                row = simulate(j, 5000, TRAIN)
                grid.append(row)
                if j.eligible and leads == 8:
                    trial[j] = row
        top = max(trial, key=lambda x: (trial[x]["target_pct"], trial[x]["year_mean"]))
        for k in range(1, 25):
            limits.append(simulate(replace(top, leads=k), 20_000, VERIFY))
        for name, case in cases(top).items():
            stress.append(dict(case=name, **simulate(case, 20_000, VERIFY)))
    save(out/"install_grid.csv", grid)
    save(out/"install_limits.csv", limits)
    save(out/"install_stress.csv", stress)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    run(parser.parse_args().out)
