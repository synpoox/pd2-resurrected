# Player persistence

PD2 Resurrected creates `pd2r-player.sqlite3` in the active mod's save directory under Windows Saved Games.
The mod's `savepath` selects the profile, including separate profiles for development slots. SQLite is built into
`core-rules.dll` from the pinned amalgamation. Players need no separate installation or configuration.

## Identity and lifecycle

The pinned Loader 1.4.0 SDK delivers `LocalPlayerReady` and `GameLeft` on the UI thread. Their session identity
and player IDs are useful for dropping old command replies. `CharacterCreated` runs before the first save for
new characters. The SDK exposes no stable save identity or pre-placement callback. Town selection therefore
still uses the existing image-checked, signature-resolved save-read hook. Chat dispatch finds the authoritative
game independently. [Pinned lifecycle API](https://github.com/D2RLoader/PluginSDK/blob/27491caea045acb3b1715ac13a95508c665163be/include/D2RLPlugin/lifecycle_events.h)

A local character's key uses the volume serial number, file ID and creation time read from its existing `.d2s`.
The filename locates the file. An in-place save or same-volume rename preserves the key. A copy gets a new
key, and deleting and recreating a character does too. Restoring over the original file preserves the key if
the restore preserves that file's identity. Restoring as a new file, moving across volumes or replacing the
file with a save editor can create a new key. An unsupported filesystem or missing file leaves town placement
to D2R and returns a save error for the command. The profile account independently owns its own row, which
does not depend on the presence of an individual save file. [Windows file identity](https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-file_id_info)

Loader 1.4.0-beta on Slot4 preserved file identity across Save and Exit on a level 99 Hell character. The
tested save had the v6 Loader marker. The save header and Loader sidecar do not provide a documented durable
character identifier. PD2R opens the save only to read filesystem metadata. Loader manages `.d2s` and
`.d2rl` throughout.

TCP/IP guests keep the existing home-on-this-host behavior. Guests use a host-scoped namespace keyed by
character name, separate from local saves. The host's local player loads first, then guests can join it. Two
guests with the same name on the same host share a preference. The existing command transport still relies
on guest unit claims. This namespace is suitable for the town preference only. A durable guest identity and
authoritative peer-to-character binding require Loader support.

## Transactions and recovery

Home choices, including clears, use a bounded FIFO and a single writer thread. A transaction creates the
account record if needed and updates the character record. Success chat arrives after commit. A full queue
or failed write results in the existing save error. Joining reads committed data using a read-only connection,
then checks the current difficulty's act progression before applying the preference. If reading fails, D2R
uses its usual town placement.

SQLite's rollback journal recovers interrupted transactions. The schema uses the PD2R application ID and
`user_version`. Migrations update both data and version in one transaction, with a backup of an existing
older schema before a migration. An unreadable, unrelated or newer database is left in place and storage
stays unavailable. An existing `.home` file is ignored.

The store writes a consistent `pd2r-player.sqlite3.backup` snapshot after a clean exit from a game with
committed changes. Copy the database with all game processes for the profile closed for manual backups.
To restore after corruption, close the game, move the database and any matching `-journal`, `-wal` or
`-shm` files to a separate folder, and copy the backup to `pd2r-player.sqlite3`. Keep the original files
until you verify the restore. A Loader-only save restore and a PD2R database restore are independent.
[SQLite online backup](https://www.sqlite.org/backup.html) · [SQLite atomic commit](https://www.sqlite.org/atomiccommit.html)

Gameplay passes account and character keys and works against the `PlayerStore` operations. A hosted
implementation can supply authenticated keys and its own store at this boundary.
