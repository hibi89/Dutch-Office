"""DO-05. KRW journal for the two P2 tariffs. No shared reserve or real payment processor."""
from src.matching import LIMIT, atomic, config, integer


def install(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS closing(
      id INTEGER PRIMARY KEY, site INTEGER NOT NULL REFERENCES site, month INTEGER NOT NULL,
      marker INTEGER NOT NULL, policy INTEGER NOT NULL, previous INTEGER REFERENCES closing,
      occupied INTEGER NOT NULL, capacity INTEGER NOT NULL, unit INTEGER NOT NULL,
      grace INTEGER NOT NULL, discount INTEGER NOT NULL, total INTEGER NOT NULL,
      reserve INTEGER NOT NULL CHECK(reserve=0), approver TEXT NOT NULL,
      UNIQUE(site,month), UNIQUE(site,marker));
    CREATE TABLE IF NOT EXISTS event(
      id INTEGER PRIMARY KEY, closing INTEGER NOT NULL REFERENCES closing,
      contract INTEGER NOT NULL REFERENCES contract, kind TEXT NOT NULL,
      amount INTEGER NOT NULL, reason TEXT NOT NULL, reversed INTEGER UNIQUE REFERENCES event);
    CREATE UNIQUE INDEX IF NOT EXISTS one_invoice ON event(contract,closing) WHERE reason='tariff';
    CREATE TABLE IF NOT EXISTS request(
      site INTEGER NOT NULL REFERENCES site, marker INTEGER NOT NULL, closing INTEGER NOT NULL,
      contract INTEGER NOT NULL, kind TEXT NOT NULL, amount INTEGER NOT NULL, reason TEXT NOT NULL,
      original INTEGER NOT NULL, result INTEGER NOT NULL REFERENCES event, PRIMARY KEY(site,marker));
    """)


def close(db, op, month, marker, policy=1):
    s = op.operator()
    integer(month)
    integer(marker)
    integer(policy)
    with atomic(db):
        old = db.execute("SELECT * FROM closing WHERE site=? AND marker=?", (s, marker)).fetchone()
        if old:
            if (month, policy) != (old["month"], old["policy"]):
                raise ValueError("key conflict")
            return dict(old)
        site = config(db, s)
        if site["closed"]+1 != month or policy != site["policy"]:
            raise ValueError("nonsequential month or stale policy")
        prior = db.execute("SELECT id,grace FROM closing WHERE site=? AND month=?", (s, month-1)).fetchone()
        if month > 1 and prior is None:
            raise ValueError("missing previous close")
        firms = db.execute("SELECT id FROM contract WHERE site=? AND first<=? AND ?<last ORDER BY id",
                           (s, month, month)).fetchall()
        n, cap = len(firms), site["cap"]
        if n > cap:
            raise ArithmeticError("overbooked")
        left = prior["grace"] if prior else 0
        cut = 2_500 if site["discount"] and (left or n == cap) else 0
        grace = 2 if site["discount"] and n == cap else max(0, left-1)
        unit = LIMIT-cut
        key = db.execute("""INSERT INTO closing
                  (site,month,marker,policy,previous,occupied,capacity,unit,grace,discount,total,reserve,approver)
                  VALUES(?,?,?,?,?,?,?,?,?,?,?,0,'site_operator')""",
                         (s, month, marker, policy, prior["id"] if prior else None, n, cap,
                          unit, grace, cut*n, n*unit)).lastrowid
        db.executemany("""INSERT INTO event(closing,contract,kind,amount,reason)
                       VALUES(?,?,'invoice',?,'tariff')""", [(key, f["id"], unit) for f in firms])
        db.execute("UPDATE site SET closed=? WHERE id=?", (month, s))
        return dict(db.execute("SELECT * FROM closing WHERE id=?", (key,)).fetchone())


def post(db, op, closing, contract, marker, amount, original=0, reason="receipt"):
    """Receipt, or full reversal plus replacement in one transaction. Positive KRW only.
    Cash corrections to zero represent removal of an erroneous record or a full refund.
    """
    s = op.operator()
    integer(amount, 0)
    integer(marker)
    integer(original, 0)
    integer(closing)
    integer(contract)
    if ((not original and (reason != "receipt" or amount == 0))
            or (original and reason not in ("correction", "refund"))):
        raise ValueError("reason and event inconsistent")
    with atomic(db):
        prior = db.execute("SELECT * FROM request WHERE site=? AND marker=?", (s, marker)).fetchone()
        if prior:
            if any(prior[k] != v for k, v in dict(closing=closing, contract=contract, amount=amount,
                                                 reason=reason, original=original).items()):
                raise ValueError("key conflict")
            return prior["result"]
        row = db.execute("""SELECT c.unit FROM closing c JOIN event e ON e.closing=c.id
           WHERE c.site=? AND c.id=? AND e.contract=? AND e.reason='tariff'""",
                         (s, closing, contract)).fetchone()
        if not row:
            raise PermissionError("no matching invoice at this site")
        kind = "cash"
        if original:
            old = db.execute("""SELECT * FROM event WHERE id=? AND closing=? AND contract=?
                 AND reversed IS NULL AND NOT EXISTS (SELECT 1 FROM event WHERE reversed=?)""",
                             (original, closing, contract, original)).fetchone()
            if not old:
                raise ValueError("not a reversible item")
            kind = old["kind"]
            if reason == "refund" and (kind != "cash" or amount >= old["amount"]):
                raise ValueError("a refund must reduce receipts")
            if kind == "invoice" and amount > row["unit"]:
                raise ValueError("cannot charge beyond tariff")
            db.execute("""INSERT INTO event(closing,contract,kind,amount,reason,reversed)
                       VALUES(?,?,?,?,'reverse',?)""", (closing, contract, kind, -old["amount"], original))
        result = db.execute("""INSERT INTO event(closing,contract,kind,amount,reason)
                         VALUES(?,?,?,?,?)""", (closing, contract, kind, amount, reason)).lastrowid
        balance = db.execute("""SELECT sum(CASE kind WHEN 'invoice' THEN amount ELSE -amount END)
                   FROM event WHERE closing=? AND contract=?""", (closing, contract)).fetchone()[0]
        if balance < 0:
            raise ValueError("refund excess before adjusting invoice")
        db.execute("INSERT INTO request VALUES(?,?,?,?,?,?,?,?,?)",
                   (s, marker, closing, contract, kind, amount, reason, original, result))
        return result
