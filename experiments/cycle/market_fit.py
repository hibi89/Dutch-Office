"""A buyer's value ceiling and a seller's cost floor are independent gates."""
from dataclasses import replace
import math

from .business import Report
from .core import VAT, save
from .extension import signal_value
from .frontier import exact_month


def price_floor(report, inquiries, orders):
    """Gross KRW price that covers direct, owner-time and full inquiry costs in expectation."""
    if type(orders) is not int or type(inquiries) is not int or not 0 <= orders <= inquiries:
        raise ValueError("invalid cohort")
    rate = (1-report.refund)/(1+VAT)-report.processing
    if not orders or orders > report.capacity(inquiries) or rate <= 0:
        return None
    cost = (report.fixed+report.lead*inquiries)/orders+report.hours*report.wage+report.artifact
    return math.ceil(cost/rate)


def maximum_price(a, b, p, free_accuracy, paid_accuracy, extra, deductible=False):
    if not math.isfinite(extra) or extra < 0 or not all(math.isfinite(v) for v in (a, b)):
        raise ValueError("missing value or bad cost")
    improvement = signal_value(a, b, p, paid_accuracy)-signal_value(a, b, p, free_accuracy)
    return max(0, math.floor((improvement-extra)*(1+VAT if deductible else 1)))


def compare(tests):
    base, = [r for r in tests if r["check"] == "fit_28" and not r["overlap_upper"]]
    a, b = base["loss_case"], base["upside_case"]
    rows = []
    for hours in (4.5, 6):
        r = Report(hours=hours)
        for orders in (9, 14, 15, 16, 20, 27):
            low = price_floor(r, 80, orders)
            for acc in (.85, .89, .9, .91, .95):
                for tax in (False, True):
                    high = maximum_price(a, b, .5, .7, acc, 100_000, tax)
                    rows.append(dict(site="Y1", check="fit_28", hours=hours, inquiries=80, orders=orders,
                                     eligible_required_pct=100*orders/80, free_accuracy=.7, accuracy=acc,
                                     vat_recovered=int(tax), floor=low, ceiling=high,
                                     headroom=high-low if low is not None else None,
                                     inside_330=int(low is not None and low <= 330_000 <= high)))
    return rows


def prices():
    for price in (310_000, 315_000, 330_000, 440_000):
        for conversion in (.15, .20, .25, .30):
            for r in (Report(gross=price), replace(Report(gross=price), hours=6)):
                yield dict(gross=price, conversion_pct=100*conversion, hours=r.hours, inquiries=80,
                           **exact_month(r, 80, conversion))


def run(out, diagnostic_tests):
    save(out/"price_window.csv", compare(diagnostic_tests))
    save(out/"price_risk.csv", list(prices()))


def cost_envelope(report, inquiries, orders):
    """Single-variable thresholds at a fixed number of orders with other costs held fixed."""
    if (type(orders) is not int or type(inquiries) is not int
            or not 1 <= orders <= inquiries or orders > report.capacity(inquiries)
            or not report.wage):
        raise ValueError("unsupported operating point")
    spare = orders*report.unit-report.fixed-inquiries*report.lead
    time_limit = (report.limit-report.fixed_hours-inquiries*report.review_hours)/orders
    return dict(max_hours=min(time_limit, report.hours+spare/(orders*report.wage)),
                max_traffic=report.traffic+spare/inquiries, fixed_orders_profit=spare)


def conditioned():
    for gross in (280_000, 330_000):
        for hours in (3, 4.5, 6):
            r = Report(gross=gross, hours=hours)
            for pool in (8, 20, 40):
                for conversion in (.25, .50, .70, .80, 1):
                    yield dict(gross=gross, hours=hours, inquiries=80, eligible=pool,
                               conditional_pct=conversion*100, needed=r.threshold(80)["paid_needed"],
                               **exact_month(r, 80, conversion, pool))


def costs(out):
    save(out/"eligible_risk.csv", list(conditioned()))
    save(out/"labor_limits.csv", [
        dict(gross=gross, hours=h, inquiries=80, orders=16,
             **cost_envelope(Report(gross=gross, hours=h), 80, 16))
        for gross in (280_000, 330_000) for h in (3, 4.5, 6)])
