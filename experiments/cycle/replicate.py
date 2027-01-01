"""Secondary property validation on previously unseen asking conditions, not a field trial."""
from dataclasses import replace
from datetime import date
from math import floor, isfinite

from .core import (INPUT, CAPACITIES, FEE, PER_FIRM, PRICE, Site, Market, boundary, check_sources,
                   evidence, rows, save, unit_rate)
from .frontier import benchmark
from .paths import CASES, LIGHT, evaluate, min_rate, simulate

SEED = 100270101


def normalize(records):
    check_sources(records)
    seen = {}
    for r in records:
        if r["confirmed"] and date.fromisoformat(r["confirmed"]) > date.fromisoformat(r["as_of"]):
            raise ValueError("advertisement dated after audit")
        area = float(r["exclusive_m2"])
        if not isfinite(area) or not 0 < area < 100_000:
            raise ValueError("unusable area")
        if r["supply_m2"] and not area <= float(r["supply_m2"]) < 100_000:
            raise ValueError("wrong area basis")
        rent, deposit = int(r["rent_krw"]), int(r["deposit_krw"])
        mg = int(r["management_krw"]) if r["management_krw"] else None
        if rent <= 0 or deposit < 0 or mg is not None and mg <= 0 or not r["group"]:
            raise ValueError("incomplete costs")
        signature = (r["region"], round(area, 1), rent, deposit)
        group = r["group"]
        if signature in seen and (seen[signature] != group or r["scope"] != "review"):
            raise ValueError("unresolved similar unit")
        seen[signature] = group
        py = area*.3025
        if r["scope"] != "review":
            if not r["confirmed"] or r["use"] != "업무시설" or mg is None:
                raise ValueError("not comparable")
            if r["scope"] != ("trial" if 90 <= py <= 110 else "small" if py < 90 else "review"):
                raise ValueError("unexpected size")
        yield dict(site=r["id"], group=group, region=r["region"], scope=r["scope"],
                   exclusive_py=py, rent_per_py=rent/py, deposit=deposit,
                   rent=rent, management=mg, listed_sum=rent+mg if mg else None)


def run(out):
    records = list(normalize(rows(INPUT/"replication.csv")))
    save(out/"new_asks.csv", records)
    _, costs = evidence()
    sites = {x["site"]: Site(x["site"], x["exclusive_py"], x["deposit"], x["rent"],
                             x["management"], costs["desk"]+costs["chair"])
             for x in records if x["scope"] in {"trial", "small"}}
    if set(sites) != {"Y1", "Y2"}:
        raise ValueError("new site selection requires a separate protocol")
    edges, outcomes = [], []
    parity = benchmark("GP1")
    for key, site in sites.items():
        m = Market()
        limit = floor(.4*site.py/1.2)
        caps = CAPACITIES if key == "Y1" else (limit,)
        for cap in caps:
            for model, terms in (("C", {}), ("C_light", LIGHT)):
                edge = boundary(site, m, cap)
                saving = FEE-terms.get("fee", FEE)
                per_seat = PRICE*unit_rate(m.bad)-PER_FIRM
                full = edge["owner_full_margin"]+saving
                need = next((i for i in range(1, cap+1) if full >= (cap-i)*per_seat), None)
                edges.append(dict(site=key, cap=cap, modeled_area_limit=limit, model=model,
                                  full_margin=full, occupied_min=need, pre_rate_80_bound=min_rate(cap, need, m),
                                  margin_at_parity=full-(PRICE-parity)*unit_rate(m.bad)*cap))
    for cap in CAPACITIES:
        for case in (*CASES, replace(Market(), name="high_inflow", pre=40, flow=8)):
            p = simulate(cap, case, 10_000, SEED)
            for name, terms in (("C", {}), ("C_light", LIGHT)):
                for d in (False, True):
                    outcomes.append(dict(model=name, **evaluate(p, sites["Y1"], case, d, **terms)))
    save(out/"replication_edges.csv", edges)
    save(out/"replication.csv", outcomes)
