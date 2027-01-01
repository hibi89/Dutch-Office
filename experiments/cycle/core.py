"""Offline quote and owner decision boundary. All money in KRW, full precision until export."""
import csv
import math
import numbers
from dataclasses import dataclass
from pathlib import Path
from datetime import date
from urllib.parse import urlsplit

from experiments.busan.pilot import read_asks

ROOT = Path(__file__).resolve().parent
INPUT = ROOT / "inputs"
HORIZON = 24
CAPACITIES = (16, 20, 24, 28, 32)
PRICE = 245_000
CUT = 2_500
VAT = .10
PREMIUM = 100_000
PLATFORM_MIN = 50_000
FEE = 260_000
SUPPORT = 200_000
ONBOARD = 60_000
JOIN = 5_000
PER_REQUEST = 5_000
PER_FIRM = 5_000
PROCESSING = .03
BASE_FIT = 2_400_000
TRAIN, VERIFY, SALES = 20270101, 30270101, 40270101


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def save(path, records):
    def formatted(v):
        if isinstance(v, numbers.Real) and not isinstance(v, numbers.Integral):
            if not math.isfinite(v):
                raise ValueError("nonfinite metric")
            return round(float(v), 6)
        return v
    if not records:
        raise ValueError("empty output")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=records[0], lineterminator="\n")
        w.writeheader()
        for record in records:
            if record.keys() != records[0].keys():
                raise ValueError("columns changed")
            w.writerow({k: formatted(v) for k, v in record.items()})


def check_sources(records):
    seen, keys = set(), set()
    for row in records:
        key = row["id"]
        url = urlsplit(row["url"])
        date.fromisoformat(row["as_of"])
        signature = (row["url"], row.get("amount_krw", row.get("krw")))
        if not key or key in keys or signature in seen:
            raise ValueError("duplicate item")
        if url.scheme != "https" or not url.hostname or url.username:
            raise ValueError("invalid source")
        if "amount_krw" in row:
            if row["term"] not in {"month", "30days", "hour", "report"}:
                raise ValueError("unknown term")
            if row["vat"] not in {"free", "included", "excluded", "unknown"}:
                raise ValueError("unknown tax convention")
            if (int(row["amount_krw"]) == 0) != (row["vat"] == "free"):
                raise ValueError("zero without free service")
        for field in ("amount_krw", "management_krw", "deposit_krw", "walk_min", "krw"):
            if row.get(field) and int(row[field]) < 0:
                raise ValueError(field)
        if row.get("m2") and not 0 < float(row["m2"]) < 1e6:
            raise ValueError("area")
        keys.add(key)
        seen.add(signature)


def evidence():
    items = rows(INPUT / "alternatives.csv")
    prices = rows(INPUT / "costs.csv")
    check_sources(items)
    check_sources(prices)
    costs = {r["id"]: int(r["krw"]) for r in prices}
    return items, costs


@dataclass(frozen=True)
class Site:
    key: str
    py: float
    deposit: int
    rent: int
    management: int
    furniture: int

    def __post_init__(self):
        if not self.key or any(not math.isfinite(x) or x < 0 for x in
                               (self.py, self.deposit, self.rent, self.management, self.furniture)):
            raise ValueError("incomplete site or negative cost")
        if not self.rent or not self.py:
            raise ValueError("area and rent must be positive")


def sites():
    _, costs = evidence()
    source = read_asks(ROOT.parent / "busan" / "asks.csv")
    return {r["id"]: Site(r["id"], r["exclusive_m2"] * .3025,
                          *(round(10_000*r[k]) for k in ("deposit_w", "rent_w", "management_w")),
                          costs["desk"] + costs["chair"])
            for r in source if r["id"] in ("SS", "SM") and r["scope"] == "trial"}


@dataclass(frozen=True)
class Market:
    name: str = "base"
    vacancy: float = 2
    idle_share: float = .5
    interest: float = .03
    ops: int = 600_000
    pre: float = 24
    flow: float = 4
    churn: float = .05
    bad: float = .01
    qualify: float = .45
    cancel: float = .15
    fixed_fit: int = BASE_FIT
    reuse: bool = False
    shock: bool = False
    call_share: float = .5

    def __post_init__(self):
        for x in (self.idle_share, self.interest, self.churn, self.bad,
                  self.qualify, self.cancel, self.call_share):
            if not 0 <= x <= 1:
                raise ValueError("invalid proportion")
        if not 0 <= self.vacancy <= 12 or any(not math.isfinite(x) or x < 0 for x in
                                              (self.pre, self.flow, self.ops, self.fixed_fit)):
            raise ValueError("invalid cost or demand")


def alternative(site, market):
    return ((site.rent + site.deposit*market.interest/12)*(1-market.vacancy/12)
            - site.management*market.idle_share*market.vacancy/12)


def setup(site, market, cap):
    return market.fixed_fit + (0 if market.reuse else cap*site.furniture)


def unit_rate(bad, vat=VAT, fee=PROCESSING):
    # VAT charged on billed amounts, collection fees on money actually received.
    return (1-bad)*(1-fee) - vat/(1+vat)


def price(n, cap, discount, left=0):
    if not 0 <= n <= cap or cap < 1 or not 0 <= left <= 2:
        raise ValueError("invalid seats or grace")
    return PRICE - (CUT if discount and (left or n == cap) else 0)


def boundary(site, market, cap, discount=False):
    if not isinstance(cap, int) or cap <= 0 or .4*site.py/cap < 1.2:
        raise ValueError("floor area assumption violated")
    target = alternative(site, market) + PREMIUM
    fixed = (site.management + market.ops + FEE + market.flow*PER_REQUEST
             + setup(site, market, cap)/HORIZON)
    net = unit_rate(market.bad)
    full = price(cap, cap, discount)
    def margin(n, left):
        return n*(price(n, cap, discount, left)*net-PER_FIRM) - fixed - target
    def okay(left):
        return [n for n in range(1, cap+1) if margin(n, left) >= 0]
    qualifying, grace = okay(0), okay(2)
    needed = None if net <= 0 else max(0, (target+fixed+cap*PER_FIRM)/(net*cap))
    return dict(site=site.key, market=market.name, cap=cap, plan="discount" if discount else "fixed",
                work_py_per_seat=.4*site.py/cap, alternative=target-PREMIUM,
                setup=setup(site, market, cap), monthly_fixed=fixed,
                occupied_min=min(qualifying, default=None),
                occupied_all="|".join(map(str, qualifying)), grace_all="|".join(map(str, grace)),
                gross_floor_full=None if needed is None else math.ceil(needed),
                owner_full_margin=margin(cap, 0), platform_replacement_cm=FEE-SUPPORT-JOIN*cap*market.churn,
                monthly_requests_lower=cap*market.churn/market.qualify if market.qualify else None,
                price_full=full, full_below_ceiling=int(needed is not None and needed <= PRICE))


def desk_comparison():
    items, costs = evidence()
    records = []
    for row in items:
        v = int(row["amount_krw"])
        price_gross = round(v*(1+VAT)) if row["vat"] == "excluded" else v
        mgmt = row["management_krw"]
        subtotal = price_gross + int(mgmt) if mgmt else None
        records.append(dict(id=row["id"], scope=row["scope"], term=row["term"],
                            headline_after_known_vat=price_gross,
                            listed_plus_management=subtotal,
                            vat_known=int(row["vat"] != "unknown"),
                            direct_equivalence="unverified"))
    return records
