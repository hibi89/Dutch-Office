"""DO-04. Local synthetic workbench. Principal and monotone clock come from trusted harness only."""
from contextlib import contextmanager
from dataclasses import dataclass
import sqlite3


REQUIRED = frozenset({"hours", "visitors", "parking", "storage", "equipment", "privacy",
                      "access", "industry", "soundproofing", "authority"})
LIMIT = 245_000
EXPIRY = 48*60


def integer(value, low=1, high=10**9):
    if type(value) is not int or not low <= value <= high:
        raise ValueError("invalid integer")
    return value


@dataclass(frozen=True)
class Actor:
    site: int
    firm: int = 0  # 0 is the local site operator

    def __post_init__(self):
        integer(self.site)
        integer(self.firm, 0)

    def operator(self):
        if self.firm:
            raise PermissionError("operator only")
        return self.site

    def tenant(self):
        if not self.firm:
            raise PermissionError("firm only")
        return self.firm


@contextmanager
def atomic(db):
    db.execute("BEGIN IMMEDIATE")
    try:
        yield
        db.commit()
    except BaseException:
        db.rollback()
        raise


def connect(path=":memory:"):
    db = sqlite3.connect(path, isolation_level=None, timeout=5)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript("""
    CREATE TABLE IF NOT EXISTS site(
      id INTEGER PRIMARY KEY, cap INTEGER NOT NULL, discount INTEGER NOT NULL,
      closed INTEGER NOT NULL DEFAULT 0, policy INTEGER NOT NULL DEFAULT 1);
    CREATE TABLE IF NOT EXISTS seat(
      site INTEGER REFERENCES site, seat INTEGER, zone TEXT NOT NULL, PRIMARY KEY(site,seat));
    CREATE TABLE IF NOT EXISTS application(
      id INTEGER PRIMARY KEY, site INTEGER NOT NULL REFERENCES site, firm INTEGER NOT NULL,
      zone TEXT NOT NULL, ceiling INTEGER NOT NULL, first INTEGER NOT NULL, last INTEGER NOT NULL,
      state TEXT NOT NULL, seat INTEGER, expires INTEGER,
      CHECK (last>first AND ceiling>=245000), FOREIGN KEY(site,seat) REFERENCES seat);
    CREATE TABLE IF NOT EXISTS contract(
      id INTEGER PRIMARY KEY REFERENCES application, site INTEGER NOT NULL, seat INTEGER NOT NULL,
      firm INTEGER NOT NULL, first INTEGER NOT NULL, last INTEGER NOT NULL,
      CHECK(first<last), FOREIGN KEY(site,seat) REFERENCES seat);
    CREATE TRIGGER IF NOT EXISTS no_overlap BEFORE INSERT ON contract
      WHEN EXISTS(SELECT 1 FROM contract c WHERE c.site=NEW.site AND
        (c.seat=NEW.seat OR c.firm=NEW.firm) AND c.first<NEW.last AND NEW.first<c.last)
      BEGIN SELECT RAISE(ABORT,'overlapping contract'); END;
    CREATE TRIGGER IF NOT EXISTS shorten_only BEFORE UPDATE ON contract
      WHEN NEW.last>OLD.last OR NEW.first!=OLD.first OR NEW.seat!=OLD.seat OR NEW.site!=OLD.site
        OR NEW.id!=OLD.id OR NEW.firm!=OLD.firm OR NEW.last<=(SELECT closed FROM site WHERE id=OLD.site)
      BEGIN SELECT RAISE(ABORT,'contract history locked'); END;
    """)
    return db


def create_site(db, op, quiet, calls, discount=False):
    site = op.operator()
    cap = integer(quiet, 0, 100)+integer(calls, 0, 100)
    if not 1 <= cap <= 100 or type(discount) is not bool:
        raise ValueError("invalid configuration")
    with atomic(db):
        db.execute("INSERT INTO site(id,cap,discount) VALUES(?,?,?)", (site, cap, discount))
        db.executemany("INSERT INTO seat VALUES(?,?,?)",
                       [(site, i+1, "quiet" if i < quiet else "calls") for i in range(cap)])


def config(db, site):
    r = db.execute("SELECT * FROM site WHERE id=?", (site,)).fetchone()
    if r is None:
        raise ValueError("unknown site")
    return r


def apply(db, actor, zone, ceiling, first, last, review):
    """review is a synthetic evidence checklist, supplied by the operator, never client attestations."""
    f, s = actor.tenant(), actor.site
    if (zone not in ("quiet", "calls") or integer(ceiling) < LIMIT
            or integer(last) <= integer(first) or set(review) != REQUIRED
            or not all(v is True for v in review.values())):
        raise ValueError("missing or conflicting requirements")
    with atomic(db):
        if first <= config(db, s)["closed"]:
            raise ValueError("already closed")
        if db.execute("""SELECT 1 FROM application WHERE site=? AND firm=? AND
          state IN ('waiting','offered','held') AND first<? AND ?<last""", (s, f, last, first)).fetchone():
            raise ValueError("duplicate pending application")
        if db.execute("SELECT 1 FROM contract WHERE site=? AND firm=? AND first<? AND ?<last",
                      (s, f, last, first)).fetchone():
            raise ValueError("already contracted")
        return db.execute("""INSERT INTO application(site,firm,zone,ceiling,first,last,state)
            VALUES(?,?,?,?,?,?,'waiting')""", (s, f, zone, ceiling, first, last)).lastrowid


def dispatch(db, op, now):
    """FIFO within hard-compatible zones. Holds and unexpired offers reserve only their own interval."""
    s = op.operator()
    integer(now, 0)
    created = []
    with atomic(db):
        closed = config(db, s)["closed"]
        db.execute("""UPDATE application SET state='expired' WHERE site=? AND state IN
            ('waiting','offered','held') AND (first<=? OR expires<=?)""", (s, closed, now))
        queue = db.execute("SELECT * FROM application WHERE site=? AND state='waiting' ORDER BY id",
                           (s,)).fetchall()
        for a in queue:
            row = db.execute("""SELECT seat FROM seat t WHERE t.site=? AND zone=?
              AND NOT EXISTS (SELECT 1 FROM contract c WHERE c.site=t.site AND c.seat=t.seat
                AND c.first<? AND ?<c.last)
              AND NOT EXISTS (SELECT 1 FROM application x WHERE x.site=t.site AND x.seat=t.seat
                AND x.state IN ('offered','held') AND x.first<? AND ?<x.last)
              ORDER BY seat LIMIT 1""", (s, a["zone"], a["last"], a["first"], a["last"], a["first"])).fetchone()
            if row:
                db.execute("UPDATE application SET state='offered',seat=?,expires=? WHERE id=?",
                           (row["seat"], now+EXPIRY, a["id"]))
                created.append(a["id"])
    return created


def respond(db, actor, offer, now, consent):
    if type(consent) is not bool:
        raise ValueError("explicit decision needed")
    state = "held" if consent else "declined"
    with atomic(db):
        n = db.execute("""UPDATE application SET state=? WHERE site=? AND firm=? AND id=?
                      AND state='offered' AND expires>? AND first>?""",
                       (state, actor.site, actor.tenant(), integer(offer), integer(now, 0),
                        config(db, actor.site)["closed"])).rowcount
        if not n:
            raise ValueError("unavailable or expired")
    return state


def confirm(db, op, offer, now):
    s = op.operator()
    with atomic(db):
        a = db.execute("""SELECT * FROM application WHERE id=? AND site=? AND state='held'
            AND expires>? AND first>?""", (integer(offer), s, integer(now, 0), config(db, s)["closed"])).fetchone()
        if a is None:
            raise ValueError("hold unavailable")
        db.execute("INSERT INTO contract VALUES(?,?,?,?,?,?)",
                   (offer, s, a["seat"], a["firm"], a["first"], a["last"]))
        db.execute("UPDATE application SET state='confirmed' WHERE id=?", (offer,))
    return offer


def depart(db, op, contract, end):
    """Advance the exclusive end. Refuse if equipment still booked in the removed period."""
    s = op.operator()
    with atomic(db):
        if integer(end) <= config(db, s)["closed"]:
            raise ValueError("cannot change closed months")
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='booking'").fetchone():
            if db.execute("SELECT 1 FROM booking WHERE contract=? AND site=? AND month>=?",
                          (contract, s, end)).fetchone():
                raise ValueError("outstanding reservations")
        n = db.execute("UPDATE contract SET last=? WHERE site=? AND id=? AND first<? AND last>?",
                       (end, s, integer(contract), end, end)).rowcount
        if not n:
            raise ValueError("invalid departure")


def active(db, actor, month):
    row = db.execute("SELECT id FROM contract WHERE site=? AND firm=? AND first<=? AND ?<last",
                     (actor.site, actor.tenant(), integer(month), month)).fetchone()
    if not row:
        raise PermissionError("no active contract")
    return row["id"]
