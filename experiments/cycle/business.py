"""Founder P&L: unit economics, paid funnel and explicit alternatives; no inferred sales."""
from dataclasses import dataclass, replace
import math

import numpy as np

from .core import (FEE, SUPPORT, ONBOARD, JOIN, PER_REQUEST, PER_FIRM, VAT, PROCESSING,
                   PRICE, PREMIUM, SALES, HORIZON, Market, alternative, setup, unit_rate)

GROSS_PRICES = (220_000, 330_000, 440_000)
COMMON = 600_000  # 15 h x 30k plus 150k general expenses


@dataclass(frozen=True)
class Report:
    gross: int = 330_000
    hours: float = 4.5
    wage: int = 30_000
    review_hours: float = .25
    traffic: int = 7_500
    artifact: int = 10_000
    refund: float = .05
    processing: float = PROCESSING
    fixed_hours: int = 15
    fixed_cash: int = 150_000
    limit: int = 160

    def __post_init__(self):
        if any(not math.isfinite(v) or v < 0 for v in vars(self).values()):
            raise ValueError("negative or missing cost")
        if self.hours <= 0 or not 0 <= self.refund <= 1 or self.processing >= 1:
            raise ValueError("invalid fulfillment assumption")

    @property
    def net(self):
        return self.gross/(1+VAT)

    @property
    def lead(self):
        return self.traffic + self.review_hours*self.wage

    @property
    def unit(self):
        # Refund reverses output VAT, effort and processing fees stay spent.
        return self.net*(1-self.refund) - self.gross*self.processing-self.artifact-self.hours*self.wage

    @property
    def fixed(self):
        return self.fixed_hours*self.wage+self.fixed_cash

    def capacity(self, inquiries):
        return max(0, math.floor((self.limit-self.fixed_hours-inquiries*self.review_hours)/self.hours))

    def threshold(self, inquiries):
        if not isinstance(inquiries, int) or inquiries < 0:
            raise ValueError("inquiries must be a non-negative integer")
        needed = math.ceil((self.fixed+inquiries*self.lead)/self.unit) if self.unit > 0 else None
        capacity = self.capacity(inquiries)
        feasible = (needed is not None and self.fixed_hours+inquiries*self.review_hours <= self.limit
                    and needed <= min(capacity, inquiries))
        return dict(gross=self.gross, production_hours=self.hours, inquiries=inquiries,
                    pre_acquisition_cm=self.unit, lead_cost=self.lead, fixed=self.fixed,
                    capacity=capacity, paid_needed=needed, attainable=int(feasible),
                    conversion_floor_pct=100*needed/inquiries if inquiries and needed is not None else None,
                    max_result=min(capacity, inquiries)*self.unit-inquiries*self.lead-self.fixed)

    def month(self, inquiries, paid, refunded):
        if (min(inquiries, paid, refunded) < 0 or not refunded <= paid <= inquiries
                or paid > self.capacity(inquiries) or self.fixed_hours+inquiries*self.review_hours > self.limit):
            raise ValueError("invalid paid funnel or capacity exceeded")
        hours = self.fixed_hours + inquiries*self.review_hours + self.hours*paid
        net = (paid-refunded)*self.net
        cost = self.fixed_cash + inquiries*self.traffic + paid*(self.artifact + self.gross*self.processing)
        return dict(net_sales=net, cash_before_owner_pay=net-cost, hours=hours,
                    economic_profit=net-cost-self.wage*hours)


def sales_case(report, inquiries, conversion, seed=SALES, runs=10_000):
    if not 0 <= conversion <= 1 or not 1 <= runs <= 100_000:
        raise ValueError("bad probability or sample size")
    result = report.threshold(inquiries)
    if report.fixed_hours+report.review_hours*inquiries > report.limit:
        raise ValueError("lead handling alone exceeds capacity")
    rng = np.random.default_rng(seed)
    # One independent month per path. Same price arms at equal conversion share the same draws.
    potential = rng.binomial(inquiries, conversion, runs)
    paid = np.minimum(potential, result["capacity"])
    lost = rng.binomial(paid, report.refund)
    costs = report.fixed + inquiries*report.lead + paid*(report.hours*report.wage+report.artifact
                                                        +report.gross*report.processing)
    profit = (paid-lost)*report.net - costs
    return dict(**result, seed=seed, paths=runs, conversion_pct=100*conversion,
                paid_avg=paid.mean(), refunds_avg=lost.mean(), rejected_avg=(potential-paid).mean(),
                labor_hours_avg=report.fixed_hours+report.review_hours*inquiries+paid.mean()*report.hours,
                profit_mean=profit.mean(), profit_p05=np.percentile(profit, 5),
                profit_p95=np.percentile(profit, 95), loss_pct=100*np.mean(profit < -.01))


def sales_grid():
    return [sales_case(Report(gross=g, hours=h), n, c)
            for g in GROSS_PRICES for h in (3, 4.5, 6) for n in (40, 80, 120)
            for c in (0, .1, .15, .2, .25, .3)]


def models(site, cap, n, market=Market()):
    """Stationary screen. Monthly KRW for one site except E, which sells one decision.
    No booking, software or advertising benefits credited without evidence.
    """
    if not 1 <= n <= cap or not 2 <= cap <= 100:
        raise ValueError("invalid occupancy")
    traditional = alternative(site, market)
    collected = n*(PRICE*unit_rate(market.bad) - PER_FIRM)
    fit_month = setup(site, market, cap)/HORIZON
    pool = collected - site.management - market.ops - market.flow*PER_REQUEST - fit_month
    lease = site.rent + site.deposit*market.interest/12
    report = Report()
    # Baseline self-management includes 20 hours of local work. B takes 15 of them over,
    # at 30k per hour plus 150k site expense. No other unmeasured time savings credited.
    results = []

    def add(name, payer, net, variable, owner, period="month", provider_outlay=0):
        profit = net-variable
        required = math.ceil(COMMON/profit) if profit > 0 else None
        results.append(dict(site=site.key, cap=cap, n=n, model=name, payer=payer, unit=period,
                            provider_inflow=net, direct_cost=variable, provider_cm=profit,
                            common_cost_volume=required, owner_vs_lease=owner-traditional,
                            owner_vs_target=owner-traditional-PREMIUM,
                            provider_upfront_exposure=provider_outlay))

    add("A", "firms", collected+n*PER_FIRM,
        lease+site.management+market.ops+market.flow*PER_REQUEST+fit_month+n*PER_FIRM,
        lease, provider_outlay=site.deposit+setup(site, market, cap))
    add("B", "owner", 800_000, 600_000, pool+300_000-800_000)
    add("C", "owner", FEE, SUPPORT+JOIN*(n*market.churn+n/HORIZON)+ONBOARD/HORIZON, pool-FEE)
    add("C_light", "owner", 100_000, 35_000+1_000*(n*market.churn+n/HORIZON)
        +30_000/HORIZON, pool-100_000)
    # D's one campaign replaces existing acquisition expense for that month.
    add("D", "owner", 100_000, 80_000, pool+market.flow*PER_REQUEST-100_000, "campaign")
    # Illustration only: 20% lead-to-sale, one paid report, no subscription.
    add("E", "owner", report.net*(1-report.refund),
        report.net*(1-report.refund)-report.unit+report.lead/.2,
        pool-report.net/HORIZON, "report")
    add("F", "owner", 360_000, 285_000+JOIN*(n*market.churn+n/HORIZON)+ONBOARD/HORIZON,
        pool-360_000)
    return results
