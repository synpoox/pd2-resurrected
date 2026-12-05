-- Mode belongs to the durable progress identity, so retiring the save retains its totals.
CREATE TABLE progress_mode (
    profile_id TEXT NOT NULL,
    character_id TEXT NOT NULL,
    mode INTEGER NOT NULL CHECK(mode IN (1,2)),
    PRIMARY KEY(profile_id,character_id)
) STRICT, WITHOUT ROWID;

-- A verified Loader v6 D2S stores the hardcore flag in bit 2 of byte 0x14.
-- The low nibble is hex digit 2. Recover retired managed characters too.
INSERT INTO progress_mode
SELECT c.profile_id,c.id,
       CASE WHEN substr(hex(substr(r.d2s,21,1)),2,1) IN ('4','5','6','7','C','D','E','F') THEN 2 ELSE 1 END
FROM identity_character c JOIN identity_revision r ON r.id=c.current_revision
WHERE length(r.d2s)>=21 AND substr(r.d2s,1,8)=X'55AA55AA06005244';
