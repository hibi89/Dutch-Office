"""Paired startup and operations simulation. No contact, transactions or live demand."""
from dataclasses import dataclass
import math

import numpy as np

from experiments.balance.search import wilson
from .core import (HORIZON, Market, PRICE, CUT, PROCESSING, VAT, PER_FIRM, PER_REQUEST,
                   FEE, SUPPORT, ONBOARD, JOIN, PREMIUM, PLATFORM_MIN, alternative, setup)

LIGHT = dict(fee=100_000, support=35_000, join=1_000, onboard=30_000)
WINDOW = 3
CASES = (
    Market(),
    Market("adverse", vacancy=1, idle_share=0, ops=900_000, pre=16, flow=2,
           churn=.08, bad=.05, qualify=.35, cancel=.25, fixed_fit=12_000_000),
    Market("favorable", vacancy=4, idle_share=1, ops=400_000, pre=32, flow=6,
           qualify=.55, cancel=.10, reuse=True),
    Market("shock", shock=True),
    Market("calls70", call_share=.70),
    Market("new_fit", fixed_fit=12_000_000),
    Market("reuse", reuse=True),
)


@dataclass
class Paths:
    occupied: np.ndarray
    new: np.ndarray
    applications: np.ndarray
    unpaid: np.ndarray
    pre: np.ndarray
    active: np.ndarray
    start: np.ndarray
    cap: int
    seed: int


def simulate(cap, m, runs, seed, threshold=None, window=WINDOW):
    if threshold is None:
        threshold = math.ceil(cap*.8)
    if (not 1 <= threshold <= cap or not 2 <= cap <= 100 or
            not 1 <= window < HORIZON or not 1 <= runs <= 100_000):
        raise ValueError("bad cohort size, launch rule or horizon")
    # A separate generator for each mechanism keeps the two tariffs on identical paths.
    rng = [np.random.default_rng(s) for s in np.random.SeedSequence(seed).spawn(5)]
    limits = np.array([cap//2, cap-cap//2])
    share = np.array([m.call_share, 1-m.call_share])
    occupied, joins, applications, unpaid = np.zeros((4, HORIZON, runs), dtype=np.int32)
    pre, active, start = np.zeros((3, HORIZON, runs), dtype=bool)
    qualified = np.zeros((runs, 2), int)
    tenants = np.zeros_like(qualified)
    opening_seats = np.zeros_like(qualified)
    waiting = np.zeros_like(qualified)
    opened = np.zeros(runs, bool)
    age = np.zeros(runs, int)
    for t in range(HORIZON):
        # Commit at month-end. First invoice is in the following month.
        pre[t] = ~opened & (t < window)
        active[t] = opened
        start[t] = opened & (age == 0)
        trading = opened & (age > 0)
        age += opened
        frozen = m.shock & (age >= 7) & (age <= 9)
        rate = np.where(pre[t], m.pre, np.where(trading & ~frozen, m.flow, 0))
        fresh = rng[0].poisson(rate[:, None]*share)
        applications[t] = fresh.sum(axis=1)
        ready = rng[1].binomial(fresh, m.qualify)
        qualified = np.where(pre[t, :, None],
                             rng[2].binomial(qualified, 1-m.cancel) + ready, 0)
        # Prior-month unplaced applicants get one last offer. No cross-zone moves.
        tenants = rng[3].binomial(tenants, 1-m.churn)
        if m.shock:
            lost = np.where(age == 7, np.minimum(5, tenants.sum(axis=1)), 0)
            left = np.minimum(tenants[:, 0], (lost+1)//2)
            right = np.minimum(tenants[:, 1], lost-left)
            tenants[:, 0] -= lost-right
            tenants[:, 1] -= right
        offered = waiting + ready*trading[:, None]
        admitted = np.minimum(limits-tenants, offered)
        tenants += admitted
        waiting = np.maximum(0, ready*trading[:, None]-np.maximum(0, admitted-waiting))
        joins[t] = admitted.sum(axis=1)
        occupied[t] = tenants.sum(axis=1)
        # Pre-accepted contracts enter after the churn step. No churn on the first invoice.
        if start[t].any():
            tenants[start[t]] = opening_seats[start[t]]
            waiting[start[t]] = 0
            occupied[t, start[t]] = tenants[start[t]].sum(axis=1)
            joins[t, start[t]] = occupied[t, start[t]]
        unpaid[t] = rng[4].binomial(occupied[t], np.where(frozen, .05, m.bad))
        opening_seats = np.minimum(qualified, limits)
        opened |= pre[t] & (opening_seats.sum(axis=1) >= threshold)
    if not (np.all(occupied <= cap) and np.all(occupied >= 0) and np.all(unpaid <= occupied)
            and np.all(start.sum(axis=0) <= 1) and np.all(occupied[~active] == 0)
            and np.all(occupied[start] >= threshold) and np.all(joins <= occupied)
            and np.all(joins.sum(axis=0) <= applications.sum(axis=0))):
        raise ArithmeticError("seat/contract balance")
    return Paths(occupied, joins, applications, unpaid, pre, active, start, cap, seed)


def tariff(n, cap, discount):
    if not discount:
        return np.full_like(n, PRICE)
    full = n == cap
    low = full.copy()
    low[1:] |= full[:-1]
    low[2:] |= full[:-2]
    return PRICE-CUT*low


def evaluate(paths, site, market, discount=False, fee=FEE, support=SUPPORT,
             join=JOIN, onboard=ONBOARD, upfront=0):
    p = paths
    active = p.active.sum(axis=0)
    began = active > 0
    n = p.occupied
    months = p.active.shape[0]
    price = tariff(n, p.cap, discount)
    billed = n*price
    paid = (n-p.unpaid)*price
    gross = paid*(1-PROCESSING)-billed*(VAT/(1+VAT))
    baseline = alternative(site, market)
    # Reversion to ordinary lease after failed pre-sales, without transition penalty.
    recurring = (site.management+market.ops+fee)*p.active + n*PER_FIRM
    owner = (gross-recurring-setup(site, market, p.cap)*p.start
             - p.pre*(site.management*market.idle_share) - p.applications*PER_REQUEST)
    owner[0] -= upfront
    incremental = owner - baseline*(p.pre | p.active)
    delta = incremental.sum(axis=0)/months
    platform = ((fee-support)*active - onboard*began - join*p.new.sum(axis=0))
    cm = platform/np.maximum(active, 1)
    tenant_ok = (began & (n.sum(axis=0) > 0) & ((price <= PRICE) | (n == 0)).all(axis=0)
                 & (np.diff(price, axis=0).max(axis=0) <= 10_000))
    owner_ok = began & (delta >= PREMIUM)
    platform_ok = began & (cm >= PLATFORM_MIN)
    joint = owner_ok & tenant_ok & platform_ok
    low, high = wilson(joint.mean(), len(began))
    def cond(v):
        return float(v[began].mean()) if began.any() else None
    def pct(v):
        return 100*float(v.mean())
    return dict(site=site.key, case=market.name, cap=p.cap, plan="discount" if discount else "fixed",
                pre=market.pre, flow=market.flow, fee=fee, support=support, join=join, onboard=onboard, upfront=upfront,
                seed=p.seed, paths=len(began), launches=int(began.sum()),
                joint=int(joint.sum()), launch_pct=pct(began), joint_pct=pct(joint),
                lo95=max(0., low), hi95=min(100., high),
                tenant_pct=pct(tenant_ok), owner_pct=pct(owner_ok), platform_pct=pct(platform_ok),
                pre_months_open=cond(p.pre.sum(axis=0)), requests_pre=(p.pre*p.applications).sum(axis=0).mean(),
                occupancy_open_pct=cond(100*n.sum(axis=0)/(p.cap*np.maximum(active, 1))),
                delta_all=delta.mean(), delta_p05=np.percentile(delta, 5),
                delta_open=cond(delta), cm_open=cond(cm),
                joint_open_pct=cond(joint*100), failed_campaign_cost=(
                    -delta[~began].mean()*months if (~began).any() else None),
                peak_funds_p95=np.percentile(np.maximum(0, -np.cumsum(owner, axis=0).min(axis=0)), 95))


def launch_probability(cap, threshold, rate, market, window=WINDOW):
    """Lower bound on launch by window end via the final retained Poisson pools."""
    if not 1 <= threshold <= cap or rate < 0 or not 1 <= window <= 12:
        raise ValueError("invalid threshold, inflow or window")
    if rate == 0 or market.qualify == 0:
        return 0.
    # For a fixed one-month batch, there is no attrition. For multiple months the
    # endpoint-only bound below ignores any earlier launch, so cannot overstate it.
    mu = rate*market.qualify*sum((1-market.cancel)**i for i in range(window))
    def seats(k, x):
        probs = [math.exp(-x)]
        for i in range(1, k):
            probs.append(probs[-1]*x/i)
        return np.array([*probs, max(0., 1-sum(probs))])
    a, b = cap//2, cap-cap//2
    joint = np.outer(seats(a, mu*market.call_share), seats(b, mu*(1-market.call_share)))
    return min(1., float(joint[np.add.outer(np.arange(a+1), np.arange(b+1)) >= threshold].sum()))


def min_rate(cap, threshold, market, target=.8, window=WINDOW):
    if threshold is None:
        return None
    for rate in range(1, 201):
        if launch_probability(cap, threshold, rate, market, window) >= target:
            return rate
    return None
