"""DutchOffice three-party selection. No holdout paths are used to tune offers."""
import argparse
import csv
import subprocess
import tempfile
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent
FEES = [24, 25, 26, 27, 28, 29, 30, 32, 35]
RATES = (2, 3, 4)
TRAIN, TEST = 4700000, 8900000


def offers():
    for cap in [23, 23.5, 24, 24.5, 25, 25.5, 26]:
        yield cap, 0, 0
        for cut in [.25, .5, .75, 1, 1.25]:
            for grace in [0, 1, 2]:
                yield cap, cut, grace


def market(rate, shift=0, caution=.5, jump=.02, churn=.05, bad=.01, shock=0):
    return rate, shift, caution, jump, churn, bad, shock


def simulate(exe, offer, m, runs, seed):
    request = ' '.join(map(str, (*offer,*m,runs,seed)))+'\n'
    raw = subprocess.check_output([str(exe)], input=request, text=True)
    x = np.fromstring(raw, sep=' ').reshape(runs,8)
    assert np.isfinite(x).all() and np.all(x[:, 0] <= 480)
    assert np.all(x[:, 2] <= x[:, 1]+1e-7)
    return x


def wilson(p,n):
    z=1.96
    w=z*z/n
    center=(p+w/2)/(1+w)
    half=z*np.sqrt(p*(1-p)/n+w/(4*n))/(1+w)
    return 100*(center-half),100*(center+half)


def evaluate(data, fee, vacant=2, costs=50, support=20, ceiling=24.5, rent=400, idle_cost=0):
    seats,billed,collected,over,rise,joins,exits,full=data.T
    avg=billed/np.maximum(seats,1)
    tenant=(seats>0)&(avg<=ceiling+1e-8)&(over<=.05*seats)&(rise<=1.000001)
    alternative=rent*(12-vacant)/12-idle_cost*vacant/12
    owner=collected/24-costs-fee
    platform=fee-support-.5*joins/24
    assert np.allclose(owner+platform,collected/24-costs-support-.5*joins/24)
    joint=tenant&(owner>=alternative+10)&(platform>=5)
    lo,hi=wilson(joint.mean(),len(data))
    return dict(joint_pct=100*joint.mean(),lo95=lo,hi95=hi,
                tenant_pct=100*tenant.mean(),owner_pct=100*(owner>=alternative+10).mean(),
                platform_pct=100*(platform>=5).mean(),price=avg.mean(),
                owner=owner.mean(),owner_p05=np.percentile(owner,5),alternative=alternative,
                platform=platform.mean(),occupancy_pct=100*seats.mean()/480,
                full_pct=100*full.mean()/24,exits_year=exits.mean()/2,
                over_pct=100*over.sum()/max(1,seats.sum()),rise=rise.mean(),
                break_even_empty=12*(1-(owner.mean()-10)/rent)*(rent/(rent+idle_cost)))


def fit(exe,runs):
    rows=[]
    for offer in offers():
        cases=[simulate(exe,offer,market(r),runs,TRAIN) for r in RATES]
        for fee in FEES:
            values=[evaluate(x,fee) for x in cases]
            # Price cannot cause total rent to drop when the last tenant joins.
            cliff=20*(offer[0]-offer[1])-19*offer[0]
            passes=[v['joint_pct'] for v in values]
            rows.append(dict(cap=offer[0],cut=offer[1],grace=offer[2],fee=fee,
                paths_per_market=runs,last_seat_gain=cliff,
                eligible=int(cliff>=0 and offer[1]<=1 and offer[0]<=25),
                low=passes[0],medium=passes[1],high=passes[2],worst=min(passes),
                mean=np.mean(passes),tenant_price=values[1]['price'],
                owner=values[1]['owner'],platform=values[1]['platform']))
    feasible=[r for r in rows if r['eligible']]
    top=max(r['worst'] for r in feasible)
    # Within one percentage point, balance the central market's three cushions.
    for r in rows:
        r['balance']=min((24.5-r['tenant_price'])/.5,
                         (r['owner']-400*10/12-10)/20,(r['platform']-5)/2)
        r['shortlist']=int(r['eligible'] and r['worst']>=top-1)
    best=max((r for r in rows if r['shortlist']),
             key=lambda r:(r['balance'],r['mean'],-r['cap'],-r['fee']))
    return rows,best


def validate(exe,best,runs):
    chosen=best['cap'],best['cut'],best['grace']
    plans=[('chosen',chosen,best['fee']),('fixed25',(25,0,0),30),
           ('deep20',(25,5,1),30),('fixed_same',(best['cap'],0,0),best['fee']),
           ('less_fee',chosen,best['fee']-1),('more_fee',chosen,best['fee']+1)]
    output=[]
    for label,offer,fee in plans:
        for rate in [1,2,3,4,5]:
            data=simulate(exe,offer,market(rate),runs,TEST)
            def add(case,x,**opts):
                output.append(dict(plan=label,case=case,rate=rate,cap=offer[0],cut=offer[1],
                    grace=offer[2],fee=fee,paths=runs,**evaluate(x,fee,**opts)))
            add('base',data)
            if label=='chosen':
                for months in [0,1,3]:
                    add('vacant'+str(months),data,vacant=months)
                add('cost_plus20',data,costs=70)
                add('support_plus5',data,support=25)
                add('tenant24',data,ceiling=24)
                for name,kw in [('low_budget',dict(shift=-2)),('price_sensitive',dict(caution=1,jump=.08)),
                                ('no_jump',dict(caution=0,jump=0)),('shock',dict(shock=5,bad=.05)),
                                ('churn8',dict(churn=.08)),('arrears5',dict(bad=.05))]:
                    add(name,simulate(exe,offer,market(rate,**kw),runs,TEST))
    return output


def save(path,rows):
    with path.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        for r in rows:
            w.writerow({k:round(float(v),6) if isinstance(v,(float,np.floating)) else v for k,v in r.items()})


def run(out,train=3000,test=30000):
    if not 1<=train<=100000 or not 1<=test<=100000:
        raise ValueError('invalid path count')
    out.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        exe=Path(tmp)/'market'
        subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror',
                        str(ROOT/'market.cpp'),'-o',str(exe)],check=True)
        rows,best=fit(exe,train)
        save(out/'grid.csv',rows)
        save(out/'choice.csv',[best])
        print('Locked before holdout:',best,flush=True)
        save(out/'holdout.csv',validate(exe,best,test))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,default=ROOT/'results')
    run(p.parse_args().out)
