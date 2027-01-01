"""DO-06. In-memory job authorization only. No spool files, documents or physical device access."""
from src.matching import active, atomic, integer


def install(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS booking(
      id INTEGER PRIMARY KEY, site INTEGER NOT NULL, contract INTEGER NOT NULL REFERENCES contract,
      resource TEXT NOT NULL, month INTEGER NOT NULL, day INTEGER NOT NULL,
      first INTEGER NOT NULL, last INTEGER NOT NULL, finished INTEGER NOT NULL DEFAULT 0,
      CHECK (last>first));
    CREATE TRIGGER IF NOT EXISTS booking_guard BEFORE INSERT ON booking
      WHEN EXISTS(SELECT 1 FROM booking b WHERE b.site=NEW.site AND b.month=NEW.month
        AND b.day=NEW.day AND b.resource=NEW.resource AND b.first<NEW.last AND NEW.first<b.last)
      BEGIN SELECT RAISE(ABORT,'resource in use'); END;
    """)


def book(db, actor, resource, month, day, first, last):
    if (resource not in ("meeting", "booth", "printer") or
            integer(first, 0, 479) >= integer(last, 1, 480)):
        raise ValueError("invalid resource or interval")
    integer(day, 1, 28)
    with atomic(db):
        contract = active(db, actor, month)
        return db.execute("""INSERT INTO booking(site,contract,resource,month,day,first,last)
                           VALUES(?,?,?,?,?,?,?)""",
                          (actor.site, contract, resource, month, day, first, last)).lastrowid


def use(db, actor, reservation, month, day, minute, finish=False):
    """Permit only during the half-open window. No data ever stored in the device model."""
    if type(finish) is not bool:
        raise ValueError("invalid operation")
    with atomic(db):
        contract = active(db, actor, month)
        row = db.execute("""SELECT resource FROM booking WHERE site=? AND contract=? AND id=? AND
                 month=? AND day=? AND first<=? AND ?<last AND finished=0""",
                         (actor.site, contract, integer(reservation), month, integer(day, 1, 28),
                          integer(minute, 0, 480), minute)).fetchone()
        if not row:
            raise PermissionError("no active reservation")
        if finish:
            db.execute("UPDATE booking SET finished=1 WHERE id=?", (reservation,))
        return "ended" if finish else "authorized"
