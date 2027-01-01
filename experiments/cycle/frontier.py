"""Additional break-even and risk screens. No new prices fitted to the original selection."""
from math import comb, ceil, floor

from .core import (FEE, HORIZON, PER_FIRM, PRICE, PREMIUM, Market, boundary, desk_comparison,
                   evidence, save, sites, unit_rate)
from .business import Report, GROSS_PRICES, COMMON


def benchmark(code, interest=.03):
    ad, = [r for r in evidence()[0] if r["id"] == code]
    rate, = [r for r in desk_comparison() if r["id"] == code]
    if not rate["vat_known"] or ad["term"] != "month" or ad["deposit_krw"] == "":
        raise ValueError("no comparable monthly cost")
    return rate["headline_after_known_vat"]+int(ad["deposit_krw"])*interest/12


def competition():
    """Counterfactual parity with another neighborhood, rent and deposit only."""
    m = Market()
    low = benchmark("GP1", m.interest)
    for site in sites().values():
        upper = floor(.4*site.py/1.2)
        for cap in (20, 28, 32, upper):
            edge = boundary(site, m, cap)
            for model, fee in (("C", FEE), ("C_light", 100_000), ("self", 0)):
                for gross in (PRICE, low):
                    full = cap*(gross*unit_rate(m.bad)-PER_FIRM)
                    fixed = edge["monthly_fixed"]-FEE+fee
                    income = full-fixed
                    headroom = income-edge["alternative"]-PREMIUM
                    rate = site.rent+site.deposit*m.interest/12
                    # Extra month affects both rent received and vacant management charges.
                    per_month = (rate+site.management*m.idle_share)/12
                    need = max(0, m.vacancy-headroom/per_month)
                    min_gross = ceil((edge["alternative"]+PREMIUM+fixed+cap*PER_FIRM)
                                     /(cap*unit_rate(m.bad)))
                    yield dict(site=site.key, cap=cap, model=model, gross=gross, GP1=low,
                               premium_vs_GP1=gross-low, owner_net=income,
                               owner_margin=headroom, vacancy_needed=need,
                               possible_by_vacancy=int(need <= 12), gross_floor=min_gross,
                               floor_minus_GP1=min_gross-low,
                               extra_setup_limit=headroom*HORIZON)


def probability(n, k, p):
    return comb(n, k)*p**k*(1-p)**(n-k)


def exact_month(report, inquiries, conversion, eligible=None):
    """Finite binomial sum, bounded orders. Refunds are conditional on fulfilled orders."""
    t = report.threshold(inquiries)
    eligible = inquiries if eligible is None else eligible
    if type(inquiries) is not int or type(eligible) is not int or not 0 <= eligible <= inquiries:
        raise ValueError("invalid eligible pool")
    cap = min(eligible, t["capacity"])
    if not 0 <= conversion <= 1:
        raise ValueError("conversion")
    mass = [0.]*(cap+1)
    for k in range(eligible+1):
        mass[min(k, cap)] += probability(eligible, k, conversion)
    profit = loss = total = 0.
    for orders, p in enumerate(mass):
        for refunds in range(orders+1):
            weight = p*probability(orders, refunds, report.refund)
            value = report.month(inquiries, orders, refunds)["economic_profit"]
            loss += weight*(value < -.01)
            profit += weight*value
            total += weight
    if abs(total-1) > 1e-9:
        raise ArithmeticError("probability mass")
    return dict(expected=profit, loss_pct=100*loss)


def risk():
    for gross in GROSS_PRICES:
        for r in (Report(gross=gross), Report(gross=gross, traffic=15_000),
                  Report(gross=gross, traffic=0), Report(gross=gross, hours=6),
                  Report(gross=gross, refund=.10)):
            for conversion in (.15, .175, .2, .25):
                yield dict(gross=gross, traffic=r.traffic, hours=r.hours, refund=r.refund,
                           inquiries=80, conversion_pct=100*conversion, needed=r.threshold(80)["paid_needed"],
                           **exact_month(r, 80, conversion))


def saas():
    """Independent steady portfolios, charging software collection fees on gross subscription.
    No occupancy uplift credited to the operator. Churn rates are site churn, not tenant churn.
    """
    for name, price, support, setup, joining in (
            ("C", FEE, 200_000, 60_000, 5_000),
            ("C_light", 100_000, 35_000, 30_000, 1_000),
            ("F", 360_000, 285_000, 60_000, 5_000)):
        for n in (4, 20, 32):
            for churn in (.02, .05, .10):
                for cac in (150_000, 450_000):
                    direct = price - support - price*1.1*.03
                    onboarding = setup+joining*n
                    # New sites incur setup, remaining sites pay replacement costs.
                    recurring = direct-joining*n*.05*(1-churn)
                    steady = recurring-churn*(cac+onboarding)
                    yield dict(model=name, desks=n, site_churn=churn, acquisition=cac,
                               recurring=recurring, steady_cm=steady,
                               sites_required=ceil(COMMON/steady) if steady > 0 else None,
                               acquisition_limit=recurring/churn-onboarding,
                               hours_saved_min=price/20_000)


def run(out):
    save(out/"competition.csv", list(competition()))
    save(out/"sales_exact.csv", list(risk()))
    save(out/"saas.csv", list(saas()))
