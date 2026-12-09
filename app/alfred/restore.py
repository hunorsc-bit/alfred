"""5.0 pendrive-os telepítés/visszaállítás (W4.4): titkosított pendrive-mentés (.amb) visszatöltése – akár új gépre.

Használat (a menu.cmd → R pont hívja, a futó Alfrédet előbb mentéssel leállítja):
    python -m alfred.restore <E:\\AlfredMentes\\alfred-....amb>
A jelszót a konzol kéri (nem látszik, nem kerül naplóba).

Lépések: visszafejtés ideiglenes fájlba → SQLite épség (integrity_check) → kötelező táblák → a napló hash-lánca →
a mostani adatbázis félre (backup/alfred-visszaallitas-elott-*.db) → csere. Ha a mentés mellett ott a mezőtitkosítás
kulcsfájlja (.key.amb) és ezen a gépen még nincs kulcs, az is visszakerül; új gépen utána a helyreállítási kóddal
kell feloldani (`python -m alfred --helyreallitas KÓD`), mert a DPAPI-rész gépenként más.
Futó Alfréd mellett nem fut (a 8787-es port foglalt → leáll).
"""
import os
import shutil
import socket
import sqlite3
import sys
import tempfile
from datetime import datetime

from .ultron import UltronError, decrypt_backup

REQUIRED = ("settings", "tasks", "audit", "traces")


class RestoreError(Exception):
    pass


def alfred_running(port: int = 8787) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.5):
            return True
    except OSError:
        return False


def check_db(path: str) -> dict:
    try:
        con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    except sqlite3.Error as e:
        raise RestoreError(f"nem nyitható meg: {e}")
    try:
        try:
            ok = con.execute("PRAGMA integrity_check").fetchone()[0]
        except sqlite3.DatabaseError:
            raise RestoreError("a mentés nem SQLite-adatbázis")
        if ok != "ok":
            raise RestoreError("az adatbázis sérült (integrity_check)")
        tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        miss = [t for t in REQUIRED if t not in tables]
        if miss:
            raise RestoreError("nem Alfréd-adatbázis (hiányzó táblák: " + ", ".join(miss) + ")")
        n_tasks = con.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
        n_audit = con.execute("SELECT COUNT(*) FROM audit").fetchone()[0]
    finally:
        con.close()
    from .store import Store
    st = Store(path)
    try:
        chain_ok, bad = st.audit_verify()
    finally:
        try:
            st.db.close()
        except Exception:
            pass
    if not chain_ok:
        raise RestoreError(f"a napló hash-lánca megszakad (#{bad}) – a mentést módosították vagy sérült")
    return {"tasks": n_tasks, "audit": n_audit}


def restore(amb: str, password: str, data_dir: str, home_dir: str, clock=datetime.now) -> dict:
    if not os.path.isfile(amb) or not amb.lower().endswith(".amb"):
        raise RestoreError("adj meg egy .amb mentésfájlt")
    tmp = tempfile.mkdtemp(prefix="alfred-vissza-")
    try:
        plain = os.path.join(tmp, "alfred.db")
        try:
            decrypt_backup(amb, plain, password)
        except UltronError as e:
            raise RestoreError(str(e))
        info = check_db(plain)
        os.makedirs(data_dir, exist_ok=True)
        target = os.path.join(data_dir, "alfred.db")
        saved = ""
        if os.path.exists(target):
            bdir = os.path.join(data_dir, "backup")
            os.makedirs(bdir, exist_ok=True)
            saved = os.path.join(bdir, "alfred-visszaallitas-elott-" + clock().strftime("%Y%m%d-%H%M%S") + ".db")
            src = sqlite3.connect(target)
            dst = sqlite3.connect(saved)
            with dst:
                src.backup(dst)
            src.close()
            dst.close()
        for ext in ("-wal", "-shm"):
            try:
                os.remove(target + ext)
            except OSError:
                pass
        shutil.copyfile(plain, target + ".uj")
        os.replace(target + ".uj", target)
        key_note = ""
        key_amb = amb[:-4] + ".key.amb"
        if os.path.isfile(key_amb):
            kdst = os.path.join(home_dir, "data.key")
            os.makedirs(home_dir, exist_ok=True)
            if os.path.exists(kdst):
                decrypt_backup(key_amb, kdst + ".mentesbol", password)
                key_note = ("Ezen a gépen már van kulcsfájl; a mentésbeli data.key.mentesbol néven került mellé – "
                            "ha a titkosított mezők nem olvashatók, cseréld ki és oldd fel a helyreállítási kóddal.")
            else:
                decrypt_backup(key_amb, kdst, password)
                key_note = ("A mezőtitkosítás kulcsfájlja visszakerült. Új gépen oldd fel a helyreállítási kóddal: "
                            "python -m alfred --helyreallitas KÓD")
        return {"tasks": info["tasks"], "audit": info["audit"], "saved": saved, "key": key_note, "target": target}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None) -> int:
    import getpass
    from .terminal import data_dir, home_dir
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) != 1:
        print("Használat: python -m alfred.restore <mentés.amb>")
        return 2
    if alfred_running():
        print("Az Alfréd fut (a 8787-es port foglalt). Előbb állítsd le (tálca → Kilépés, vagy menu.cmd → R).")
        return 3
    pw = getpass.getpass("A pendrive-mentés jelszava: ")
    try:
        r = restore(argv[0], pw, data_dir(), home_dir())
    except RestoreError as e:
        print("NEM sikerült: " + str(e) + " – a mostani adatok változatlanok.")
        return 1
    print(f"KÉSZ: visszaállítva ({r['tasks']} feladat, {r['audit']} naplóbejegyzés, a hash-lánc ép).")
    if r["saved"]:
        print("A korábbi adatbázis félretéve: " + r["saved"])
    if r["key"]:
        print(r["key"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
