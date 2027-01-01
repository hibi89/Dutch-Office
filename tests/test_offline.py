import concurrent.futures
import sqlite3
import tempfile
import threading
import unittest
from pathlib import Path

from experiments.cycle import rehearsal
from src import matching as m, ledger, booking, reports, leads

OP, ALT, A, B, C = m.Actor(1), m.Actor(2), m.Actor(1, 1), m.Actor(1, 2), m.Actor(1, 3)
REVIEW = dict.fromkeys(m.REQUIRED, True)


def apply(db, firm, zone="quiet", start=1, end=6):
    return m.apply(db, firm, zone, 245_000, start, end, REVIEW)


class Operations(unittest.TestCase):
    def setUp(self):
        self.db = db = rehearsal.database()
        self.addCleanup(db.close)
        m.create_site(db, OP, 2, 1, True)
        m.create_site(db, ALT, 1, 0)

    def fill(self):
        db = self.db
        keys = [apply(db, A), apply(db, B), apply(db, C, "calls")]
        rehearsal.admit(db, OP, dict(zip(keys, (A, B, C))), 0)
        return keys

    def test_checklist_budget_and_zone(self):
        db = self.db
        for review in ({}, {**REVIEW, "access": None}, {**REVIEW, "parking": 1},
                       {**REVIEW, "privacy": False}):
            with self.assertRaises(ValueError):
                m.apply(db, A, "quiet", 245_000, 1, 4, review)
        for zone, ceiling in (("both", 245_000), ("calls", 242_500), ("calls", float("nan"))):
            with self.assertRaises(ValueError):
                m.apply(db, A, zone, ceiling, 1, 4, REVIEW)
        for firm in (A, B, C):
            apply(db, firm)
        with self.assertRaises(ValueError):
            apply(db, A)
        self.assertEqual(m.dispatch(db, OP, 0), [1, 2])
        self.assertEqual(m.dispatch(db, OP, 2879), [])
        with self.assertRaises(ValueError):
            m.respond(db, A, 1, m.EXPIRY, True)
        self.assertEqual(m.dispatch(db, OP, m.EXPIRY), [3])
        self.assertEqual(m.respond(db, C, 3, 2881, False), "declined")
        with self.assertRaises(ValueError):
            m.confirm(db, OP, 3, 2882)

    def test_hold_expiry_and_reassignment(self):
        db = self.db
        x, y = apply(db, A, "calls"), apply(db, B, "calls")
        self.assertEqual(m.dispatch(db, OP, 0), [x])
        with self.assertRaises(ValueError):
            m.respond(db, B, x, 1, True)
        m.respond(db, A, x, 1, True)
        with self.assertRaises(ValueError):
            m.confirm(db, ALT, x, 2)
        with self.assertRaises(ValueError):
            m.confirm(db, OP, x, m.EXPIRY)
        self.assertEqual(m.dispatch(db, OP, m.EXPIRY), [y])

    def test_concurrent_acceptance(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"one.sqlite"
            db = rehearsal.database(path)
            try:
                m.create_site(db, OP, 1, 0)
                x = apply(db, A)
                m.dispatch(db, OP, 0)
                ready = threading.Barrier(2)

                def competing(_):
                    other = m.connect(path)
                    try:
                        ready.wait(timeout=8)
                        return m.respond(other, A, x, 10, True)
                    except ValueError:
                        return "conflict"
                    finally:
                        other.close()
                with concurrent.futures.ThreadPoolExecutor(2) as pool:
                    self.assertCountEqual(pool.map(competing, range(2)), ["held", "conflict"])
                m.confirm(db, OP, x, 11)
                with self.assertRaises(ValueError):
                    m.confirm(db, OP, x, 11)
                self.assertEqual(db.execute("SELECT count(*) FROM contract").fetchone()[0], 1)
            finally:
                db.close()

    def test_interval_departure_next_in_line(self):
        db = self.db
        self.fill()
        new = m.Actor(1, 4)
        x = apply(db, new, "calls", 3, 8)
        self.assertEqual(m.dispatch(db, OP, 3), [])
        with self.assertRaises(sqlite3.IntegrityError):
            db.execute("INSERT INTO contract VALUES(4,1,3,4,3,8)")
        m.depart(db, OP, 3, 3)
        rehearsal.admit(db, OP, {x: new}, 4)
        with self.assertRaises(PermissionError):
            m.active(db, C, 3)
        self.assertEqual(m.active(db, new, 3), x)
        self.assertEqual(m.active(db, C, 2), 3)

    def test_close_locks_and_retries(self):
        db = self.db
        self.fill()
        for month, version in ((2, 1), (1, 2)):
            with self.assertRaises(ValueError):
                ledger.close(db, OP, month, 11, version)
        original = ledger.close(db, OP, 1, 11)
        self.assertEqual(original, ledger.close(db, OP, 1, 11))
        self.assertEqual(original["total"], 727500)
        for month, marker in ((2, 11), (1, 21)):
            with self.assertRaises(ValueError):
                ledger.close(db, OP, month, marker)
        with self.assertRaises(ValueError):
            apply(db, m.Actor(1, 4))
        with self.assertRaises(PermissionError):
            ledger.close(db, A, 2, 22)
        ledger.close(db, OP, 2, 22)
        with self.assertRaises(ValueError):
            m.depart(db, OP, 1, 2)
        self.assertEqual(ledger.close(db, ALT, 1, 11)["total"], 0)
        self.assertEqual(reports.summary(db, ALT, 1)["due"], 0)

    def test_failed_close_atomic_and_restore(self):
        db = self.db
        self.fill()
        db.executescript("""CREATE TEMP TRIGGER fault BEFORE INSERT ON event WHEN NEW.contract=2
                             BEGIN SELECT RAISE(ABORT,'simulated interruption'); END;""")
        with self.assertRaises(sqlite3.IntegrityError):
            ledger.close(db, OP, 1, 1)
        self.assertEqual(m.config(db, 1)["closed"], 0)
        self.assertFalse(db.execute("SELECT 1 FROM closing").fetchone())
        self.assertFalse(db.execute("SELECT 1 FROM event").fetchone())
        db.execute("DROP TRIGGER fault")
        key = ledger.close(db, OP, 1, 1)["id"]
        ledger.post(db, OP, key, 1, 8, 120_000)
        recovered = rehearsal.database()
        self.addCleanup(recovered.close)
        db.backup(recovered)
        self.assertEqual(recovered.execute("PRAGMA integrity_check").fetchone()[0], "ok")
        self.assertEqual(recovered.execute("PRAGMA foreign_key_check").fetchall(), [])
        self.assertEqual(reports.summary(recovered, OP, 1), reports.summary(db, OP, 1))
        self.assertEqual(reports.summary(recovered, OP, 1)["due"], 607500)
        self.assertEqual(ledger.close(recovered, OP, 2, 2)["previous"], key)

    def test_reversal_overpay_and_scope(self):
        db = self.db
        self.fill()
        key = ledger.close(db, OP, 1, 1)["id"]
        self.assertEqual(reports.summary(db, OP, 1)["received"], 0)
        original = ledger.post(db, OP, key, 1, 8, 242_500)
        self.assertEqual(original, ledger.post(db, OP, key, 1, 8, 242_500))
        for marker in (8, 9):
            with self.assertRaises(ValueError):
                ledger.post(db, OP, key, 1, marker, 1)
        with self.assertRaises(PermissionError):
            ledger.post(db, ALT, key, 1, 11, 10)
        with self.assertRaises(ValueError):
            ledger.post(db, OP, key, 1, 11, 220_000, 1, "correction")
        replacement = ledger.post(db, OP, key, 1, 10, 220_000, original, "refund")
        self.assertEqual(replacement, ledger.post(db, OP, key, 1, 10, 220_000, original, "refund"))
        with self.assertRaises(ValueError):
            ledger.post(db, OP, key, 1, 12, 10, original, "refund")
        ledger.post(db, OP, key, 1, 11, 220_000, 1, "correction")
        self.assertEqual(reports.summary(db, OP, 1)["due"], 485_000)
        for actor in (B, m.Actor(2, 1), OP):
            with self.assertRaises(PermissionError):
                reports.statement(db, actor, 1, 1)
        self.assertEqual([x["amount"] for x in reports.statement(db, A, 1, 1)],
                         [242500, 242500, -242500, 220000, -242500, 220000])

    def test_booking_and_authority(self):
        db = self.db
        self.fill()
        a = booking.book(db, A, "printer", 2, 1, 0, 15)
        with self.assertRaises(sqlite3.IntegrityError):
            booking.book(db, B, "printer", 2, 1, 14, 20)
        with self.assertRaises(ValueError):
            m.depart(db, OP, 1, 2)
        b = booking.book(db, B, "printer", 2, 1, 15, 20)
        for firm, t in ((B, 3), (A, 15)):
            with self.assertRaises(PermissionError):
                booking.use(db, firm, a, 2, 1, t)
        booking.use(db, A, a, 2, 1, 10, True)
        with self.assertRaises(PermissionError):
            booking.use(db, A, a, 2, 1, 11)
        self.assertEqual(booking.use(db, B, b, 2, 1, 15), "authorized")
        with self.assertRaises(PermissionError):
            booking.book(db, A, "meeting", 6, 1, 0, 30)

    def test_consent_and_rotation(self):
        db = self.db
        self.fill()
        for consent in (None, 1, False):
            with self.assertRaises(PermissionError):
                leads.route(db, A, 1, consent, (2, 3))
        with self.assertRaises(PermissionError):
            leads.route(db, A, 1, True, (3,), 2)
        self.assertEqual(db.execute("SELECT count(*) FROM route").fetchone()[0], 0)
        self.assertEqual([leads.route(db, A, 1, True, (2, 3), name) for name in (None, 3, None, None)],
                         [2, 3, 3, 2])
        with self.assertRaises(PermissionError):
            leads.route(db, A, 6, True, (2,))

    def test_rehearsed_services(self):
        rows = rehearsal.sandbox()
        self.assertEqual([r["unit"] for r in rows], [242500, 242500, 242500, 245000, 242500])
        self.assertEqual(sum(r["due"] for r in rows), 242500)
        self.assertEqual(sum(r["original"]-r["billed"] for r in rows), 20000)
        self.assertEqual([x["action"] for x in rehearsal.screening()],
                         ["free_stop", "free_stop", "test_quote", "pending", "free_only"])
