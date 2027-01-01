"""Whole office, one company per shift every day. No seat sales. KRW, 2027 calendar."""
import argparse
from calendar import monthrange
from dataclasses import dataclass, replace
from itertools import product
from math import ceil, fsum, isclose
from pathlib import Path

from .core import INPUT, check_sources, rows, save

DAYS = tuple(monthrange(2027, m)[1] for m in range(1, 13))
OVERHEAD = 600_000
PAYERS = ("owner", "remaining", "platform")


@dataclass(frozen=True)
class Office:
    rent: int = 1_000_000
    common: int = 80_000
    deposit: int = 10_000_000
    # Assumed per firm. Costs common to operating that firm's own shift cancel.
    extra: int = 50_000
    fee: int = 25_000
    setup: int = 300_000
    minutes: int = 5
    wage: int = 20_000

    def __post_init__(self):
        if any(type(x) is not int or x < 0 for x in vars(self).values()):
            raise ValueError("use integer KRW and nonnegative minutes")
        if not self.rent or any(x % 2 for x in (self.rent, self.common, self.deposit)):
            raise ValueError("need positive rent and amounts divisible by two")
        if self.minutes > 120:
            raise ValueError("handoff exceeds the two-hour gap")

    @property
    def solo(self):
        return self.rent+self.common

    @property
    def paired(self):
        return self.solo//2+self.extra+self.fee

    @property
    def time_day(self):
        return self.wage*self.minutes/60


def sites():
    data = rows(INPUT/"twoshift.csv")
    check_sources(data)
    result = {}
    for r in data:
        if not float(r["exclusive_m2"]) > 0:
            raise ValueError("area")
        result[r["id"]] = Office(*(int(r[k]) for k in
                                    ("rent_krw", "management_krw", "deposit_krw")))
    return result


def clock(shift_hours=10):
    """Two symmetric shifts 12 hours apart. Reserve five minutes at each exchange."""
    if type(shift_hours) is not int or not 1 <= shift_hours <= 12:
        raise ValueError("overlapping or empty shift")
    gap = (12-shift_hours)*60
    return dict(hours=shift_hours, gap_minutes=gap, reserve_after_5_min=gap-5,
                handovers=2*sum(DAYS), hours_per_company=sum(DAYS)*shift_hours,
                simultaneous_minutes=0, has_5_min=int(gap >= 5))


def full(o):
    cash = (o.solo-o.paired)*12-o.setup
    time = sum(DAYS)*o.time_day
    return dict(rent=o.rent, common=o.common, per_deposit=o.deposit//2,
                per_rent=o.rent//2, per_common=o.common//2, extra=o.extra, fee=o.fee,
                setup=o.setup, minutes=o.minutes, recurring=o.paired,
                monthly_yr1=o.paired+o.setup/12, annual_solo=12*o.solo,
                annual_paired=12*o.paired+o.setup, annual_cash_saved=cash,
                time_value=time, annual_economic_saved=cash-time,
                min_solo_equivalent=(12*o.paired+o.setup+time)/12,
                combined_cash_saved=2*cash, landlord_annual_rent=12*o.rent)


def path(o, occupied, payer="owner"):
    """Keep one firm throughout. Another firm or its successor rents the other shift."""
    if (len(occupied) != 12 or any(x not in (0, 1) for x in occupied)
            or payer not in PAYERS or occupied[0] != 1):
        raise ValueError("paired start, 12 monthly flags and an explicit risk bearer required")
    months = sum(occupied)
    days = sum(d*on for d, on in zip(DAYS, occupied))
    replacements = sum(a < b for a, b in zip(occupied, occupied[1:]))
    # Rent and stated common charges both split when occupied. Separate the two shortfalls.
    rent_gap = (12-months)*o.rent//2
    mgmt_gap = (12-months)*o.common//2
    gap = rent_gap+mgmt_gap
    single = 12-months
    cost = o.paired*months+o.setup+single*o.solo//2+gap*(payer == "remaining")
    saved = 12*o.solo-cost
    revenue = 2*o.fee*months
    # Synthetic remote management. Replacement includes time to reset access.
    service_cost = 150_000+months*20_000+single*5_000+replacements*50_000
    contribution = revenue-service_cost-gap*(payer == "platform")
    return dict(payer=payer, paired_months=months, paired_days=days, replacements=replacements,
                gap_rent=rent_gap, gap_common=mgmt_gap, remaining_cash_saved=saved,
                remaining_economic_saved=saved-days*o.time_day,
                owner_shortfall=gap*(payer == "owner"), service_revenue=revenue,
                service_cost=service_cost, contribution=contribution)


def weighted(o, exit_rate, refill, payer):
    """Exact enumeration of the 2**11 paths conditional on starting with a pair."""
    if not 0 <= exit_rate <= 1 or not 0 <= refill <= 1:
        raise ValueError("invalid probability")
    cases = []
    for flags in product((0, 1), repeat=11):
        state = (1,)+flags
        mass = 1.
        for prev, now in zip(state, flags):
            p = 1-exit_rate if prev else refill
            mass *= p if now else 1-p
        if mass:
            cases.append((mass, path(o, state, payer)))
    if not isclose(fsum(p for p, _ in cases), 1, abs_tol=1e-12):
        raise ArithmeticError("lost probability")
    def avg(fn):
        return fsum(p*fn(v) for p, v in cases)
    def quantile(key, q):
        acc = 0.
        for x, p in sorted((v[key], p) for p, v in cases):
            acc += p
            if acc >= q:
                return x
        raise ArithmeticError("quantile outside support")
    mean = avg(lambda r: r["contribution"])
    return dict(exit=exit_rate, refill=refill, payer=payer,
                paired_months=avg(lambda r: r["paired_months"]),
                gap_chance_pct=100*avg(lambda r: r["paired_months"] < 12),
                replacements=avg(lambda r: r["replacements"]),
                remaining_cash=avg(lambda r: r["remaining_cash_saved"]),
                remaining_net=avg(lambda r: r["remaining_economic_saved"]),
                remaining_p05=quantile("remaining_economic_saved", .05),
                owner_missing=avg(lambda r: r["owner_shortfall"]),
                service_cm=mean, service_p05=quantile("contribution", .05),
                service_loss_pct=avg(lambda r: r["contribution"] < 0)*100,
                simultaneous_start_sites=ceil(12*OVERHEAD/mean) if mean > 0 else None)


def run(out):
    observed = sites()
    o = observed["YN30"]
    budget, vacancy, rates, model = [], [], [], []
    for key, office in observed.items():
        for name, option in (
                ("rent_only", replace(office, common=0, extra=0, fee=0, setup=0, minutes=0)),
                ("fixed_only", replace(office, extra=0, fee=0, setup=0, minutes=0)),
                ("direct", replace(office, fee=0)), ("managed", office),
                ("costly", replace(office, extra=150_000, setup=600_000, minutes=15)),
                ("very_costly", replace(office, extra=300_000, setup=900_000, minutes=30))):
            budget.append(dict(ask=key, case=name, **full(option)))
    for rent, night_add, mins in product((500_000, 800_000, 1_000_000, 1_500_000, 2_000_000),
                                         (0, 100_000, 200_000, 300_000, 400_000), (0, 5, 15, 30)):
        day = replace(o, rent=rent, minutes=mins)
        night = replace(day, extra=day.extra+night_add)
        rates.append(dict(rent=rent, night_extra=night_add, minutes=mins,
                          day_net=full(day)["annual_economic_saved"],
                          night_net=full(night)["annual_economic_saved"],
                          night_cash=full(night)["annual_cash_saved"],
                          night_alternative_min=full(night)["min_solo_equivalent"]))
    for payer in PAYERS:
        for missed in range(12):
            state = (1,)+(0,)*missed+(1,)*(11-missed)
            vacancy.append(dict(missing_from_feb=missed, **path(o, state, payer)))
        for leave, fill in ((0, 0), (.02, .75), (.05, .50), (.10, .25), (1, 0)):
            model.append(weighted(o, leave, fill, payer))
    save(out/"budget.csv", budget)
    save(out/"schedule.csv", [clock(x) for x in (8, 10, 11, 12)])
    save(out/"sensitivity.csv", rates)
    save(out/"vacancy.csv", vacancy)
    save(out/"year.csv", model)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    run(parser.parse_args().out)
