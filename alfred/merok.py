"""A gép valós mérői a HUD-hoz. Ami nem mérhető, az None, és a felület „nincs adat”-ot ír."""

from __future__ import annotations

import ctypes
import shutil
import sys
import threading
import time
from collections import deque
from pathlib import Path

GORBE_DARAB = 60
GORBE_LEPES = 10  # mp


def _cpu_idok() -> tuple[int, int] | None:
    """(tétlen, összes) processzoridő az indulás óta."""
    if sys.platform == "win32":
        tetlen, rendszer, felhasznalo = (ctypes.c_ulonglong() for _ in range(3))
        if not ctypes.windll.kernel32.GetSystemTimes(*(ctypes.byref(x) for x in (tetlen, rendszer, felhasznalo))):
            return None
        return tetlen.value, rendszer.value + felhasznalo.value  # a rendszeridőben a tétlen is benne van
    try:
        szamok = [int(x) for x in Path("/proc/stat").read_text().split("\n", 1)[0].split()[1:9]]
    except (OSError, ValueError):
        return None
    return szamok[3] + szamok[4], sum(szamok)


class _Memoria(ctypes.Structure):
    _fields_ = [("hossz", ctypes.c_ulong), ("szazalek", ctypes.c_ulong)] + [
        (n, ctypes.c_ulonglong) for n in ("ossz", "szabad", "lap_ossz", "lap_szabad", "virt_ossz", "virt_szabad", "virt_bov")]


class _Aram(ctypes.Structure):
    _fields_ = [(n, ctypes.c_ubyte) for n in ("halozat", "jelzo", "szazalek", "allapot")] + [
        ("maradt", ctypes.c_ulong), ("teljes", ctypes.c_ulong)]


def _adag(hasznalt: float, ossz: float) -> dict:
    return {"szazalek": round(100 * hasznalt / ossz, 1), "hasznalt": round(hasznalt / 2**30, 1), "ossz": round(ossz / 2**30, 1)}


def memoria() -> dict | None:
    if sys.platform == "win32":
        m = _Memoria(hossz=ctypes.sizeof(_Memoria))
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
            return None
        return _adag(m.ossz - m.szabad, m.ossz)
    try:
        sorok = dict(s.split(":", 1) for s in Path("/proc/meminfo").read_text().splitlines())
        ossz, szabad = (int(sorok[k].split()[0]) * 1024 for k in ("MemTotal", "MemAvailable"))
    except (OSError, ValueError, KeyError):
        return None
    return _adag(ossz - szabad, ossz)


def akku() -> dict | None:
    if sys.platform == "win32":
        a = _Aram()
        if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(a)) or a.szazalek > 100 or a.jelzo & 128:
            return None
        return {"szazalek": a.szazalek, "tolton": a.halozat == 1}
    for m in Path("/sys/class/power_supply").glob("BAT*"):
        try:
            return {"szazalek": int((m / "capacity").read_text()), "tolton": (m / "status").read_text().strip() != "Discharging"}
        except (OSError, ValueError):
            continue
    return None


def tarhely(mappa: Path) -> dict:
    t = shutil.disk_usage(mappa)
    return _adag(t.total - t.free, t.total)


class Merok:
    """A processzor terhelése két mérés különbsége, ezért kell hozzá előző állapot."""

    def __init__(self, mappa: Path):
        self.mappa, self._zar = mappa, threading.Lock()
        self._elozo, self._cpu, self._mikor = _cpu_idok(), None, time.monotonic()
        self.gorbe: deque[tuple[float | None, float | None]] = deque(maxlen=GORBE_DARAB)

    def cpu(self) -> float | None:
        with self._zar:
            if self._cpu is None or time.monotonic() - self._mikor > 1:
                most = _cpu_idok()
                if most and self._elozo and most[1] > self._elozo[1]:
                    tetlen, ossz = most[0] - self._elozo[0], most[1] - self._elozo[1]
                    self._cpu = round(min(100.0, max(0.0, 100 * (1 - tetlen / ossz))), 1)
                    self._elozo, self._mikor = most, time.monotonic()
            return self._cpu

    def minta(self) -> None:
        m = memoria()
        self.gorbe.append((self.cpu(), m and m["szazalek"]))

    def most(self) -> dict:
        return {"cpu": self.cpu(), "memoria": memoria(), "tarhely": tarhely(self.mappa), "akku": akku(),
                "gorbe": {"cpu": [g[0] for g in self.gorbe], "memoria": [g[1] for g in self.gorbe],
                          "lepes": GORBE_LEPES, "darab": GORBE_DARAB}}
