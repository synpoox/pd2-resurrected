-- Keep the v3 ledger and extend its totals to NTFS-backed offline identities.
DROP INDEX lan_progress_feed;
ALTER TABLE lan_progress RENAME TO lan_progress_v3;
CREATE TABLE lan_progress (
    profile_id TEXT NOT NULL CHECK(profile_id='local' OR length(profile_id)=36),
    character_id TEXT NOT NULL CHECK(length(character_id) BETWEEN 1 AND 79),
    session BLOB NOT NULL CHECK(length(session)=16),
    counter INTEGER NOT NULL CHECK(counter BETWEEN 1 AND 255),
    amount INTEGER NOT NULL CHECK(amount BETWEEN 1 AND 4294967295),
    revision INTEGER REFERENCES lan_event(revision),
    PRIMARY KEY(profile_id,character_id,session,counter)
) STRICT, WITHOUT ROWID;
INSERT INTO lan_progress SELECT * FROM lan_progress_v3;
DROP TABLE lan_progress_v3;
CREATE INDEX lan_progress_feed ON lan_progress(profile_id,character_id,revision) WHERE revision IS NOT NULL;

CREATE TABLE character_time (
    account_id TEXT NOT NULL,
    character_id TEXT NOT NULL,
    created_unix_seconds INTEGER NOT NULL CHECK(created_unix_seconds>=0),
    PRIMARY KEY(account_id,character_id)
) STRICT, WITHOUT ROWID;
