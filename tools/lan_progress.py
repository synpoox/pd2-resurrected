"""Exchange committed, unranked progress for the authenticated relay's selected character."""

import struct
from uuid import UUID

from player_identity import database, record_mode, save_mode, transaction


ROW = struct.Struct("<16sBQ")
MONSTER_KILLS = 1
PLAYTIME_SECONDS = 100
# IDs 1 through 18 are the persisted combat counters in player_store.h.
COMBAT_COUNTERS = range(MONSTER_KILLS, 19)
BATCH = 128
MAX_AMOUNT = (1 << 32) - 1


def subject(claim):
    return str(UUID(bytes=claim[:16])), str(UUID(bytes=claim[16:32]))


def snapshots(root, claim, after, *, playtime=True, combat=False):
    profile, character = subject(claim)
    with database(root, read_only=True) as db:
        rows = db.execute(
            "SELECT revision,session,counter,amount FROM lan_progress "
            "WHERE profile_id=? AND character_id=? AND revision>? AND (counter=? OR (? AND counter=?) OR (? AND counter BETWEEN ? AND ?)) "
            "AND NOT EXISTS(SELECT 1 FROM identity_profile WHERE id=?) "
            "ORDER BY revision LIMIT ?",
            (profile, character, after, MONSTER_KILLS, playtime, PLAYTIME_SECONDS, combat, COMBAT_COUNTERS.start, COMBAT_COUNTERS.stop - 1, profile, BATCH),
        ).fetchall()
    if not rows:
        return after, b""
    return rows[-1]["revision"], b"".join(ROW.pack(*tuple(row)[1:]) for row in rows)


def apply(root, claim, payload):
    if not payload or len(payload) % ROW.size or len(payload) > ROW.size * BATCH:
        raise ValueError("invalid LAN progress batch length")
    rows = list(ROW.iter_unpack(payload))
    if any(not any(session) or (counter not in COMBAT_COUNTERS and counter != PLAYTIME_SECONDS) or not 0 < amount <= MAX_AMOUNT
           for session, counter, amount in rows):
        raise ValueError("invalid LAN progress row")

    profile, character = subject(claim)
    with database(root) as db, transaction(db):
        # The TLS client already verified the save pair before opening the proxy.
        # Recheck the catalog in the write transaction in case it was changed since then.
        verified = db.execute(
            "SELECT substr(r.d2s,1,21) AS header FROM identity_character c JOIN identity_revision r ON r.id=c.current_revision "
            "WHERE c.profile_id=? AND c.id=? AND c.locator IS NOT NULL AND r.d2s_sha=? "
            "AND NOT EXISTS(SELECT 1 FROM identity_publish WHERE character_id=c.id)",
            (profile, character, claim[32:]),
        ).fetchone()
        if not verified:
            return False
        record_mode(db, profile, character, save_mode(verified["header"]))
        db.executemany(
            "INSERT INTO lan_progress VALUES(?,?,?,?,?,NULL) "
            "ON CONFLICT(profile_id,character_id,session,counter) DO UPDATE SET amount=excluded.amount "
            "WHERE lan_progress.revision IS NULL AND excluded.amount>lan_progress.amount",
            ((profile, character, session, counter, amount) for session, counter, amount in rows),
        )
    return True
