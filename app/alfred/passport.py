"""Titokvédelem hordozható módban (M1.4): DPAPI helyett jelszóval védett, gépfüggetlen kulcs.

A DPAPI a Windows-fiókhoz köt: a pendrive-on vitt adat egy idegen gépen nem nyílna meg, a saját gépen viszont
jelszó nélkül is nyílna. Hordozható módban ezért a titkok (Gépház-tokenek) és a titkosítás adatkulcsa egy
JELSZÓBÓL származtatott kulccsal (scrypt → AES-256-GCM) védett. A kulcsfájl (`<ALFRED_HOME>/hordozhato.kulcs`)
csak a sót, a paramétereket és egy ellenőrző blokkot tartalmaz – a jelszót és a kulcsot nem.
Indulás után a port ZÁROLT: a felületen (vagy `--hordozhato-jelszo`) kell feloldani; zárolva a titkok nem olvashatók.
"""
import base64
import hashlib
import json
import os

FILE = "hordozhato.kulcs"
SCRYPT = {"n": 2 ** 15, "r": 8, "p": 1}
MIN_LEN = 10
_CHECK = b"alfred-hordozhato-ellenorzes"


class PortLocked(Exception):
    pass


def _b64e(b):
    return base64.b64encode(b).decode("ascii")


def _b64d(s):
    return base64.b64decode(s.encode("ascii"))


def _derive(password: str, salt: bytes, prm: dict) -> bytes:
    return hashlib.scrypt(password.encode("utf-8"), salt=salt, n=prm["n"], r=prm["r"], p=prm["p"], dklen=32,
                          maxmem=64 * 1024 * 1024)


class PasswordPort:
    """A platform-port (energia, memória stb.) mindenben a régi; csak a protect/unprotect jelszavas."""
    name = "jelszó"

    def __init__(self, base, home: str, scrypt: dict = None):
        self.base = base
        self.home = home
        self.path = os.path.join(home, FILE)
        self.prm = dict(scrypt or SCRYPT)
        self._key = None

    def __getattr__(self, item):                  # power, memory, user_state, retry, … a valódi porttól
        return getattr(self.base, item)

    # ---- állapot
    def has_password(self) -> bool:
        return os.path.exists(self.path)

    def locked(self) -> bool:
        return self._key is None

    def status(self) -> dict:
        return {"active": True, "has_password": self.has_password(), "locked": self.locked()}

    # ---- jelszó
    def _aes(self):
        from .cryptobox import _aesgcm
        A = _aesgcm()
        if A is None:
            raise PortLocked("a titkosító könyvtár (cryptography) nem érhető el")
        return A

    def set_password(self, password: str) -> None:
        """Első beállítás (még nincs kulcsfájl)."""
        if self.has_password():
            raise PortLocked("a jelszó már be van állítva – feloldás kell, nem új jelszó")
        if len(password or "") < MIN_LEN:
            raise PortLocked(f"a jelszó legalább {MIN_LEN} karakter legyen")
        salt, nonce = os.urandom(16), os.urandom(12)
        key = _derive(password, salt, self.prm)
        ct = self._aes()(key).encrypt(nonce, _CHECK, b"alfred:hordozhato")
        os.makedirs(self.home, exist_ok=True)
        tmp = self.path + ".tmp"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"v": 1, "salt": _b64e(salt), "nonce": _b64e(nonce), "check": _b64e(ct), **self.prm}, f)
        os.replace(tmp, self.path)
        self._key = key

    def unlock(self, password: str) -> bool:
        try:
            with open(self.path, encoding="utf-8") as f:
                doc = json.load(f)
        except (OSError, ValueError):
            raise PortLocked("nincs jelszó beállítva (hordozhato.kulcs hiányzik)")
        key = _derive(password or "", _b64d(doc["salt"]), doc)
        try:
            ok = self._aes()(key).decrypt(_b64d(doc["nonce"]), _b64d(doc["check"]), b"alfred:hordozhato") == _CHECK
        except PortLocked:
            raise
        except Exception:
            ok = False
        if not ok:
            raise PortLocked("hibás jelszó")
        self._key = key
        return True

    def lock(self) -> None:
        self._key = None

    # ---- Port-felület
    def protect(self, data: bytes) -> bytes:
        if self._key is None:
            raise PortLocked("hordozható mód: a titkok zárolva – előbb add meg a jelszót")
        nonce = os.urandom(12)
        return b"PW1" + nonce + self._aes()(self._key).encrypt(nonce, bytes(data), b"alfred:titok")

    def unprotect(self, blob: bytes) -> bytes:
        if self._key is None:
            raise PortLocked("hordozható mód: a titkok zárolva – előbb add meg a jelszót")
        blob = bytes(blob)
        if not blob.startswith(b"PW1"):
            raise PortLocked("ez a titok nem a hordozható jelszóval készült (más gépen/módban mentve)")
        try:
            return self._aes()(self._key).decrypt(blob[3:15], blob[15:], b"alfred:titok")
        except Exception:
            raise PortLocked("a titok nem fejthető vissza (más jelszó?)")

    def selftest(self) -> list:
        out = [("titokvédelem (jelszó)", (not self.locked()) and self.unprotect(self.protect(b"t")) == b"t")]
        return out + [x for x in self.base.selftest() if not x[0].startswith("titokvédelem")]
