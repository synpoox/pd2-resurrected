CREATE TABLE identity_profile (
    slot INTEGER PRIMARY KEY CHECK(slot=1),
    id TEXT NOT NULL UNIQUE CHECK(length(id)=36)
) STRICT;
CREATE TABLE identity_character (
    id TEXT PRIMARY KEY CHECK(length(id)=36),
    profile_id TEXT NOT NULL REFERENCES identity_profile(id),
    locator TEXT COLLATE NOCASE UNIQUE,
    current_revision INTEGER,
    file_key TEXT,
    CHECK((locator IS NULL OR current_revision IS NULL) OR file_key IS NOT NULL),
    FOREIGN KEY(id,current_revision) REFERENCES identity_revision(character_id,id)
) STRICT, WITHOUT ROWID;
CREATE TABLE identity_revision (
    id INTEGER PRIMARY KEY,
    character_id TEXT NOT NULL REFERENCES identity_character(id),
    d2s_sha BLOB NOT NULL CHECK(length(d2s_sha)=32),
    d2rl_sha BLOB NOT NULL CHECK(length(d2rl_sha)=32),
    d2s BLOB NOT NULL,
    d2rl BLOB NOT NULL,
    UNIQUE(character_id,id)
) STRICT;
CREATE TABLE identity_publish (
    slot INTEGER PRIMARY KEY CHECK(slot=1),
    character_id TEXT NOT NULL,
    revision INTEGER NOT NULL,
    source TEXT,
    destination TEXT NOT NULL,
    previous_d2s BLOB,
    previous_d2rl BLOB,
    FOREIGN KEY(character_id,revision) REFERENCES identity_revision(character_id,id)
) STRICT;
CREATE TABLE identity_displaced (
    revision INTEGER PRIMARY KEY REFERENCES identity_revision(id),
    d2s BLOB,
    d2rl BLOB
) STRICT;
