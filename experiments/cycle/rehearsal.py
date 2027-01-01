"""End-to-end local rehearsal. No actual interviews, contracts, payments or PII."""
import argparse
from pathlib import Path

from src import matching as match, ledger, booking, leads, reports
from src.matching import Actor
from .business import Report
from .core import Market, PRICE, boundary, save, sites
from .extension import signal_value, CHECK


def database(path=":memory:"):
    db = match.connect(path)
    for service in (ledger, booking, leads):
        service.install(db)
    return db


def admit(db, op, members, now):
    offers = match.dispatch(db, op, now)
    if set(offers) != set(members):
        raise ArithmeticError("dispatch mismatch")
    for offer in offers:
        match.respond(db, members[offer], offer, now+1, True)
        match.confirm(db, op, offer, now+2)


def sandbox():
    db = database()
    op = Actor(1)
    match.create_site(db, op, 2, 2, True)
    members = {}
    ready = dict.fromkeys(match.REQUIRED, True)
    for i in range(1, 5):
        firm = Actor(1, i)
        app = match.apply(db, firm, "quiet" if i <= 2 else "calls", PRICE, 1, 7, ready)
        members[app] = firm
    admit(db, op, members, 0)
    book = booking.book(db, members[1], "printer", 1, 1, 0, 10)
    booking.use(db, members[1], book, 1, 1, 0)
    booking.use(db, members[1], book, 1, 1, 9, finish=True)
    if leads.route(db, members[1], 1, True, (2, 3)) != 2:
        raise ArithmeticError("incorrect assignment")
    # One scheduled exit, no replacement before the fifth month.
    match.depart(db, op, 4, 2)
    replacement = Actor(1, 5)
    app = match.apply(db, replacement, "calls", PRICE, 5, 7, ready)
    admit(db, op, {app: replacement}, 4)
    result = []
    try:
        for m in range(1, 6):
            close = ledger.close(db, op, m, m)
            if ledger.close(db, op, m, m) != close:
                raise ArithmeticError("close not idempotent")
            key = close["id"]
            for (contract,) in db.execute("SELECT contract FROM event WHERE closing=? ORDER BY id",
                                         (key,)).fetchall():
                if m == 2 and contract == 2:
                    continue  # one unpaid invoice
                receipt = ledger.post(db, op, key, contract, m*100+contract, close["unit"])
                if m == 3 and contract == 3:
                    # Correct one service interruption with a partial refund and credit.
                    charge = db.execute("""SELECT id FROM event WHERE closing=? AND contract=?
                                        AND reason='tariff'""", (key, contract)).fetchone()[0]
                    new = close["unit"]-20_000
                    ledger.post(db, op, key, contract, 901, new, receipt, "refund")
                    ledger.post(db, op, key, contract, 902, new, charge, "correction")
            result.append(dict(synthetic=1, **reports.summary(db, op, m), grace_left=close["grace"]))
    finally:
        db.close()
    return result


def offer(price, free_decision, fit, authority, evidence, value):
    """No sale where free evidence suffices, a blocking gate is open or value is too low."""
    if free_decision is True:
        return "free_stop"
    if any(v is not True for v in (fit, authority, evidence)) or free_decision is not False:
        return "pending"
    if value is None or not value > price:
        return "free_only"
    return "test_quote"


def screening():
    rows = []
    for site in sites().values():
        edge = boundary(site, Market(), 20)
        reject = edge["owner_full_margin"] < 0
        result = offer(330_000, reject, None, None, None, None)
        rows.append(dict(site=site.key, source="asking_scenario", evidence="20_seats",
                         action=result, test_price=None, actual_sales=0))
    # Made-up payoffs, deliberately separate from both historical advertised spaces.
    for name, loss, gain, fit in (("X1", -5_000_000, 5_000_000, True),
                                  ("X2", -5_000_000, 5_000_000, False),
                                  ("X3", -500_000, 500_000, True)):
        extra = (signal_value(loss, gain, .5, .9)-signal_value(loss, gain, .5, .7)-CHECK)
        result = offer(330_000, False, fit, True, True, extra)
        rows.append(dict(site=name, source="synthetic", evidence="two_states",
                         action=result, test_price=330_000 if result == "test_quote" else None,
                         actual_sales=0))
    return rows


def mock_months():
    r = Report()
    return [dict(synthetic=1, inquiries=80, orders=n, refunds=k, **r.month(80, n, k))
            for n, k in ((0, 0), (12, 1), (14, 1), (16, 1), (16, 2), (16, 3))]


def run(out):
    save(out/"ledger.csv", sandbox())
    save(out/"screening.csv", screening())
    save(out/"report_month.csv", mock_months())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    run(parser.parse_args().out)
