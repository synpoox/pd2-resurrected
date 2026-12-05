"""Authenticate PD2R direct TCP/IP connections and forward their native byte streams."""

import argparse
import asyncio
import ctypes
from contextlib import contextmanager, suppress
from getpass import getpass
import hmac
from pathlib import Path
import re
import secrets
import socket
import sqlite3
import ssl
import struct
import time
from uuid import UUID

import lan_progress
from player_identity import database, selected, transaction

LOOPBACK = "127.0.0.1"
TIMEOUT = 8
MAX_STREAMS = 16
DOMAIN = b"PD2R-LAN\x02"
COMBAT_ALPN = "pd2r-lan-combat-1"
PLAYTIME_ALPN = "pd2r-lan-playtime-1"
CHALLENGE_BYTES = 32
RELAY_FRAME = struct.Struct("<BI")
NATIVE_FRAME = 0
PROGRESS_FRAME = 1
ACK_FRAME = 2
CURSOR = struct.Struct("<Q")
MAX_NATIVE_FRAME = 65536
GRANT_BYTES = struct.Struct("<BH16s16s32s16s")
PIPE_PATTERN = r"pd2r-lan-[a-zA-Z0-9_-]{1,48}"


def uuid4_bytes(text):
    value = UUID(text)
    if value.version != 4 or str(value) != text:
        raise ValueError("expected a canonical random UUID")
    return value.bytes


def hex32(text):
    value = bytes.fromhex(text)
    if len(value) != 32:
        raise ValueError("expected 32 bytes encoded as hex")
    return value


def proof(key, nonce, claim):
    return hmac.digest(key, DOMAIN + nonce + claim, "sha256")


LAN_APP_ID = 0x50444C4E
LAN_SCHEMA = 1


@contextmanager
def authorization_db(root, initialize=False):
    # Restoring character and progression snapshots must never undo a revocation.
    path = root.resolve() / "pd2r-lan-authority.sqlite3"
    uri = path.as_uri() + ("?mode=rwc" if initialize else "?mode=rw")
    db = sqlite3.connect(uri, uri=True, isolation_level=None, timeout=2)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA synchronous=FULL")
        with transaction(db) if initialize else suppress():
            stamp = tuple(db.execute(f"PRAGMA {field}").fetchone()[0] for field in ("application_id", "user_version"))
            if stamp == (0, 0) and initialize and not db.execute("SELECT 1 FROM sqlite_schema LIMIT 1").fetchone():
                db.execute(
                    "CREATE TABLE lan_credential(profile_id TEXT PRIMARY KEY, revision INTEGER NOT NULL CHECK(revision>0), "
                    "secret BLOB CHECK(secret IS NULL OR length(secret)=32)) STRICT, WITHOUT ROWID"
                )
                db.execute(
                    "CREATE TABLE lan_character(profile_id TEXT NOT NULL REFERENCES lan_credential(profile_id), "
                    "id TEXT NOT NULL, d2s_sha BLOB NOT NULL CHECK(length(d2s_sha)=32), "
                    "PRIMARY KEY(profile_id,id)) STRICT, WITHOUT ROWID"
                )
                db.execute(f"PRAGMA application_id={LAN_APP_ID}")
                db.execute(f"PRAGMA user_version={LAN_SCHEMA}")
            elif stamp != (LAN_APP_ID, LAN_SCHEMA):
                raise ValueError("unrecognized LAN authorization database")
        yield db
    finally:
        db.close()



def credential(root, profile, key):
    uuid4_bytes(profile)
    with authorization_db(root, initialize=True) as db, transaction(db):
        db.execute(
            "INSERT INTO lan_credential VALUES(?,1,?) ON CONFLICT(profile_id) DO UPDATE "
            "SET revision=revision+1,secret=excluded.secret", (profile, key)
        )


def authorize(root, profile, character, sha):
    uuid4_bytes(profile)
    uuid4_bytes(character)
    with authorization_db(root) as db, transaction(db):
        db.execute(
            "INSERT INTO lan_character VALUES(?,?,?) ON CONFLICT(profile_id,id) DO UPDATE SET d2s_sha=excluded.d2s_sha",
            (profile, character, sha),
        )


def enrollment(root, claim):
    owner = str(UUID(bytes=claim[:16]))
    character = str(UUID(bytes=claim[16:32]))
    with authorization_db(root) as db:
        row = db.execute(
            "SELECT a.secret,a.revision,c.d2s_sha FROM lan_credential a JOIN lan_character c "
            "ON a.profile_id=c.profile_id WHERE a.profile_id=? AND c.id=? AND a.secret IS NOT NULL",
            (owner, character),
        ).fetchone()
        if row and hmac.compare_digest(row["d2s_sha"], claim[32:]):
            return row["secret"], row["revision"]
    return None


def ipc(pipe, operation, port, claim, token):
    path = fr"\\.\pipe\{pipe}"
    deadline = time.monotonic() + 2
    while True:
        try:
            channel = open(path, "r+b", buffering=0)
            break
        except OSError:
            if time.monotonic() >= deadline:
                raise
            if not ctypes.windll.kernel32.WaitNamedPipeW(path, 100):
                time.sleep(0.02)
    with channel:
        frame = GRANT_BYTES.pack(operation, port, claim[:16], claim[16:32], claim[32:], token)
        if channel.write(frame) != len(frame):
            raise OSError("incomplete local admission handoff")
        verdict = channel.read(1)
        if operation == 3 and verdict == b"\x00":
            return False
        if verdict != b"\x01":
            raise OSError("game refused the local admission handoff")
        return True


async def read(reader, size):
    return await asyncio.wait_for(reader.readexactly(size), TIMEOUT)


async def write_frame(writer, kind, payload):
    writer.write(RELAY_FRAME.pack(kind, len(payload)) + payload)
    await asyncio.wait_for(writer.drain(), TIMEOUT)


async def forward_native_frames(reader, writer):
    while chunk := await reader.read(MAX_NATIVE_FRAME):
        await write_frame(writer, NATIVE_FRAME, chunk)


async def receive_host_frames(reader, writer, updates):
    while True:
        header = await reader.readexactly(RELAY_FRAME.size)
        kind, size = RELAY_FRAME.unpack(header)
        if kind == NATIVE_FRAME and 0 < size <= MAX_NATIVE_FRAME:
            writer.write(await read(reader, size))
            await asyncio.wait_for(writer.drain(), TIMEOUT)
        elif kind == PROGRESS_FRAME and CURSOR.size < size <= CURSOR.size + lan_progress.ROW.size * lan_progress.BATCH:
            payload = await read(reader, size)
            if not updates.full():
                updates.put_nowait(payload)
        else:
            raise ValueError("invalid LAN relay frame")


async def receive_guest_frames(reader, writer, receipt):
    while True:
        header = await reader.readexactly(RELAY_FRAME.size)
        kind, size = RELAY_FRAME.unpack(header)
        if kind == NATIVE_FRAME and 0 < size <= MAX_NATIVE_FRAME:
            writer.write(await read(reader, size))
            await asyncio.wait_for(writer.drain(), TIMEOUT)
        elif kind == ACK_FRAME and size == CURSOR.size:
            receipt.acknowledge(CURSOR.unpack(await read(reader, size))[0])
        else:
            raise ValueError("invalid LAN relay frame")


class Receipt:
    def __init__(self):
        self.expected = 0
        self.committed = asyncio.Event()

    def acknowledge(self, revision):
        if revision and revision == self.expected:
            self.committed.set()


async def apply_updates(updates, upstream, root, claim):
    last_commit = 0
    while True:
        frame = await updates.get()
        revision = CURSOR.unpack_from(frame)[0]
        if not revision:
            continue
        if revision > last_commit:
            try:
                if not await asyncio.to_thread(lan_progress.apply, root, claim, frame[CURSOR.size:]):
                    continue
            except (sqlite3.Error, ValueError):
                # The host resends the same batch when it receives no commit receipt.
                continue
            last_commit = revision
        await write_frame(upstream, ACK_FRAME, frame[:CURSOR.size])


async def bridge(*directions):
    tasks = [asyncio.create_task(direction) for direction in directions]
    try:
        done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in done:
            task.result()
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


async def close(writer):
    writer.close()
    with suppress(OSError, TimeoutError):
        await asyncio.wait_for(writer.wait_closed(), 2)


class Host:
    def __init__(self, root, pipe, game_port):
        self.root = root
        self.pipe = pipe
        self.game_port = game_port
        self.active = 0

    async def watch(self, claim, expected):
        while True:
            await asyncio.sleep(1)
            try:
                if await asyncio.to_thread(enrollment, self.root, claim) != expected:
                    return
            except (OSError, sqlite3.Error, ValueError):
                return

    async def sync_progress(self, writer, port, claim, token, receipt):
        tls_connection = writer.get_extra_info("ssl_object")
        protocol = tls_connection.selected_alpn_protocol() if tls_connection else None
        playtime = protocol in (PLAYTIME_ALPN, COMBAT_ALPN)
        combat = protocol == COMBAT_ALPN
        after = 0
        while True:
            await asyncio.sleep(1)
            try:
                if not await asyncio.to_thread(ipc, self.pipe, 3, port, claim, token):
                    continue
                revision, payload = await asyncio.to_thread(lan_progress.snapshots, self.root, claim, after, playtime=playtime, combat=combat)
            except (OSError, sqlite3.Error, ValueError):
                continue
            if payload:
                receipt.expected = revision
                receipt.committed.clear()
                await write_frame(writer, PROGRESS_FRAME, CURSOR.pack(revision) + payload)
                try:
                    await asyncio.wait_for(receipt.committed.wait(), TIMEOUT)
                except TimeoutError:
                    continue
                after = revision

    async def accept(self, reader, writer):
        if self.active >= MAX_STREAMS:
            await close(writer)
            return
        self.active += 1
        try:
            await self.authenticate(reader, writer)
        except (OSError, EOFError, ValueError, sqlite3.Error) as error:
            print(f"LAN session ended ({type(error).__name__})", flush=True)
        finally:
            self.active -= 1
            await close(writer)

    async def authenticate(self, reader, writer):
        nonce = secrets.token_bytes(CHALLENGE_BYTES)
        writer.write(nonce)
        await asyncio.wait_for(writer.drain(), TIMEOUT)
        request = await read(reader, 96)
        claim, supplied = request[:64], request[64:]
        enrolled = await asyncio.to_thread(enrollment, self.root, claim)
        key = enrolled[0] if enrolled else bytes(32)
        valid = hmac.compare_digest(proof(key, nonce, claim), supplied)
        if enrolled is None or not valid:
            writer.write(b"\x00")
            await asyncio.wait_for(writer.drain(), TIMEOUT)
            return
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as backend:
            if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                backend.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            backend.bind((LOOPBACK, 0))
            port = backend.getsockname()[1]
            token = secrets.token_bytes(16)
            await asyncio.to_thread(ipc, self.pipe, 1, port, claim, token)
            try:
                if await asyncio.to_thread(enrollment, self.root, claim) != enrolled:
                    return
                backend.setblocking(False)
                loop = asyncio.get_running_loop()
                await asyncio.wait_for(loop.sock_connect(backend, (LOOPBACK, self.game_port)), TIMEOUT)
                native = await asyncio.open_connection(sock=backend)
                try:
                    writer.write(b"\x01")
                    await asyncio.wait_for(writer.drain(), TIMEOUT)
                    receipt = Receipt()
                    await bridge(receive_guest_frames(reader, native[1], receipt), forward_native_frames(native[0], writer),
                                 self.watch(claim, enrolled), self.sync_progress(writer, port, claim, token, receipt))
                finally:
                    await close(native[1])
            finally:
                with suppress(OSError):
                    await asyncio.to_thread(ipc, self.pipe, 2, port, claim, token)


def selected_claim(root, character):
    with database(root) as db, transaction(db):
        owner, character, sha = selected(db, root, character)
    return uuid4_bytes(owner) + uuid4_bytes(character) + sha


def guest_handler(context, remote, tls_port, tls_name, root, character, key):
    active = False

    async def accept(reader, writer):
        nonlocal active
        if active:
            await close(writer)
            return
        active = True
        try:
            claim = await asyncio.to_thread(selected_claim, root, character)
            secure = await asyncio.wait_for(
                asyncio.open_connection(remote, tls_port, ssl=context, server_hostname=tls_name), TIMEOUT
            )
            try:
                nonce = await read(secure[0], CHALLENGE_BYTES)
                secure[1].write(claim + proof(key, nonce, claim))
                await asyncio.wait_for(secure[1].drain(), TIMEOUT)
                if await read(secure[0], 1) != b"\x01":
                    raise ValueError("LAN authentication rejected")
                updates = asyncio.Queue(maxsize=1)
                await bridge(forward_native_frames(reader, secure[1]), receive_host_frames(secure[0], writer, updates),
                             apply_updates(updates, secure[1], root, claim))
            finally:
                await close(secure[1])
        except (OSError, EOFError, ValueError, sqlite3.Error) as error:
            print(f"LAN proxy ended ({type(error).__name__})", flush=True)
        finally:
            active = False
            await close(writer)

    return accept


def tls(server, certificate, private_key=None):
    if server:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(certificate, private_key)
    else:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.load_verify_locations(cafile=certificate)
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    context.set_alpn_protocols([COMBAT_ALPN, PLAYTIME_ALPN])
    return context


async def serve(handler, bind, port, context=None):
    kwargs = {"ssl": context, "ssl_handshake_timeout": TIMEOUT} if context else {}
    async with await asyncio.start_server(handler, bind, port, family=socket.AF_INET, backlog=16, **kwargs) as server:
        print(f"LAN relay listening on {bind}:{port}", flush=True)
        await server.serve_forever()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("save_directory", type=Path)
    sub = parser.add_subparsers(dest="action", required=True)
    for action in ("enroll", "revoke", "authorize"):
        command = sub.add_parser(action)
        command.add_argument("profile")
        if action == "authorize":
            command.add_argument("character")
            command.add_argument("sha256")
    sub.add_parser("describe").add_argument("character")
    host = sub.add_parser("host")
    host.add_argument("--pipe", required=True)
    host.add_argument("--bind", default=LOOPBACK)
    host.add_argument("--port", type=int, default=42802)
    host.add_argument("--certificate", required=True)
    host.add_argument("--private-key", required=True)
    guest = sub.add_parser("guest")
    guest.add_argument("character")
    guest.add_argument("--remote", required=True)
    guest.add_argument("--port", type=int, default=42802)
    guest.add_argument("--local-port", type=int, default=42801)
    guest.add_argument("--tls-name", required=True)
    guest.add_argument("--certificate", required=True)
    args = parser.parse_args()
    root = args.save_directory.resolve()
    try:
        match args.action:
            case "enroll":
                credential(root, args.profile, hex32(getpass("Profile key: ")))
            case "revoke":
                credential(root, args.profile, None)
            case "authorize":
                authorize(root, args.profile, args.character, hex32(args.sha256))
            case "describe" | "guest":
                with database(root) as db, transaction(db):
                    owner, character, sha = selected(db, root, args.character)
                if args.action == "describe":
                    print(owner, character, sha.hex())
                    return
                handler = guest_handler(tls(False, args.certificate), args.remote, args.port, args.tls_name,
                                        root, character, hex32(getpass("Profile key: ")))
                asyncio.run(serve(handler, LOOPBACK, args.local_port))
            case "host":
                if not re.fullmatch(PIPE_PATTERN, args.pipe):
                    raise ValueError("invalid game pipe name")
                with authorization_db(root):
                    pass
                adapter = Host(root, args.pipe, 4000)
                asyncio.run(serve(adapter.accept, args.bind, args.port, tls(True, args.certificate, args.private_key)))
    except KeyboardInterrupt:
        return
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
