# Player persistence

PD2 Resurrected creates a SQLite database named **pd2r-player.sqlite3** in the active mod's save directory under Windows Saved Games. The mod's savepath selects the profile. SQLite ships in core-rules.dll.

## Managed characters

Launch the mod once to initialize the database. Close the game before changing the catalog or publishing a save pair. Use Python 3.11 or later on Windows with **tools/player_identity.py**, passing the active save directory as the first argument.

| Command | Effect |
| --- | --- |
| **enroll NAME** | Verify both files of an existing Loader v6 save and assign a random character UUID under the directory's stable profile UUID. |
| **list** | Show profile UUID, character UUID, file basename and current revision. |
| **reconcile CHARACTER REVISION** | Verify and record the finished native save for an explicitly selected character after a game exits. Pass its currently confirmed revision to guard against concurrent updates. |
| **rename CHARACTER NEWNAME** | Move the confirmed pair to an unused basename in the same save directory and preserve the UUID. |
| **copy CHARACTER NEWNAME** | Publish the confirmed pair to an unused basename with a fresh UUID. Loader controls how the game's character picker and network admission interpret native names. |
| **restore CHARACTER [REVISION]** | Publish a confirmed pair owned by this character as a new revision. Without a revision, recover the latest confirmed pair. |
| **resume** | Finish a pending managed publication after an interruption. |
| **retire CHARACTER** | Free the locator while keeping identity history and town preferences. Enroll a replacement separately. |

A revision records the linked D2S and D2RL together. PD2R checks the extended save version, size and native checksum, the sidecar version and body hash, and its link to the complete D2S. Either member can be briefly ahead during native writes. A mismatch preserves the last confirmed revision and its recovery material. Managed publication records its intent and full pair in SQLite before touching the native paths. An unexpected change at either path stops recovery for operator inspection. Older revisions remain available. Restore preserves the current town choice and archives any displaced bytes.

The game resolves an enrolled local character from its native selection and the SHA-256 of the snapshot it actually parsed. Keep enrolled saves reconciled after native writes so the next launch can resolve their UUID. Unenrolled local saves continue to use their existing NTFS file keys. Enrollment copies an existing town preference only when the Windows file identity matches. A replacement file requires managed restore or a fresh enrollment.

## Authenticated direct TCP/IP

Authenticated admission is opt-in and currently qualified for D2R 3.4.95032 with Loader 1.4.0-beta, game stamp **0x69a774a9** and core stamp **0x6b0f6e5b**. The game and relay run under the same Windows user. Use a trusted LAN and a certificate provisioned for the host address or DNS name. Share the certificate over a trusted channel. Keep the private key and the separate **pd2r-lan-authority.sqlite3** database private.

1. The guest enrolls their selected character and runs **tools/lan_admission.py SAVE_DIR describe CHARACTER**. This prints their profile UUID, character UUID and verified D2S SHA-256.
2. Generate a random 32-byte profile key and exchange it with the host over a trusted channel. On the host run **tools/lan_admission.py SAVE_DIR enroll PROFILE** and enter the key at the hidden prompt. Run **authorize PROFILE CHARACTER SHA256** to admit that revision. Update the authorized digest after the guest reconciles a changed native save. Running **enroll** again rotates the credential. **revoke PROFILE** retires the credential and the relay closes existing streams when it observes the change.
3. Put a single pipe name such as **pd2r-lan-private** in **pd2r-lan-host.txt** alongside the active mod's modinfo.json on the host. Restart the game and check the core-rules log for authenticated admission. Create a LAN-only game on native TCP port 4000 with automatic port mapping disabled. Start **tools/lan_admission.py SAVE_DIR host --pipe pd2r-lan-private --bind HOST_ADDRESS --certificate HOST_CERT --private-key HOST_KEY**. The TLS relay defaults to port 42802.
4. On the guest run **tools/lan_admission.py SAVE_DIR guest CHARACTER --remote HOST_ADDRESS --tls-name HOST_CERT_NAME --certificate HOST_CERT** and enter the profile key at the hidden prompt. Set the guest Loader's game_port to the proxy's loopback port, 42801 by default, and direct-join 127.0.0.1 with the selected character. Restart the guest proxy when selecting a different character or revision.
5. In town enter **/set-home 0–5** and move the character within eight seconds. The native movement command lets the host correlate the SDK peer with the exact live client. The reply is sent after the host commits the UUID-scoped preference.

The relay authenticates a fresh TLS challenge against the host's grant for the profile, character and save digest. It reserves a local backend socket, gives its exact port to the process over a user-restricted named pipe and forwards the native stream. The game independently verifies the connecting process owns that socket and requires the matching single-use grant before SaveRead. The host attests the D2S stream. The guest checks its local D2RL pair during reconciliation and selection. Loader remains responsible for native admission, including its simultaneous duplicate-name rule, and for writing both save files.

The SDK opens the command channel after placement. The host rechecks the command sender against the previously bound native client and player. Missing bindings leave guest persistence unavailable. Unknown builds or missing hooks and SDK services leave the relay unavailable. When the shared SaveRead hook is available, a configured host refuses unverified guests even if its relay setup fails. Without that hook the native game owns admission and the relay has no grant pipe. Ordinary Loader sessions without the host configuration still use native guest admission and placement. The LAN credential store applies only to these direct sessions.

## SQLite recovery

Home choices use a bounded queue and a single writer. The database uses a PD2R application ID and schema version. Migration is transactional and backs up the pre-migration database. An unreadable, unrelated or newer database stays in place and persistence remains unavailable.

A clean exit after a committed home change refreshes **pd2r-player.sqlite3.backup**. Copy backups with all game and relay processes for that profile closed. To recover, move the database and any matching journal files aside and copy the backup to **pd2r-player.sqlite3**. Verify the restored identities, revisions and credential permissions before serving the profile again. Player database backups contain save snapshots. Restoring them leaves LAN revocations intact because the authorization database has its own file.
