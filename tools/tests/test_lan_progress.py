import asyncio
from pathlib import Path
import sqlite3
import tempfile
import unittest
from uuid import UUID, uuid4

from test_player_identity import identity, pair, seed
import lan_admission as lan
import lan_progress as progress


class ProgressChecks(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        seed(self.root)
        for suffix, data in zip(identity.EXTENSIONS, pair(2)):
            (self.root / ("Test" + suffix)).write_bytes(data)
        with identity.database(self.root) as db:
            self.profile, self.character = identity.enroll(db, self.root, "Test")
            _, _, sha = identity.selected(db, self.root, self.character)
        self.claim = UUID(self.profile).bytes + UUID(self.character).bytes + sha
        self.session = uuid4().bytes

    def packet(self, amount, session=None):
        return progress.ROW.pack(session or self.session, progress.MONSTER_KILLS, amount)

    def rows(self):
        with identity.database(self.root) as db:
            return [tuple(row) for row in db.execute(
                "SELECT profile_id,character_id,amount,revision FROM lan_progress ORDER BY amount"
            )]

    def test_guest_replay_only_advances_a_session_and_never_reexports(self):
        for amount in (2, 2, 1, 3):
            self.assertTrue(progress.apply(self.root, self.claim, self.packet(amount)))
        self.assertTrue(progress.apply(self.root, self.claim, self.packet(1, uuid4().bytes)))
        self.assertEqual(self.rows(), [(self.profile, self.character, count, None) for count in (1, 3)])
        self.assertEqual(progress.snapshots(self.root, self.claim, 0), (0, b""))

    def test_combat_counter_snapshots_advance_independently_under_replay(self):
        for amount in (1, 3, 2):
            payload = b"".join(progress.ROW.pack(self.session, counter, amount)
                               for counter in progress.COMBAT_COUNTERS)
            self.assertTrue(progress.apply(self.root, self.claim, payload))
        with identity.database(self.root) as db:
            rows = db.execute("SELECT counter,amount FROM lan_progress ORDER BY counter").fetchall()
        self.assertEqual([tuple(row) for row in rows], [(counter, 3) for counter in progress.COMBAT_COUNTERS])

    def test_playtime_sums_distinct_sessions_without_counting_replayed_snapshots(self):
        other_session = uuid4().bytes
        for session, amount in ((self.session, 12), (other_session, 8), (self.session, 12), (self.session, 10)):
            packet = progress.ROW.pack(session, progress.PLAYTIME_SECONDS, amount)
            self.assertTrue(progress.apply(self.root, self.claim, packet))
        with identity.database(self.root) as db:
            total = db.execute("SELECT sum(amount) FROM lan_progress WHERE counter=?",
                               (progress.PLAYTIME_SECONDS,)).fetchone()[0]
        self.assertEqual(total, 20)
        self.assertEqual(progress.snapshots(self.root, self.claim, 0), (0, b""))

    def test_account_mode_follows_verified_save_and_survives_retirement(self):
        for suffix, data in zip(identity.EXTENSIONS, pair(9, hardcore=True)):
            (self.root / ("Hard" + suffix)).write_bytes(data)
        with identity.database(self.root) as db:
            _, hardcore = identity.enroll(db, self.root, "Hard")
            _, _, sha = identity.selected(db, self.root, hardcore)
        hard_claim = UUID(self.profile).bytes + UUID(hardcore).bytes + sha
        for claim, amount in ((self.claim, 3), (hard_claim, 12), (hard_claim, 12), (self.claim, 1)):
            self.assertTrue(progress.apply(self.root, claim, self.packet(amount)))
        with identity.database(self.root) as db:
            db.execute("UPDATE identity_character SET locator=NULL WHERE id=?", (hardcore,))
            rows = db.execute("SELECT mode,sum(amount) FROM progress_mode JOIN lan_progress "
                              "USING(profile_id,character_id) GROUP BY mode ORDER BY mode")
            self.assertEqual([tuple(row) for row in rows], [(1, 3), (2, 12)])
        self.assertFalse(progress.apply(self.root, hard_claim, self.packet(15)))

    def test_wrong_subject_stale_revision_and_partial_batches_do_not_write(self):
        for claim in (uuid4().bytes + self.claim[16:], self.claim[:16] + uuid4().bytes + self.claim[32:],
                      self.claim[:32] + bytes(32)):
            self.assertFalse(progress.apply(self.root, claim, self.packet(1)))
        for bad in (b"x", self.packet(0), self.packet(2**32), progress.ROW.pack(self.session, 255, 1)):
            with self.assertRaises(ValueError):
                progress.apply(self.root, self.claim, self.packet(1) + bad)
        self.assertEqual(self.rows(), [])

    def test_sql_failure_rolls_back_every_row(self):
        with identity.database(self.root) as db:
            db.execute("CREATE TRIGGER bad BEFORE INSERT ON lan_progress WHEN NEW.amount=2 "
                       "BEGIN SELECT RAISE(ABORT,'test'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            progress.apply(self.root, self.claim, self.packet(1) + self.packet(2, uuid4().bytes))
        self.assertEqual(self.rows(), [])

    def test_host_feed_only_exports_requested_guest_and_newer_commits(self):
        remote = uuid4()
        with identity.database(self.root) as db, identity.transaction(db):
            for index, subject, char, revision in (
                (1, remote, self.character, 1),
                (2, remote, str(uuid4()), 2),
                (3, UUID(self.profile), self.character, 3),
                (4, remote, self.character, None),
            ):
                session = self.session if index == 1 else uuid4().bytes
                if revision is not None:
                    db.execute("INSERT INTO lan_event VALUES(?,?,1,?)", (revision, session, index))
                db.execute("INSERT INTO lan_progress VALUES(?,?,?,1,?,?)",
                           (str(subject), char, session, index, revision))
        other_claim = remote.bytes + self.claim[16:]
        self.assertEqual(progress.snapshots(self.root, other_claim, 0), (1, self.packet(1)))
        self.assertEqual(progress.snapshots(self.root, other_claim, 1), (1, b""))
        self.assertEqual(progress.snapshots(self.root, self.claim, 0), (0, b""))

    def test_baseline_feed_skips_playtime_and_delivers_later_kills(self):
        remote = uuid4()
        subject = str(remote), self.character
        claim = remote.bytes + self.claim[16:]
        with identity.database(self.root) as db, identity.transaction(db):
            for revision, counter in ((1, progress.PLAYTIME_SECONDS), (2, progress.MONSTER_KILLS), (3, 2)):
                db.execute("INSERT INTO lan_event VALUES(?,?,?,?)", (revision, self.session, counter, 0))
                db.execute("INSERT INTO lan_progress VALUES(?,?,?,?,?,?)",
                           (*subject, self.session, counter, 1, revision))
        self.assertEqual(progress.snapshots(self.root, claim, 0, playtime=False), (2, self.packet(1)))
        cursor, batch = progress.snapshots(self.root, claim, 0, playtime=True)
        self.assertEqual(cursor, 2)
        self.assertEqual([row[1] for row in progress.ROW.iter_unpack(batch)],
                         [progress.PLAYTIME_SECONDS, progress.MONSTER_KILLS])

        cursor, batch = progress.snapshots(self.root, claim, 0, playtime=True, combat=True)
        self.assertEqual(cursor, 3)
        self.assertEqual([row[1] for row in progress.ROW.iter_unpack(batch)], [progress.PLAYTIME_SECONDS, progress.MONSTER_KILLS, 2])

    def test_progress_frames_are_consumed_by_proxy_and_never_forwarded_to_loader(self):
        class NativeWriter:
            data = b""

            def write(self, data):
                self.data += data

            async def drain(self):
                pass

        async def run():
            native = NativeWriter()
            reader = asyncio.StreamReader()
            packet = lan.CURSOR.pack(1) + self.packet(4)
            reader.feed_data(lan.RELAY_FRAME.pack(lan.PROGRESS_FRAME, len(packet)) + packet)
            reader.feed_data(lan.RELAY_FRAME.pack(lan.NATIVE_FRAME, 3) + b"abc")
            reader.feed_eof()
            upstream = NativeWriter()
            updates = asyncio.Queue(1)
            with self.assertRaises(asyncio.IncompleteReadError):
                await lan.receive_host_frames(reader, native, updates)
            self.assertEqual(native.data, b"abc")
            applying = asyncio.create_task(lan.apply_updates(updates, upstream, self.root, self.claim))
            try:
                for _ in range(100):
                    if upstream.data:
                        break
                    await asyncio.sleep(0.01)
                self.assertEqual(upstream.data, lan.RELAY_FRAME.pack(lan.ACK_FRAME, lan.CURSOR.size) + lan.CURSOR.pack(1))
            finally:
                applying.cancel()
                await asyncio.gather(applying, return_exceptions=True)

        asyncio.run(run())
        self.assertEqual(self.rows(), [(self.profile, self.character, 4, None)])
