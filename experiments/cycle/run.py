"""python -m experiments.cycle.run --out /tmp/cycle"""
import argparse
from dataclasses import replace
from pathlib import Path

from .business import models, sales_grid
from .core import (CAPACITIES, TRAIN, VERIFY, Market, boundary, sites, save, desk_comparison)
from .paths import CASES, evaluate, min_rate, simulate, LIGHT
from . import challenge, extension, frontier, replicate, diagnostic, market_fit, field, precision, transfer


def run(out):
    buildings = sites()
    if set(buildings) != {"SM", "SS"}:
        raise ValueError("case IDs changed")
    save(out/"comparison.csv", desk_comparison())
    edges, final, options, routes, search = [], [], [], [], []
    for cap in CAPACITIES:
        for site in buildings.values():
            for occupied in sorted({cap, round(.9*cap)}):
                routes.extend(models(site, cap, occupied))
        for m in CASES:
            sample = simulate(cap, m, 10_000, VERIFY)
            for site in buildings.values():
                for discount in (False, True):
                    edge = boundary(site, m, cap, discount)
                    edge["pre_rate_80_bound"] = min_rate(cap, edge["occupied_min"], m)
                    edges.append(edge)
                    final.append(evaluate(sample, site, m, discount))
                # New model comparisons are separate from the pre-specified C decision.
                for model, params in (("C_light", LIGHT), ("self", dict(fee=0, support=0, join=0,
                                                                           onboard=0)),
                                      ("E_only", dict(fee=0, support=0, join=0, onboard=0,
                                                      upfront=300_000))):
                    value = evaluate(sample, site, m, **params)
                    if model != "C_light":
                        for k in ("joint", "joint_pct", "lo95", "hi95", "cm_open", "platform_pct",
                                  "joint_open_pct"):
                            value[k] = None
                    options.append(dict(model=model, **value))
    # Fresh numerical checks of funnel assumptions only. No fitted result is passed to final.
    for cap in (20, 32):
        for pre in (12, 16, 20, 24, 28, 32, 36, 40, 48):
            for flow in (2, 4, 6, 8):
                m = replace(Market(), pre=pre, flow=flow)
                p = simulate(cap, m, 2_000, TRAIN)
                for s in buildings.values():
                    for model, params in (("C", {}), ("C_light", LIGHT)):
                        search.append(dict(model=model, **evaluate(p, s, m, **params)))
    save(out/"boundaries.csv", edges)
    save(out/"validation.csv", final)
    save(out/"options.csv", options)
    save(out/"models.csv", routes)
    save(out/"sensitivity.csv", search)
    save(out/"sales.csv", sales_grid())
    extension.run(out, challenge.run(out))
    frontier.run(out)
    replicate.run(out)
    market_fit.run(out, diagnostic.run(out))
    field.run(out)
    precision.run(out)
    market_fit.costs(out)
    transfer.run(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    run(parser.parse_args().out)
