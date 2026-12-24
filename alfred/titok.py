"""Jelszavak és API-kulcsok titkosítva, a Windows-felhasználódhoz kötve (DPAPI).

A titok soha nem kerül a mentésbe, a naplóba és a felületre: ott csak az utolsó négy karakter látszik.
"""

from __future__ import annotations

import base64
import ctypes
import json
import os
import sys
import threading
import time
from pathlib import Path


class _Adat(ctypes.Structure):
    _fields_ = [("hossz", ctypes.c_ulong), ("mutato", ctypes.POINTER(ctypes.c_char))]


def _dpapi(nev: str, be: bytes) -> bytes:
    tarto = ctypes.create_string_buffer(be, len(be))
    b, k = _Adat(len(be), ctypes.cast(tarto, ctypes.POINTER(ctypes.c_char))), _Adat()
    f = getattr(ctypes.windll.crypt32, nev)
    if not f(ctypes.byref(b), None, None, None, None, 1, ctypes.byref(k)):  # 1: ne kérdezzen vissza ablakban
        raise OSError("A Windows nem tudta kezelni a titkot.")
    try:
        return ctypes.string_at(k.mutato, k.hossz)
    finally:
        ctypes.windll.kernel32.LocalFree(ctypes.cast(k.mutato, ctypes.c_void_p))


def _zar(s: str) -> str:
    if sys.platform == "win32":
        return "dpapi:" + base64.b64encode(_dpapi("CryptProtectData", s.encode())).decode()
    return "nyers:" + base64.b64encode(s.encode()).decode()  # csak fejlesztéshez, 0600-as fájlban


def _nyit(s: str) -> str:
    fajta, _, adat = s.partition(":")
    nyers = base64.b64decode(adat)
    return (_dpapi("CryptUnprotectData", nyers) if fajta == "dpapi" else nyers).decode()


class Titkok:
    def __init__(self, mappa: Path):
        self.ut, self._z = Path(mappa) / "titkok.json", threading.Lock()

    def _olvas(self) -> dict:
        try:
            return json.loads(self.ut.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def _ir(self, d: dict) -> None:
        uj = self.ut.with_suffix(".uj")
        fd = os.open(uj, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(d, f)
        os.replace(uj, self.ut)

    def be(self, nev: str, ertek: str) -> None:
        with self._z:
            self._ir({**self._olvas(), nev: {"titok": _zar(ertek), "veg": ertek[-4:] if len(ertek) >= 12 else "", "ido": time.time()}})

    def ki(self, nev: str) -> str | None:
        s = self._olvas().get(nev)
        try:
            return _nyit(s["titok"]) if s else None
        except (OSError, ValueError, KeyError):
            return None  # másik gépről vagy fiókból való: újra meg kell adni

    def torol(self, nev: str) -> bool:
        with self._z:
            d = self._olvas()
            volt = d.pop(nev, None) is not None
            if volt:
                self._ir(d)
            return volt

    def lista(self, elotag: str = "") -> list[dict]:
        return [{"nev": n[len(elotag):], "veg": s.get("veg", ""), "ido": s.get("ido", 0)}
                for n, s in sorted(self._olvas().items()) if n.startswith(elotag)]
