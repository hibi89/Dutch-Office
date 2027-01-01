"""What would need to be learned before a building diagnostic was worth buying?"""
from dataclasses import replace

import numpy as np

from .challenge import room_test, information_value
from .core import (HORIZON, INPUT, PER_FIRM, PER_REQUEST, PREMIUM, PRICE, VAT, PROCESSING,
                   Market, Site, rows, evidence, alternative, setup, save)
from .extension import CHECK, signal_value
from .paths import simulate
from .replicate import normalize

SEED, DAYS = 110270101, 120270101


def self_managed(p, site, m, overlap):
    """A monthly difference in KRW. Overlap is only a zero-disruption bound."""
    alt = alternative(site, m)
    desks, unpaid = p.occupied.sum(axis=0), p.unpaid.sum(axis=0)
    sales = PRICE*((desks-unpaid)*(1-PROCESSING)-desks*VAT/(1+VAT))
    fees = PER_REQUEST*p.applications.sum(axis=0)+desks*PER_FIRM
    expenses = ((site.management+m.ops+alt)*p.active.sum(axis=0)
                + setup(site, m, p.cap)*p.start.sum(axis=0))
    pre_loss = 0 if overlap else (alt+site.management*m.idle_share)*p.pre.sum(axis=0)
    return (sales-fees-expenses-pre_loss)/HORIZON


def diagnose():
    src, = [x for x in normalize(rows(INPUT/"replication.csv")) if x["site"] == "Y1"]
    _, price = evidence()
    site = Site("Y1", src["exclusive_py"], src["deposit"], src["rent"],
                src["management"], price["desk"]+price["chair"])
    record, tests = [], []
    for overlap in (False, True):
        states = {}
        for cap in (24, 28, 32):
            sample = simulate(cap, Market(), 10_000, SEED)
            for cost in (2_400_000, 12_000_000):
                m = replace(Market(), fixed_fit=cost)
                delta = self_managed(sample, site, m, overlap)
                record.append(dict(site="Y1", overlap_upper=int(overlap), cap=cap, base_fit=cost,
                                   seed=SEED, paths=len(delta), delta=delta.mean(),
                                   p05=np.percentile(delta, 5),
                                   beats_target_pct=100*np.mean(delta >= PREMIUM)))
                states[cap, cost] = (delta.mean()-PREMIUM)*HORIZON
        for name, a, b in (
                ("fit_28", states[28, 12_000_000], states[28, 2_400_000]),
                ("fit_32", states[32, 12_000_000], states[32, 2_400_000]),
                ("cap_24_28", states[24, 2_400_000], states[28, 2_400_000]),
                ("cap_28_32", states[28, 2_400_000], states[32, 2_400_000])):
            perfect = information_value(a, b, .5)
            free, paid = (signal_value(a, b, .5, v) for v in (.7, .9))
            tests.append(dict(site="Y1", overlap_upper=int(overlap), check=name, loss_case=a,
                              upside_case=b, evpi=perfect, free_value=free, paid_value=paid,
                              extra_before_price=paid-free-CHECK, net_330=paid-free-CHECK-330_000,
                              net_440=paid-free-CHECK-440_000))
    return record, tests


def quota():
    for cap in (24, 28, 32):
        for i, (resource, duration, units, base, limited) in enumerate(
                (("booth", 25, 4, 32, 8), ("meeting", 50, 2, 12, 2*60/50))):
            for name, n in (("baseline", base), ("limited", limited)):
                for peak in (False, True):
                    for r in room_test(resource, cap, duration, n, units, peak, 10_000, DAYS+i):
                        yield dict(offer=name, **r)


def run(out):
    records, tests = diagnose()
    save(out/"timing.csv", records)
    save(out/"decision_value.csv", tests)
    save(out/"quota.csv", list(quota()))
    return tests
