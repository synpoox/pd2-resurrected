-- Revision orders committed host updates. Replicas have no revision and are never re-exported.
CREATE TABLE lan_event (
    revision INTEGER PRIMARY KEY,
    session BLOB NOT NULL CHECK(length(session)=16),
    counter INTEGER NOT NULL CHECK(counter BETWEEN 1 AND 255),
    event INTEGER NOT NULL CHECK(event>=0),
    UNIQUE(session,counter,event)
) STRICT;
CREATE TABLE lan_progress (
    profile_id TEXT NOT NULL CHECK(length(profile_id)=36),
    character_id TEXT NOT NULL CHECK(length(character_id)=36),
    session BLOB NOT NULL CHECK(length(session)=16),
    counter INTEGER NOT NULL CHECK(counter BETWEEN 1 AND 255),
    amount INTEGER NOT NULL CHECK(amount BETWEEN 1 AND 4294967295),
    revision INTEGER REFERENCES lan_event(revision),
    PRIMARY KEY(profile_id,character_id,session,counter)
) STRICT, WITHOUT ROWID;
CREATE INDEX lan_progress_feed ON lan_progress(profile_id,character_id,revision) WHERE revision IS NOT NULL;
