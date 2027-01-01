"""Prospective branch bundles. No measured revenue or increase in occupancy."""
from dataclasses import dataclass, replace
from pathlib import Path
import argparse
import numpy as np

from .core import save

TRAIN, VERIFY = 170270101, 170270102


@dataclass(frozen=True)
class Offer:
    sites: int
    price: int
    setup: int
    leads: float = 8
    buy: float = .25
    churn: float = .04
    refund: float = .03
    support: float = 1
    acquisition: float = 1
    time_saved: float = 1
    alternative: int = 100_000
    tax: float = 1
    development: int = 3_000_000

    def eligible(self):
        cost = (6*self.price+self.setup)*self.tax+20_000
        return sum(cost <= .8*6*min(h*self.time_saved*20_000, self.alternative)
                   for h in (2, 4, 6, 8))/4

    def monthly_cm(self):
        return (self.sites*(self.price*(1-self.refund-.033)-4000)
                - self.support*(.25+.15*self.sites)*30_000)


def sim(o, n, seed):
    if (not 0 <= o.buy <= 1 or not 0 <= o.churn <= 1 or not 0 <= o.refund <= 1
            or o.sites not in (1, 3, 5) or o.leads < 0):
        raise ValueError("bad sales assumptions")
    sources = [np.random.default_rng(q) for q in np.random.SeedSequence(seed).spawn(6)]
    active, won, inquiries, issued, kept = np.zeros((5, n), dtype=np.int64)
    stopped = np.zeros(n, bool)
    over = np.zeros(n, bool)
    cumulative, bottom, last_hours = np.zeros((3, n))
    last = np.zeros((3, n))
    s = o.sites
    for t in range(12):
        active -= sources[0].binomial(active, o.churn)
        # After a stop, service remaining contracts, then shut off overhead.
        open_month = ~stopped | (active > 0)
        contacts = np.where(stopped, 0, sources[1].poisson(o.leads, n))
        fit = sources[2].binomial(contacts, o.eligible())
        new = sources[3].binomial(fit, o.buy)
        returned = sources[4].binomial(new, o.refund)
        lost = sources[5].binomial(active, o.refund)
        served = active+new
        hours = (15*open_month+contacts*o.acquisition+new*(1+s)
                 +served*(.25+.15*s)*o.support)
        over |= hours > 160
        active = served-returned-lost
        billed = s*(served*o.price+new*o.setup)
        collected = s*(active*o.price+(new-returned)*o.setup)
        profit = (collected-.033*billed-s*served*4000-contacts*15_000*o.acquisition
                  -150_000*open_month-hours*30_000)
        won += new
        inquiries += contacts
        issued += served
        kept += active
        cumulative += profit
        bottom = np.minimum(cumulative, bottom)
        stopped |= (cumulative <= -1_500_000) | over
        if t >= 9:
            last[t-9] = profit
            last_hours += hours/3
    net = cumulative-o.development
    ok = (net > 0) & (last > .01).all(axis=0) & ~stopped
    income = last.mean(axis=0)
    return dict(sites=s, price=o.price, setup=o.setup, leads=o.leads, seed=seed, paths=n,
                fit_pct=o.eligible()*100, monthly_cm=o.monthly_cm(),
                inquiries=inquiries.mean(), wins=won.mean(), end_accounts=active.mean(),
                billed_months=issued.mean(), retained_months=kept.mean(),
                year_mean=net.mean(), year_p05=np.percentile(net, 5),
                year_median=np.median(net), operating_draw_p95=np.percentile(-bottom, 95),
                last_mean=income.mean(), last_hours=last_hours.mean(),
                win_pct=100*ok.mean(), target_pct=100*(ok & (income >= 1_000_000)).mean(),
                stop_pct=100*stopped.mean(), overload_pct=100*over.mean())


def stresses(o):
    return dict(base=o, same_sites=replace(o, leads=24/o.sites),
                costly=replace(o, acquisition=2), churn=replace(o, churn=.08),
                less_saved=replace(o, time_saved=.5), low_buy=replace(o, buy=.125),
                support=replace(o, support=2), rival=replace(o, alternative=60_000),
                no_credit=replace(o, tax=1.1), development=replace(o, development=9_000_000),
                combined=replace(o, acquisition=2, support=2, churn=.08, buy=.125))


def run(out):
    search, stress, frontier = [], [], []
    for s in (1, 3, 5):
        offers = {}
        for p in (39_000, 59_000, 79_000):
            for fee in (0, 60_000):
                for leads in (4, 8, 12):
                    offer = Offer(s, p, fee, leads)
                    result = sim(offer, 5000, TRAIN)
                    search.append(result)
                    if leads == 8:
                        offers[offer] = result
        best = max(offers, key=lambda x: (offers[x]["win_pct"], offers[x]["year_mean"]))
        for name, case in stresses(best).items():
            stress.append(dict(case=name, **sim(case, 20_000, VERIFY)))
        for k in range(1, 21):
            frontier.append(sim(replace(best, leads=k), 20_000, VERIFY))
    save(out/"search.csv", search)
    save(out/"stress.csv", stress)
    save(out/"frontier.csv", frontier)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, type=Path)
    run(parser.parse_args().out)
