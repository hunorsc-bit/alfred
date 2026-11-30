"""Indítás-ellenőrzés és adatbázis-védelem (W1.2, W1.9/S2).

- check_db: integritás-ellenőrzés; sérült DB → visszaállítás az utolsó (legfeljebb 7) épségben lévő mentésből.
- migrate: verziózott séma (`PRAGMA user_version`), mentéssel indul, sikertelen migrációnál visszagörget.
- port_free: foglalt port észlelése érthető hibával.
- A hibák „boot” eseményekként gyűlnek: a felület /api/boot-on mutatja, a Linuxos/Windowsos teszt ellenőrzi.
"""
import os
import shutil
import socket
import sqlite3
from datetime import datetime

from . import winport

SCHEMA_VERSION = 3


class MigrationError(Exception):
    pass


def check_db(path: str):
    """-> (ok, részlet). Hiányzó fájl: ok (új adatbázis jön létre)."""
    if not os.path.exists(path):
        return True, "új adatbázis"
    try:
        c = sqlite3.connect(path)
        try:
            r = c.execute("PRAGMA integrity_check").fetchone()
        finally:
            c.close()
        return (r and r[0] == "ok"), (r[0] if r else "üres válasz")
    except sqlite3.DatabaseError as e:
        return False, str(e)


def list_backups(directory: str) -> list:
    try:
        return sorted((f for f in os.listdir(directory) if f.startswith("alfred-") and f.endswith(".db")), reverse=True)
    except OSError:
        return []


def restore_latest(path: str, backup_dir: str, clock=datetime.now):
    """A sérült fájl félreteszése és az utolsó ép mentés visszamásolása. -> (visszaállított fájl neve | None)"""
    stamp = clock().strftime("%Y%m%d-%H%M%S")
    for name in list_backups(backup_dir):
        src = os.path.join(backup_dir, name)
        ok, _ = check_db(src)
        if not ok:
            continue
        port = winport.get_port()
        if os.path.exists(path):
            port.retry(lambda: os.replace(path, path + ".serult-" + stamp))
        for ext in ("-wal", "-shm"):
            if os.path.exists(path + ext):
                port.retry(lambda e=ext: os.replace(path + e, path + ".serult-" + stamp + e))
        shutil.copyfile(src, path)
        return name
    return None


def prepare(path: str, backup_dir: str, clock=datetime.now) -> list:
    """Indítás előtt: sérült DB észlelése és visszaállítása. -> [{level, code, text}]"""
    ev = []
    ok, why = check_db(path)
    if ok:
        return ev
    if not backup_dir:
        ev.append({"level": "fail", "code": "db_corrupt", "text": f"Az adatbázis sérült ({why}), és nincs mentés."})
        return ev
    name = restore_latest(path, backup_dir, clock)
    if name:
        ev.append({"level": "warn", "code": "db_restored",
                   "text": f"Az adatbázis sérült volt ({why}); visszaállítottam a(z) {name} mentésből. A sérült fájl megmaradt."})
    else:
        ev.append({"level": "fail", "code": "db_corrupt",
                   "text": f"Az adatbázis sérült ({why}), és nincs ép mentés a visszaállításhoz."})
    return ev


# verzió -> (leírás, fn(db)); minden lépés idempotens
def _m2(db):
    from .postbox import SCHEMA as PB
    db.executescript(PB)


def _m3(db):
    from .permissions import SCHEMA as PR
    db.executescript(PR)


MIGRATIONS = {2: ("postaláda és kimenő sor táblái", _m2),
              3: ("jogosultsági szabályok (W1.11, A40)", _m3)}


def migrate(store, backup_dir=None) -> list:
    """Az adatbázist SCHEMA_VERSION-re hozza. Hiba esetén visszagörget a migráció előtti mentésre. -> boot-események"""
    db = store.db
    cur = db.execute("PRAGMA user_version").fetchone()[0]
    ev = []
    if cur > SCHEMA_VERSION:
        raise MigrationError(f"az adatbázis újabb verziójú ({cur}), mint a program ({SCHEMA_VERSION}) – nem írom át")
    if cur == SCHEMA_VERSION:
        return ev
    backup = None
    if backup_dir and store.path != ":memory:":
        backup = store.backup(backup_dir)
    try:
        for v in range(max(cur, 1) + 1, SCHEMA_VERSION + 1):
            desc, fn = MIGRATIONS[v]
            fn(db)
            db.execute(f"PRAGMA user_version={v}")
            db.commit()
            ev.append({"level": "info", "code": "migrated", "text": f"séma {v}: {desc}"})
        if cur == 0 and SCHEMA_VERSION == 1:
            db.execute("PRAGMA user_version=1")
    except Exception as e:
        db.rollback()
        if backup:
            store.close()
            shutil.copyfile(backup, store.path)
        raise MigrationError(f"a migráció nem sikerült ({e}); az adatbázis a mentésről visszaállt" if backup
                             else f"a migráció nem sikerült ({e})")
    return ev


def port_free(host: str, port: int):
    """-> (True, '') | (False, magyarázat)"""
    s = socket.socket()
    try:
        s.bind((host, port))
        return True, ""
    except OSError as e:
        return False, f"a(z) {host}:{port} cím foglalt ({e}); lehet, hogy az Alfréd már fut egy másik ablakban"
    finally:
        s.close()
