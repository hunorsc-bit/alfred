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

SCHEMA_VERSION = 11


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


def _m4(db):
    from .clients import SCHEMA as CL
    db.executescript(CL)


def _m5(db):
    from .finance import SCHEMA as FI
    db.executescript(FI)


def _m6(db):
    from .filesort import SCHEMA as FS
    db.executescript(FS)


def _m7(db):
    from .flows import SCHEMA as FL
    db.executescript(FL)


def _m8(db):
    from .planner import ensure_schema
    ensure_schema(db)


def _m9(db):
    from .integrations import SCHEMA as IG
    db.executescript(IG)


def _m10(db):
    from .lifestyle import SCHEMA as LS
    db.executescript(LS)


def _m11(db):
    from .fury import SCHEMA as FU
    db.executescript(FU)


MIGRATIONS = {2: ("postaláda és kimenő sor táblái", _m2),
              3: ("jogosultsági szabályok (W1.11, A40)", _m3),
              4: ("ügyfelek, árlista, ajánlatok (W3B.4)", _m4),
              5: ("kiadások és számlák (W3B.6)", _m5),
              6: ("fájlrendezési szabályok és napló (W3B.7)", _m6),
              7: ("láncfuttatások (W3B.12)", _m7),
              8: ("tervező-blokkok és esemény-végpont (3.3, A29)", _m8),
              9: ("integrációk: beállítás, külső naptár és feladatok, kimenő sor (W5.9)", _m9),
              10: ("szokások, napló, hangulat (7.0-A6)", _m10),
              11: ("kapcsolatok (Fury, 7.0-B3)", _m11)}


def _table_counts(db) -> dict:
    names = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
    return {n: db.execute(f'SELECT COUNT(*) FROM "{n}"').fetchone()[0] for n in names}


def _premigration_backup(store, backup_dir: str, cur: int, clock=datetime.now) -> str:
    """Külön, nem forgó mentés a migráció előtt (W2.5): alfred-migracio-v<régi>-<idő>.db, ellenőrzött épséggel."""
    os.makedirs(backup_dir, exist_ok=True)
    dest = os.path.join(backup_dir, f"alfred-migracio-v{cur}-{clock().strftime('%Y%m%d-%H%M%S')}.db")
    dst = sqlite3.connect(dest)
    try:
        with dst:
            store.db.backup(dst)
    finally:
        dst.close()
    ok, why = check_db(dest)
    if not ok:
        try:
            os.remove(dest)
        except OSError:
            pass
        raise MigrationError(f"a migráció előtti mentés nem ép ({why}) – a migrációt el sem kezdtem, az adatbázis változatlan")
    return dest


def _restore(store, backup: str):
    """Visszaállítás a migráció előtti mentésből: a kapcsolat zárása, a -wal/-shm törlése (különben a régi napló
    ráíródna a visszamásolt fájlra), majd visszamásolás."""
    try:
        store.db.close()
    except Exception:
        pass
    for ext in ("-wal", "-shm"):
        try:
            os.remove(store.path + ext)
        except OSError:
            pass
    winport.get_port().retry(lambda: shutil.copyfile(backup, store.path))


def migrate(store, backup_dir=None, clock=datetime.now) -> list:
    """Az adatbázist SCHEMA_VERSION-re hozza (W2.5).

    1. ellenőrzött, külön mentés a migráció előtt (alfred-migracio-v<régi>-….db, a forgó mentések nem törlik);
    2. a lépések verziónként, egyenként véglegesítve;
    3. utóellenőrzés: integritás, egyik tábla sorszáma sem csökkenhet, a napló hash-lánca ép marad (ha előtte ép volt);
    4. bármely hibánál visszagörgetés a mentésből. -> boot-események
    """
    db = store.db
    cur = db.execute("PRAGMA user_version").fetchone()[0]
    ev = []
    if cur > SCHEMA_VERSION:
        raise MigrationError(f"az adatbázis újabb verziójú ({cur}), mint a program ({SCHEMA_VERSION}) – nem írom át")
    if cur == SCHEMA_VERSION:
        return ev
    before = _table_counts(db)
    chain_ok = None
    if "audit" in before:
        try:
            chain_ok = store.audit_verify()[0]
        except Exception:
            chain_ok = None
    backup = None
    if backup_dir and store.path != ":memory:":
        backup = _premigration_backup(store, backup_dir, cur, clock)
    try:
        for v in range(max(cur, 1) + 1, SCHEMA_VERSION + 1):
            desc, fn = MIGRATIONS[v]
            fn(db)
            db.execute(f"PRAGMA user_version={v}")
            db.commit()
            ev.append({"level": "info", "code": "migrated", "text": f"séma {v}: {desc}"})
        if cur == 0 and SCHEMA_VERSION == 1:
            db.execute("PRAGMA user_version=1")
        # utóellenőrzés
        r = db.execute("PRAGMA integrity_check").fetchone()
        if not r or r[0] != "ok":
            raise MigrationError(f"az integritás-ellenőrzés a migráció után hibát jelzett ({r[0] if r else '?'})")
        after = _table_counts(db)
        lost = {t: (n, after.get(t, 0)) for t, n in before.items() if after.get(t, 0) < n}
        if lost:
            raise MigrationError("adatvesztés lenne: " + ", ".join(f"{t} {a}→{b}" for t, (a, b) in lost.items()))
        if chain_ok and not store.audit_verify()[0]:
            raise MigrationError("a napló hash-lánca a migráció után nem ép")
        rows = sum(before.values())
        ev.append({"level": "info", "code": "migration_verified",
                   "text": f"migráció ellenőrizve: {len(before)} tábla, {rows} sor megvan" +
                           (f"; mentés: {os.path.basename(backup)}" if backup else "")})
        try:
            store.audit("migration", {"from": cur, "to": SCHEMA_VERSION, "tables": len(before), "rows": rows,
                                      "backup": os.path.basename(backup) if backup else None}, "boot")
        except Exception:
            pass
    except Exception as e:
        try:
            db.rollback()
        except Exception:
            pass
        if backup:
            _restore(store, backup)
        raise MigrationError(f"a migráció nem sikerült ({e}); az adatbázis a mentésről visszaállt ({os.path.basename(backup)})"
                             if backup else f"a migráció nem sikerült ({e})")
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
