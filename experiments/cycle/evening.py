"""Weekday passes in an existing room. Amounts in KRW. No bookings or customer data."""
import argparse
from dataclasses import dataclass, replace
from math import ceil, floor, isclose
from pathlib import Path

from .core import INPUT, PLATFORM_MIN, PREMIUM, VAT, check_sources, rows, save

# A block means four reserved weekday dates, not every occurrence in the calendar.
BLOCKS = 4
MONTHS = 12
FIXED, BUILD = 600_000, 3_000_000


@dataclass(frozen=True)
class Offer:
    net: int = 100_000           # per four dates, before VAT
    credit: int = 35_000         # day rent reduction per block
    day_cost: int = 5_000        # shutdown time, foregone use
    owner_cost: int = 15_000     # utilities, cleaning, security and risk provision
    guest_cost: int = 5_000      # friction vs other space
    fee: int = 80_000            # owner pays per active room, not a deal commission
    idle: int = 5_000            # room on file, even if no evening customers
    active: int = 5_000
    support: int = 5_000         # per paying group
    start_owner: int = 120_000
    start_service: int = 90_000  # sales and initial setup
    onboard: int = 15_000        # each new group

    def __post_init__(self):
        if not self.net or any(type(x) is not int or x < 0 for x in vars(self).values()):
            raise ValueError("need nonnegative KRW costs and a positive price")

    @property
    def gross(self):
        return round(self.net * (1+VAT))


def sources():
    data = rows(INPUT/"evening.csv")
    check_sources(data)
    asks = {}
    for r in data:
        if r["type"] in ("excluded", "notice"):
            continue
        if r["type"] != "ask":
            raise ValueError("unknown evidence type")
        a, b, start, end, low, high = map(int, (r[k] for k in (
            "krw", "extra_krw", "opens", "closes", "min_paid", "capacity")))
        if not (a > 0 and b > 0 and 0 <= start < end <= 24 and 0 < low <= high):
            raise ValueError("bad rate, capacity or hours")
        if r["unit"] not in ("person", "room"):
            raise ValueError("unknown billing basis")
        asks[r["id"]] = a, b, start, end, low, high, r["unit"]
    return asks


def compare(asks, people, hours, stress="list", start=19):
    """Only stated weekday hours, at least two hours. No availability inference."""
    if (stress not in ("list", "hs_coupon", "hs_old", "regular", "discount", "free") or
            hours not in (2, 3, 4) or not 1 <= people <= 10 or not 19 <= start <= 23-hours):
        raise ValueError("invalid user or schedule")
    options = []
    if stress == "free":
        return 0, "free_if_eligible"
    if stress == "regular":
        options.append((10_000*hours, "hypothetical_local_regular"))
    for key, (basic, extra, opening, closing, low, high, unit) in asks.items():
        if people > high or opening > start or closing < start+hours:
            continue
        if key == "HS" and stress == "hs_old":
            basic = 3_000
        rate = (basic+(hours-2)*extra)*(max(low, people) if unit == 'person' else 1)
        if stress == "discount" or (key == "HS" and stress == "hs_coupon"):
            rate = round(rate*.90)
        options.append((rate, key))
    return min(options, default=(None, None))


def split(total, filled):
    if type(total) is not int or total not in (1, 2, 4) or not 0 <= filled <= total or type(filled) is not int:
        raise ValueError("invalid number of buyers")
    return BLOCKS//total*filled


def month(o, total, filled):
    blocks = split(total, filled)
    fee = o.fee if filled else 0
    service_cost = o.idle + (o.active if filled else 0) + o.support*filled
    return dict(buyers=total, paying=filled, nights=4*blocks, gross=blocks*o.gross,
                rebate=blocks*o.credit, day=blocks*(o.credit-o.day_cost),
                owner=blocks*(o.net-o.credit-o.owner_cost)-fee,
                fee=fee, service=fee-service_cost)


def cohort(o, total, churn, refill):
    """Exact monthly expectations. First month pre-sold. Each exit leaves >=1 empty month."""
    split(total, total)
    if not (0 <= churn <= 1 and 0 <= refill <= 1):
        raise ValueError("invalid transition")
    p, joins = 1., float(total)
    for t in range(MONTHS):
        live = 1-(1-p)**total
        fee = o.fee*live
        support = o.idle+o.active*live+o.support*total*p
        yield dict(p=p, live=live, joins=joins, units=total*p,
                   day=BLOCKS*p*(o.credit-o.day_cost),
                   owner=BLOCKS*p*(o.net-o.credit-o.owner_cost)-fee-o.start_owner*(t == 0),
                   service=fee-support-o.start_service*(t == 0)-joins*o.onboard,
                   hours=(o.active*live+o.support*total*p+o.start_service*(t == 0)
                          +joins*o.onboard)/30_000)
        joins = total*(1-p)*refill
        p = p*(1-churn)+(1-p)*refill


def year(o, total, churn, refill):
    values = list(cohort(o, total, churn, refill))
    def annual(key):
        return sum(r[key] for r in values)
    owner, cm = annual("owner"), annual("service")
    live = annual("live")
    # Freeze behavior. Ask whether a different service price could fund both hurdles.
    low = ceil(o.fee+(MONTHS*PLATFORM_MIN-cm)/live-1e-7)
    high = floor(o.fee+(owner-MONTHS*PREMIUM)/live+1e-7)
    return dict(buyers=total, churn=churn, refill=refill, sold_pct=annual("p")*100/MONTHS,
                live_months=live, joins=annual("joins"), year_day=annual("day"),
                year_owner=owner, year_service=cm, fee_floor=max(0, low), fee_cap=high,
                overlap=int(high >= max(0, low)),
                at_fee=int(low <= o.fee <= high),
                no_build_rooms=(ceil((MONTHS*FIXED)/cm) if cm > 0 else None),
                with_build_rooms=(ceil((MONTHS*FIXED+BUILD)/cm) if cm > 0 else None))


def rollout(o, total, churn, refill, per_month):
    """Start from zero rooms. Each new room arrives fully booked. No pipeline assumed."""
    path = list(cohort(o, total, churn, refill))
    # At month m the portfolio has one cohort at each age up to m.
    contribution, hours, net, low = 0., 15., -BUILD, -BUILD
    peak = 0.
    for r in path:
        contribution += per_month*r["service"]
        hours += per_month*r["hours"]
        peak = max(peak, hours)
        net += contribution-FIXED
        low = min(low, net)
    assert isclose(contribution, year(o, total, churn, refill)["year_service"]*per_month)
    return dict(buyers=total, churn=churn, refill=refill, new_presold_rooms=per_month,
                rooms_at_end=MONTHS*per_month, profit_before_build=net+BUILD,
                profit=net, low_cumulative=low, month12=contribution-FIXED,
                peak_mean_hours=peak, over_160=int(peak > 160))


ORIGINAL = Offer(net=110_000, fee=90_000)
PILOT = replace(ORIGINAL, net=100_000, credit=25_000)


def funnel(o, per_month, prospects, conversion):
    """Capacity in qualified room reviews. Each success also needs two paying groups."""
    if not 0 <= conversion <= 1 or prospects < 0 or per_month <= 0:
        raise ValueError("invalid funnel")
    # Cap successful sites at service capacity; account for reviews even when none sell.
    from math import comb
    closed = sum(min(k, per_month)*comb(prospects, k)*conversion**k*(1-conversion)**(prospects-k)
                 for k in range(prospects+1))
    # Replace (not add to) the 30k in ordinary sales labor embedded in the 90k setup.
    unit = rollout(replace(o, start_service=o.start_service-30_000), 2, .10, .50, 1)
    net = closed*(unit["profit"]+BUILD+MONTHS*FIXED)-MONTHS*(FIXED+10_000*prospects)
    return dict(reviews_month=prospects, capacity_month=per_month, conversion=conversion,
                presold_month=closed, initial_team_orders_year=2*MONTHS*closed,
                mean_hours_peak=15+prospects/3+(unit["peak_mean_hours"]-15)*closed,
                net_manual=net, net_build=net-BUILD)


def run(out):
    asks, o = sources(), Offer()
    comparisons, flows, annual, ramps = [], [], [], []
    for people in range(2, 11):
        for hours in (2, 3, 4):
            for stress in ("list", "hs_coupon", "hs_old", "regular", "discount", "free"):
                cost, key = compare(asks, people, hours, stress)
                for visits in (2, 3, 4):
                    comparisons.append(dict(people=people, hours=hours, stress=stress,
                        visits=visits, benchmark=key, other=cost*visits if key else None,
                        gross=o.gross, net_saving=cost*visits-o.gross-o.guest_cost if key else None,
                        original_saving=cost*visits-ORIGINAL.gross-ORIGINAL.guest_cost if key else None,
                        pilot_gross=PILOT.gross,
                        pilot_saving=cost*visits-PILOT.gross-PILOT.guest_cost if key else None))
    for total in (1, 2, 4):
        for filled in range(total+1):
            for offer in (replace(o, net=90_000), o, replace(o, net=110_000), ORIGINAL, PILOT):
                flows.append(dict(net_per_block=offer.net, fee_active=offer.fee, credit=offer.credit,
                                  **month(offer, total, filled)))
        for churn, refill in ((0, 0), (.05, .75), (.10, .50), (.20, .25), (1, 0)):
            for name, offer in (("base", o), ("costly", replace(o, owner_cost=25_000)),
                                ("extra_support", replace(o, active=o.active+30_000)),
                                ("cheap", replace(o, net=90_000)), ("higher", replace(o, net=110_000)),
                                ("original", ORIGINAL), ("pilot", PILOT), ("power", replace(PILOT, owner_cost=25_000)),
                                ("support", replace(PILOT, active=PILOT.active+30_000)),
                                ("high_sales", replace(PILOT, start_service=300_000))):
                annual.append(dict(case=name, **year(offer, total, churn, refill)))
                if name in ("pilot", "base", "support", "high_sales"):
                    for n in range(1, 9):
                        ramps.append(dict(case=name, **rollout(offer, total, churn, refill, n)))
    sales = [funnel(PILOT, 4, k, c) for k in (0, 10, 20, 40) for c in (.05, .10, .20, .40)]
    for name, data in (("alternatives", comparisons), ("rooms", flows),
                       ("annual", annual), ("rollout", ramps), ("presales", sales)):
        save(out/(name+".csv"), data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    run(parser.parse_args().out)
