"""Value relative to doing the job for free or keeping current capacity idle."""
from dataclasses import replace
import math

import numpy as np

from experiments.balance.search import wilson

from .business import GROSS_PRICES, Report
from .challenge import room_test
from .core import (HORIZON, Market, PER_REQUEST, PLATFORM_MIN, PREMIUM, PRICE,
                   PROCESSING, VAT, save)
from .paths import LIGHT, simulate

SEED, DAYS = 80270101, 90270101
WAGE, SWITCH = 20_000, 3
CONSUMABLES = 25_000
CHECK = 100_000


def signal_value(a, b, p, accuracy):
    """Improvement from one symmetric binary signal vs the best constant action."""
    if not 0 <= p <= 1 or not .5 <= accuracy <= 1:
        raise ValueError("invalid state mix or signal")
    # After either signal the customer chooses the better of keep (0) or convert.
    left, right = (1-p)*a, p*b
    best = (max(0, left*accuracy+right*(1-accuracy))
            + max(0, left*(1-accuracy)+right*accuracy))
    return max(0, best-max(0, left+right))


def additional_value(results):
    output = []
    for r in results:
        a, b, p = r["low_value"], r["high_value"], r["high_weight"]
        free = signal_value(a, b, p, .7)
        for accuracy in (.80, .90, .95):
            paid = signal_value(a, b, p, accuracy)
            if not free <= paid+.001 <= r["evpi"]+.002:
                raise ArithmeticError("information cannot exceed perfect resolution")
            extra = paid-free-CHECK
            output.append(dict(site=r["site"], pre=r["pre"], flow=r["flow"], check=r["check"],
                               high_weight=p, evpi=r["evpi"], free_accuracy=.7, accuracy=accuracy,
                               free_value=free, paid_value=paid, extra_cost=CHECK,
                               max_gross_price=max(0, extra), net_330=extra-330_000,
                               net_440=extra-440_000))
    return output


def eligible():
    for gross in GROSS_PRICES:
        r = Report(gross=gross)
        t = r.threshold(80)
        need = t["paid_needed"]
        for share in (.10, .25, .5, .75, 1):
            pool = round(80*share)
            ceiling = min(pool, t["capacity"])
            yield dict(gross=gross, inquiries=80, eligible=pool, eligible_pct=100*share,
                       capacity=t["capacity"], paid_needed=need, conditional_min_pct=100*need/pool,
                       possible=int(ceiling >= need), max_expected=ceiling*r.unit-r.fixed-80*r.lead)


def reuse(p, m, foregone, saved):
    """Matched paths for direct administration and low-cost software, no attributed leads."""
    if min(foregone, saved) < 0 or saved*WAGE > m.ops:
        raise ValueError("invalid alternative or labor saving")
    months = p.active.sum(axis=0)
    started = months > 0
    desks = p.occupied.sum(axis=0)
    paid = (desks-p.unpaid.sum(axis=0))*PRICE
    gross = paid*(1-PROCESSING) - desks*PRICE*VAT/(1+VAT)
    self_run = (gross - months*(m.ops+foregone*p.cap) - desks*CONSUMABLES
                - m.fixed_fit*started - PER_REQUEST*p.applications.sum(axis=0))
    gain = months*(WAGE*saved-LIGHT["fee"])-started*SWITCH*WAGE
    cm = (months*(LIGHT["fee"]-LIGHT["support"])
          - started*LIGHT["onboard"]-p.new.sum(axis=0)*LIGHT["join"])
    # Positive benefit over self-management in addition to the original three gates.
    owner = self_run+gain
    owner_ok = started & (owner >= PREMIUM*HORIZON)
    platform_ok = started & (cm >= PLATFORM_MIN*months)
    valid = owner_ok & platform_ok & (gain > 0)
    lo, hi = wilson(valid.mean(), len(valid))
    s = started
    return dict(cap=p.cap, case=m.name, pre=m.pre, flow=m.flow, foregone_per_seat=foregone,
                hours_saved=saved, seed=p.seed, paths=len(valid), launch_pct=100*s.mean(),
                self_monthly=self_run.mean()/HORIZON, subscription_monthly=owner.mean()/HORIZON,
                subscription_p05=np.percentile(owner, 5)/HORIZON,
                self_pass_pct=100*(s & (self_run >= PREMIUM*HORIZON)).mean(),
                owner_pct=100*owner_ok.mean(), platform_pct=100*platform_ok.mean(),
                advantage_per_open_month=(gain[s]/months[s]).mean() if s.any() else None,
                saved_hours_break_even_avg=((LIGHT["fee"]/WAGE+SWITCH/months[s]).mean()
                                            if s.any() else None),
                joint_pct=100*valid.mean(), lo95=max(0., lo), hi95=min(100., hi))


def spare_seats():
    normal = Market(name="reuse_base", ops=200_000, pre=8, flow=2, fixed_fit=600_000, reuse=True)
    stress = replace(normal, name="reuse_adverse", ops=400_000, pre=5, flow=1, qualify=.35,
                     cancel=.25, churn=.08, bad=.05)
    finance, rooms = [], []
    for count in (4, 8, 12):
        for m in (normal, stress):
            p = simulate(count, m, 10_000, SEED)
            for foregone in (0, 70_000, 140_000):
                for saved in (0, 4, 6):
                    finance.append(reuse(p, m, foregone, saved))
        for i, (resource, duration, requests, units) in enumerate(
                (("booth", 25, 32, 2), ("meeting", 50, 12, 1))):
            for fraction in (1, .25):
                for peak in (False, True):
                    trials = room_test(resource, count, duration, requests*fraction,
                                       units, peak, 10_000, DAYS+i)
                    rooms.extend(dict(load=fraction, **r) for r in trials)
    return finance, rooms


def run(out, information):
    finance, rooms = spare_seats()
    save(out/"spare.csv", finance)
    save(out/"spare_rooms.csv", rooms)
    save(out/"paid_value.csv", additional_value(information))
    save(out/"eligible.csv", list(eligible()))
