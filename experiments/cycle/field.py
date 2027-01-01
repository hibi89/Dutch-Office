"""Aggregate-only research check. P7/P8 remain unobserved. No network, identity fields or writes."""
import argparse
import csv
from pathlib import Path

from experiments.balance.search import wilson
from .business import Report
from .core import save

COLUMNS = ("gross", "inquiries", "free_stop", "blocked", "eligible",
           "conditional", "paid", "delivered", "refunded", "changed", "hours_tenths",
           "traffic_total", "other_total", "fees_total", "fixed_cash", "cash_received",
           "cash_returned")


def score(r):
    if (set(r) != set(COLUMNS) or
            any(type(x) is not int or not 0 <= x <= 10**10 for x in r.values())):
        raise ValueError("only non-negative aggregate integers, exact schema required")
    g, n, free, blocked, q, yes, paid, done, back, changed, hours, ads, work, fees, common, got, returned = (
        r[k] for k in COLUMNS)
    if (not 1 <= n <= 1_000_000 or not 0 < g <= 10_000_000 or free+blocked+q != n or
            not n >= q >= yes >= paid >= done >= changed or not paid >= back or
            got != g*paid or returned != g*back or done+back < paid):
        raise ValueError("reconcile mature full-payment and full-refund cohorts only")
    report = Report(gross=g)
    target = report.threshold(n)
    lo, hi = wilson(paid/n, n)
    hours /= 10
    cash = (got-returned)/1.1-ads-work-fees-common
    economic = cash-report.wage*hours
    retained = paid-back
    need = target["paid_needed"]
    # Conditional threshold under reference costs only. A diagnostic trigger, never permission to sell.
    status = ("review_loss" if economic < 0 or hours > report.limit else
              "no_demonstrated_change" if not changed or not retained else
              "below_reference" if not target["attainable"] or q < need else
              "uncertain" if lo < target["conversion_floor_pct"] else "check_independent_repeat")
    return dict(gross=g, inquiries=n, eligible=q, conditional=yes, paid=paid, retained=retained,
                changed=changed, paid_all_pct=100*paid/n, paid_eligible_pct=100*paid/q if q else None,
                paid_lo95=max(0., lo), paid_hi95=min(100., hi), reference_needed=need,
                hours=hours, cash_before_owner_pay=cash, economic_profit=economic, status=status)


def read_cohort(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != list(COLUMNS):
            raise ValueError("do not include identifying information")
        for row in reader:
            if None in row or any(not v or not v.isascii() or not v.isdigit() or len(v) > 11
                                  for v in row.values()):
                raise ValueError("invalid value, do not include identifying information")
            yield score({k: int(v) for k, v in row.items()})


def example(price, eligible, orders, refunded, changed):
    # Construct counterexamples; these are not observations.
    r = Report(gross=price)
    work = r.month(80, orders, refunded)
    return dict(zip(COLUMNS, (price, 80, 80-eligible, 0, eligible, eligible, orders, orders, refunded,
                               changed, round(10*work["hours"]), 80*r.traffic, orders*r.artifact,
                               round(price*orders*r.processing), r.fixed_cash,
                               price*orders, price*refunded)))


def run(out):
    rows = [example(*args) for args in ((330000, 20, 14, 1, 4), (330000, 20, 16, 1, 4),
            (330000, 20, 16, 2, 4), (330000, 40, 21, 1, 0), (330000, 40, 21, 1, 6),
            (440000, 40, 15, 1, 6), (315000, 40, 16, 1, 4))]
    save(out/"synthetic_cohorts.csv", rows)
    save(out/"synthetic_assessment.csv", [score(r) for r in rows])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cohorts", type=Path)
    args = parser.parse_args()
    assessed = list(read_cohort(args.cohorts))
    if not assessed:
        print("NO_OBSERVATIONS")
    for item in assessed:
        print(item)
