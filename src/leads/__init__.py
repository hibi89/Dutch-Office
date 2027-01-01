"""DO-08. Synthetic routing exercise only. No referrals, content, contact data or payments."""
from src.matching import active, atomic, integer


def install(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS route(
      id INTEGER PRIMARY KEY, site INTEGER NOT NULL, month INTEGER NOT NULL,
      requester INTEGER NOT NULL, recipient INTEGER NOT NULL, selected INTEGER NOT NULL,
      consent INTEGER NOT NULL CHECK(consent=1));
    """)


def route(db, actor, month, consent, permitted, designated=None):
    # permitted is the intersection of opt-in providers and recipients named in the consent.
    if consent is not True or not permitted:
        raise PermissionError("explicit and scoped consent required")
    allowed = {integer(f) for f in permitted}
    if designated is not None:
        integer(designated)
    with atomic(db):
        active(db, actor, month)
        valid = [r["firm"] for r in db.execute("""SELECT firm FROM contract
               WHERE site=? AND first<=? AND ?<last AND firm<>? ORDER BY firm""",
              (actor.site, month, month, actor.firm)) if r["firm"] in allowed]
        if not valid or designated is not None and designated not in valid:
            raise PermissionError("recipient unavailable")
        if designated is not None:
            target = designated
        else:
            last = db.execute("""SELECT recipient FROM route WHERE site=? AND selected=0
                            ORDER BY id DESC LIMIT 1""", (actor.site,)).fetchone()
            target = next((f for f in valid if not last or f > last[0]), valid[0])
        db.execute("INSERT INTO route(site,month,requester,recipient,selected,consent) VALUES(?,?,?,?,?,1)",
                   (actor.site, month, actor.firm, target, int(designated is not None)))
        return target
