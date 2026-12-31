"""Run synthetic 24-month scenarios with two independent seed blocks."""
import argparse
import csv
import subprocess
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
SEEDS = (1201000, 2701000)
BASE = dict(cap=20, start=16, grace=1, shock=0, wait=1, strict=0,
            budgetShift=0, screen=0, rent=400, inflow=2, churn=.05, discount=.2, reserve=.5,
            defaultRate=0, callShare=.5, callSpace=.5, referrals=0,
            sensitivity=1, ops=0, fee=0, fixedFee=0, setup=0, support=0,
            policy='tier')


def scenarios():
    yield 'E01_control', {}
    for start in [0, 14, 16, 20]:
        for rate in [0, 1, 2, 4, 8]:
            yield f'E02_start{start}_in{rate}', dict(start=start, inflow=rate)
    for policy in ['split', 'fixed', 'tier', 'rebate', 'capped']:
        for s in [0, 1, 2]:
            yield f'E03_{policy}_s{s}', dict(policy=policy, sensitivity=s)
    for policy in ['fixed','tier','capped']:
        for shift in [-.1, 0, .15, .3]:
            yield f'E03_screen_{policy}_{shift}', dict(policy=policy, screen=1, budgetShift=shift)
        for rate in [1, 2, 4]:
            yield f'E08_screen_{policy}_{rate}', dict(policy=policy, screen=1, inflow=rate,
                fixedFee=30, support=20, ops=40, setup=240)
    for rate in [2, 3, 4]:
        for discount in [.02, .04, .08, .12, .16]:
            yield f'E08_screen_d{discount}_{rate}', dict(policy='capped', screen=1,
                inflow=rate, discount=discount, fixedFee=30, support=20, ops=40, setup=240)
    for discount in [0, 10, 20, 30, 40]:
        for refer in [0, 50, 100]:
            yield f'E03_discount{discount}_ref{refer}', dict(discount=discount/100, referrals=refer/100)
    for cap, rent in [(5, 200), (10, 300), (20, 600), (20, 1200), (50, 1000), (100, 2000)]:
        yield f'E03_cap{cap}_rent{rent}', dict(cap=cap, start=cap*4//5, rent=rent, inflow=cap/10)
    for grace in [0, 1, 2, 3, 6]:
        for reserve in [0, .25, .5, 1, 2]:
            yield f'E04_g{grace}_b{reserve}', dict(grace=grace, reserve=reserve)
    for churn in [.01, .05, .10, .15, .20]:
        yield f'E05_churn{churn}', dict(churn=churn)
    for shock in [3, 5, 8]:
        for default in [0, .05, .10]:
            yield f'E05_loss{shock}_bad{default}', dict(shock=shock, defaultRate=default,
                                                       setup=500, ops=40)
    for calls in [.1, .5, .9]:
        for space in [.25, .5, .75]:
            for strict in [0, 1]:
                yield f'E06_calls{calls}_zone{space}_strict{strict}', dict(
                    callShare=calls, callSpace=space, strict=strict)
    for wait in [0, 1, 3]:
        yield f'E06_wait{wait}', dict(wait=wait)
    for rate in [1, 2, 4]:
        for fee, fixed in [(0, 30), (1, 0), (2, 0), (3, 0)]:
            yield f'E08_in{rate}_fee{fee}_fixed{fixed}', dict(
                inflow=rate, fee=fee, fixedFee=fixed, support=20, ops=40, setup=240)


def summarize(x, c):
    (occ, full, exits, first, short, need, total, paid, cash, platform,
     wrong, expired, ref, rebates, over, gap) = x.T
    assert np.all((occ >= 0) & (occ <= c['cap']*24))
    assert np.all((gap > 1e-7) == (need > c['reserve']*c['rent'] + 1e-7))
    if c['strict']:
        assert not wrong.any()
    return dict(occupancy_pct=occ.mean()/24/c['cap']*100,
                full_pct=full.mean()/24*100, exits_year=exits.mean()/2,
                reach80_3m_pct=(first <= 3).mean()*100,
                reach80_24m_pct=(first <= 24).mean()*100,
                short_month_pct=short.mean()/24*100,
                initial_p95=np.percentile(need, 95),
                depleted_pct=(gap > 1e-7).mean()*100,
                backstop_month=gap.mean()/24,
                paid_per_firm=total.sum()/paid.sum() if paid.sum() else None,
                operator_month=cash.mean()/24, operator_p05=np.percentile(cash, 5)/24,
                operator_loss_pct=(cash < -1e-6).mean()*100,
                platform_month=platform.mean()/24, mismatch_pct=wrong.sum()/max(1,occ.sum())*100,
                expired_month=expired.mean()/24, referred_24m=ref.mean(),
                refunds_month=rebates.mean()/24, over_budget_pct=over.sum()/max(1,occ.sum())*100)


def save(path, rows):
    with path.open('w', encoding='utf8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        w.writeheader()
        for row in rows:
            w.writerow({k: round(float(v), 5) if isinstance(v, (float, np.floating)) else v
                        for k, v in row.items()})


def facilities(runs):
    # One 8-hour day per path. Shared requests and service times per resource type.
    rows = []
    for resource, minutes, requests in [('booth', 25, 32), ('meeting', 50, 12), ('printer', 4, 60)]:
        for peak in (False, True):
            rng = np.random.default_rng(2701 + int(peak))
            arrivals = rng.uniform(0, 480, (runs, requests))
            if peak:
                arrivals[:, :requests//2] = rng.uniform(120, 180, (runs, requests//2))
            arrivals.sort(axis=1)
            durations = rng.uniform(.5*minutes, 1.5*minutes, arrivals.shape)
            for units in (1, 2, 3, 4):
                free = np.zeros((runs, units))
                waits = np.empty_like(arrivals)
                idx = np.arange(runs)
                for j in range(requests):
                    unit = free.argmin(axis=1)
                    start = np.maximum(free[idx, unit], arrivals[:, j])
                    waits[:, j] = start-arrivals[:, j]
                    free[idx, unit] = start + durations[:, j]
                rows.append(dict(resource=resource, peak=int(peak), units=units,
                                 days=runs, requests_day=requests,
                                 wait_p95_min=np.percentile(waits, 95),
                                 wait_over10_pct=(waits > 10).mean()*100,
                                 overtime_min=np.maximum(free.max(axis=1)-480, 0).mean()))
    return rows


def run(runs, out):
    if not 2 <= runs <= 100000 or runs % 2:
        raise ValueError('runs must be even, 2..100000')
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp)/'model'
        subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror',
                        str(ROOT/'model.cpp'),'-o',str(exe)], check=True)
        for name, changes in scenarios():
            c = BASE | changes
            size = runs * 5 if '_screen_' in name else runs
            params = ' '.join(map(str,c.values()))
            lines = ''.join(f'0 {size//2} {seed} {params}\n' for seed in SEEDS)
            raw = subprocess.check_output([str(exe)],input=lines,text=True)
            data = np.fromstring(raw,sep=' ').reshape(size,17)[:,1:]
            assert np.isfinite(data).all()
            a, b = [summarize(d,c) for d in np.split(data,2)]
            diff = {k+'_delta':abs(a[k]-b[k]) for k in
                    ['occupancy_pct','depleted_pct','operator_month','initial_p95']}
            rows.append(dict(case=name, paths=size, **c, **summarize(data,c), **diff))
    assert len(rows)==len(set(r['case'] for r in rows))
    save(out/'scenarios.csv', rows)
    save(out/'facilities.csv', facilities(runs))
    print(len(rows), 'scenarios,', sum(r['paths'] for r in rows), 'path evaluations;',24*runs, 'facility days')


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--runs',type=int,default=10000)
    p.add_argument('--out',type=Path,default=ROOT/'results')
    args = p.parse_args()
    run(args.runs,args.out)
