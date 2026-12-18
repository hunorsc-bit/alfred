"""Mezőszintű titkosítás (W1.12, A47): AES-256-GCM a `cryptography` csomagból, DPAPI-val védett adatkulcs.

Kulcsfájl (`<ALFRED_HOME>/data.key`, JSON):
  - `dpapi`: az adatkulcs a Windows DPAPI-val (felhasználóhoz kötve) védve; Linuxon a fájl 0600 jogosultsága véd.
  - `rec`:   ugyanaz az adatkulcs egy egyszer megjelenő HELYREÁLLÍTÁSI KÓDDAL (scrypt → AES-GCM) védve: profilvesztés vagy
             új gép esetén ezzel állítható vissza (`python -m alfred --helyreallitas KÓD`).
Tárolt formátum: `enc:v1:` + base64(nonce[12] | rejtjel+címke). A titkosítatlan (régi) érték változatlanul olvasható,
így a bekapcsolás után a meglévő adatok fokozatosan, mentés után alakíthatók át. Az AAD (társított adat) a mező helye:
egy titkosított érték nem másolható át észrevétlenül egy másik mezőbe.
A kulcs soha nem kerül naplóba, chatbe vagy jelentésbe; a helyreállítási kódot az Alfréd nem tárolja.
"""
import base64
import json
import os
import secrets
import sys

PREFIX = "enc:v1:"
KEY_FILE = "data.key"
SCRYPT = {"n": 2 ** 15, "r": 8, "p": 1}
_ALPHA = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"          # félreolvasható karakterek (I, O, 0, 1) nélkül


class CryptoError(Exception):
    pass


def _aesgcm():
    """A `cryptography` betöltése; a Windows-csomagban az app/_vendor mappából (offline, rögzített hash-ű wheel-ek)."""
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        return AESGCM
    except ImportError:
        vendor = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_vendor")
        if os.path.isdir(vendor) and vendor not in sys.path:
            sys.path.insert(0, vendor)
        try:
            from cryptography.hazmat.primitives.ciphers.aead import AESGCM
            return AESGCM
        except ImportError:
            return None


def available() -> bool:
    return _aesgcm() is not None


def _b64e(b: bytes) -> str:
    return base64.b64encode(b).decode("ascii")


def _b64d(s: str) -> bytes:
    return base64.b64decode(s.encode("ascii"))


def new_recovery_code() -> str:
    raw = "".join(secrets.choice(_ALPHA) for _ in range(30))          # 30 × 5 bit = 150 bit
    return "-".join(raw[i:i + 5] for i in range(0, 30, 5))


def _norm_code(code: str) -> str:
    return "".join(ch for ch in (code or "").upper() if ch in _ALPHA)


def _kek(code: str, salt: bytes, prm: dict) -> bytes:
    import hashlib
    return hashlib.scrypt(_norm_code(code).encode(), salt=salt, n=prm["n"], r=prm["r"], p=prm["p"], dklen=32,
                          maxmem=64 * 1024 * 1024)


class CryptoBox:
    def __init__(self, home: str, port=None):
        self.home = home
        self.path = os.path.join(home, KEY_FILE)
        if port is None:
            from . import winport
            port = winport.get_port()
        self.port = port
        self._key = None

    # ---- állapot
    def has_key_file(self) -> bool:
        return os.path.exists(self.path)

    def enabled(self) -> bool:
        """Be van kapcsolva ÉS a kulcs használható."""
        if not self.has_key_file():
            return False
        try:
            self._load()
            return True
        except CryptoError:
            return False

    def status(self) -> dict:
        st = {"available": available(), "key_file": self.has_key_file(), "usable": False, "alg": "AES-256-GCM"}
        if st["key_file"]:
            try:
                self._load()
                st["usable"] = True
            except CryptoError as e:
                st["error"] = str(e)
        return st

    # ---- kulcskezelés
    def _write(self, doc: dict):
        os.makedirs(self.home, exist_ok=True)
        tmp = self.path + ".tmp"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(doc, f)
        os.replace(tmp, self.path)

    def _wrap_recovery(self, key: bytes, code: str) -> dict:
        AESGCM = _aesgcm()
        salt, nonce = os.urandom(16), os.urandom(12)
        ct = AESGCM(_kek(code, salt, SCRYPT)).encrypt(nonce, key, b"alfred:recovery")
        return {"salt": _b64e(salt), "nonce": _b64e(nonce), "ct": _b64e(ct), **SCRYPT}

    def enable(self) -> str:
        """Új adatkulcs + helyreállítási kód. -> a kód (EGYSZER mutatandó, nem tároljuk)."""
        if not available():
            raise CryptoError("a titkosító könyvtár (cryptography) nem érhető el ebben a telepítésben")
        if self.has_key_file():
            raise CryptoError("a titkosítás már be van kapcsolva (van kulcsfájl)")
        key = os.urandom(32)
        code = new_recovery_code()
        self._write({"v": 1, "alg": "AES-256-GCM", "port": getattr(self.port, "name", "?"),
                     "dpapi": _b64e(self.port.protect(key)), "rec": self._wrap_recovery(key, code)})
        self._key = key
        return code

    def _load(self) -> bytes:
        if self._key is not None:
            return self._key
        if not available():
            raise CryptoError("a titkosító könyvtár (cryptography) nem érhető el")
        try:
            with open(self.path, encoding="utf-8") as f:
                doc = json.load(f)
            key = self.port.unprotect(_b64d(doc["dpapi"]))
        except FileNotFoundError:
            raise CryptoError("nincs kulcsfájl")
        except Exception as e:
            if type(e).__name__ == "PortLocked":          # M1.4
                raise CryptoError(str(e))
            raise CryptoError("a kulcs ezzel a Windows-fiókkal nem nyitható (más gép/profil?) – "
                              "helyreállítás: python -m alfred --helyreallitas KÓD")
        if len(key) != 32:
            raise CryptoError("sérült kulcsfájl")
        self._key = key
        return key

    def recover(self, code: str) -> bool:
        """A helyreállítási kóddal visszanyeri az adatkulcsot, és az AKTUÁLIS fiókra újra DPAPI-zza."""
        AESGCM = _aesgcm()
        if AESGCM is None:
            raise CryptoError("a titkosító könyvtár (cryptography) nem érhető el")
        try:
            with open(self.path, encoding="utf-8") as f:
                doc = json.load(f)
            r = doc["rec"]
            key = AESGCM(_kek(code, _b64d(r["salt"]), r)).decrypt(_b64d(r["nonce"]), _b64d(r["ct"]), b"alfred:recovery")
        except FileNotFoundError:
            raise CryptoError("nincs kulcsfájl (a mentésből vissza kell másolni a data.key-t)")
        except Exception:
            raise CryptoError("hibás helyreállítási kód")
        doc["dpapi"] = _b64e(self.port.protect(key))
        doc["port"] = getattr(self.port, "name", "?")
        self._write(doc)
        self._key = key
        return True

    # ---- mezők
    def encrypt(self, text: str, where: str) -> str:
        if text is None:
            return None
        AESGCM = _aesgcm()
        nonce = os.urandom(12)
        ct = AESGCM(self._load()).encrypt(nonce, str(text).encode("utf-8"), ("alfred:" + where).encode())
        return PREFIX + _b64e(nonce + ct)

    def decrypt(self, value, where: str):
        if not isinstance(value, str) or not value.startswith(PREFIX):
            return value                                  # régi, titkosítatlan érték
        AESGCM = _aesgcm()
        if AESGCM is None:
            raise CryptoError("titkosított adat, de a titkosító könyvtár nem érhető el")
        raw = _b64d(value[len(PREFIX):])
        try:
            return AESGCM(self._load()).decrypt(raw[:12], raw[12:], ("alfred:" + where).encode()).decode("utf-8")
        except CryptoError:
            raise
        except Exception:
            raise CryptoError("a titkosított mező nem fejthető vissza (sérült vagy áthelyezett érték)")


def is_encrypted(value) -> bool:
    return isinstance(value, str) and value.startswith(PREFIX)


def enable_for(alfred) -> dict:
    """A titkosítás bekapcsolása (W1.12): ELŐBB mentés, utána kulcs, végül a meglévő közös memória átalakítása.
    -> {"code": helyreállítási kód (egyszer mutatandó), "backup": mentés neve, "converted": átalakított sorok}"""
    store = alfred.store
    box = getattr(store, "box", None)
    if box is None:
        raise CryptoError("a titkosítás ebben a futásban nem érhető el (nincs kulcskezelő)")
    if box.has_key_file():
        raise CryptoError("a titkosítás már be van kapcsolva")
    if not available():
        raise CryptoError("a titkosító könyvtár (cryptography) nem érhető el ebben a telepítésben")
    backup = None
    bdir = getattr(alfred, "backup_dir", None)
    if bdir and store.path != ":memory:":
        backup = store.backup(bdir)                      # a váltás mentéssel indul (A47)
    code = box.enable()
    converted = 0
    sm = getattr(alfred, "sharedmem", None)
    if sm is not None:
        converted = sm.encrypt_existing()
    store.audit("encryption_enabled", {"alg": "AES-256-GCM", "converted": converted,
                                       "backup": os.path.basename(backup) if backup else None}, "user")
    return {"code": code, "backup": os.path.basename(backup) if backup else None, "converted": converted}


def counts(store) -> dict:
    """Hány mező titkosított / titkosítatlan (a közös memóriában és a naplóban)."""
    out = {}
    for table, col in (("shared_memory", "text"), ("audit", "detail")):
        try:
            enc = store.db.execute(f"SELECT COUNT(*) FROM {table} WHERE {col} LIKE ?", (PREFIX + "%",)).fetchone()[0]
            tot = store.db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            out[table] = {"encrypted": enc, "plain": tot - enc}
        except Exception:
            out[table] = {"encrypted": 0, "plain": 0}
    return out
