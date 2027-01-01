"""DO-07. Service-month reconciliation. No contact details or other firms' statements."""
from src.matching import integer


def summary(db, op, month):
    row = db.execute("""SELECT c.month, c.occupied, c.unit, c.total AS original,
            coalesce(sum(CASE WHEN e.kind='invoice' THEN amount ELSE 0 END),0) AS billed,
            coalesce(sum(CASE WHEN e.kind='cash' THEN amount ELSE 0 END),0) AS received
            FROM closing c LEFT JOIN event e ON e.closing=c.id
            WHERE c.site=? AND c.month=? GROUP BY c.id""", (op.operator(), integer(month))).fetchone()
    if not row:
        raise ValueError("month not closed")
    return dict(row, due=row["billed"]-row["received"])


def statement(db, actor, month, contract):
    rows = db.execute("""SELECT l.month, l.occupied, l.total, e.kind, e.amount, e.reason
             FROM event e JOIN closing l ON l.id=e.closing JOIN contract c ON c.id=e.contract
             WHERE c.site=? AND l.site=c.site AND c.firm=? AND l.month=? AND c.id=?
             ORDER BY e.id""", (actor.site, actor.tenant(), integer(month), integer(contract))).fetchall()
    if not rows:
        raise PermissionError("no accessible statement")
    return [dict(row) for row in rows]
