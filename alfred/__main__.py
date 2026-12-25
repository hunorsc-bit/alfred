"""Indítás: python -m alfred"""

from __future__ import annotations

import argparse
import logging
import os
import logging.handlers
import os
import signal
import sys
import subprocess
import threading
import time
import webbrowser
from pathlib import Path

from . import __version__, mentes
from .beallitas import Beallitas, adatmappa


def _naplozas(mappa: Path, konzol: bool) -> None:
    kezelok: list[logging.Handler] = [logging.handlers.RotatingFileHandler(
        mappa / "alfred.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8")]
    if konzol and sys.stderr:
        kezelok.append(logging.StreamHandler())
    logging.basicConfig(level=logging.INFO, handlers=kezelok, format="%(asctime)s %(levelname)s %(message)s")


def _kiir(szoveg: str) -> None:
    if sys.stdout:
        print(szoveg, flush=True)


def fo(argv: list[str] | None = None) -> int:
    a = argparse.ArgumentParser(prog="alfred", description="Alfréd, a helyben futó magyar asszisztens")
    a.add_argument("--verzio", action="version", version=__version__)
    a.add_argument("--megnyit", action="store_true", help="induláskor megnyitja a felületet a böngészőben")
    a.add_argument("--felugyelt", action="store_true", help="háttérben fut, és összeomlás után újraindul")
    a.add_argument("--leallit", action="store_true", help="leállítja a futó Alfrédot")
    a.add_argument("--allapot", action="store_true", help="kiírja az állapotot, és kilép")
    a.add_argument("--mentes", action="store_true", help="mentést készít, és kilép")
    a.add_argument("--visszatolt", metavar="FÁJL", help="mentés visszatöltése (Alfréd legyen leállítva)")
    a.add_argument("--uj-pin", action="store_true", help="törli az elfelejtett PIN-t, a gépen adhatsz újat")
    a.add_argument("--meres", nargs="+", metavar="MODELL", help="helyi modellek mérése a magyar kérdéssoron")
    a.add_argument("--hang", choices=["gyors", "pontos"], help="letölti a magyar beszédfelismerőt")
    a.add_argument("--keresek", action="store_true", help="a Claude Code-nak: kiírja a nyitott fejlesztési kéréseket")
    a.add_argument("--keres", nargs=3, metavar=("SZÁM", "ÁLLAPOT", "SZÖVEG"), help="a Claude Code-tól: egy kérés állapota (folyamatban, kesz, kerdes, elvetve) és egy mondat")
    a.add_argument("--fejleszto-mappa", metavar="MAPPA", help="beállítja, hol van a fejlesztői másolat (a fejlesztes.cmd hívja)")
    p = a.parse_args(argv)
    for f in (sys.stdout, sys.stderr):
        if f and hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8", errors="replace")

    mappa = adatmappa()
    b = Beallitas.betolt(mappa)
    if p.keresek or p.keres:
        from .fejlesztes import kiir, valaszol
        mappa = Path(os.environ.get("ALFRED_KERESEK") or mappa)  # fejlesztés közben a futó Alfréd kérései kellenek, nem a próbamappáé
        try:
            _kiir(valaszol(mappa, *p.keres) if p.keres else kiir(mappa))
        except ValueError as h:
            _kiir(str(h))
            return 1
        return 0
    if p.fejleszto_mappa:
        from .fejlesztes import beallit
        _kiir(f"Fejlesztői mappa: {beallit(mappa, p.fejleszto_mappa)}")
        return 0
    _naplozas(mappa, konzol=True)
    if p.meres:
        from .meres import mer
        mer(b, p.meres, _kiir)
        return 0

    if p.hang:
        from .hang import MODELLEK, Hang, HangHiba
        try:
            Hang(mappa).telepit(list(MODELLEK)[p.hang == "pontos"], _kiir)
        except HangHiba as h:
            _kiir(str(h))
            return 1
        return 0

    if p.felugyelt:
        _pid(mappa, "felugyelo.pid")
        return _felugyel(p.megnyit)

    from .mag import Mag
    from .szerver import LEALLITO, Kiszolgalo

    if p.leallit:
        if not _fut(b.port):
            _kiir("Alfréd nem fut.")
            return 0
        (mappa / LEALLITO).touch()
        for _ in range(40):
            time.sleep(0.5)
            if not _fut(b.port):
                _kiir("Alfréd leállt.")
                return 0
        _kiir("Alfréd nem állt le 20 másodperc alatt.")
        return 1

    if p.visszatolt:
        if _fut(b.port):
            _kiir("Alfréd most fut. Állítsd le, és próbáld újra.")
            return 1
        try:
            d = mentes.visszatolt(Path(p.visszatolt), mappa)
        except mentes.MentesHiba as h:
            _kiir(f"Nem töltöttem vissza semmit. {h}")
            return 1
        _kiir(f"Visszatöltve: {d['teendo']} teendő, {d['uzenet']} üzenet. A korábbi adat az „elozo-…” mappában van.")
        return 0

    if not (p.allapot or p.mentes) and _fut(b.port):
        _kiir("Alfréd már fut.")
        if p.megnyit:
            webbrowser.open(f"http://localhost:{b.port}")
        return 0
    mag = Mag(mappa, b)
    try:
        if p.allapot:
            sorok = mag.allapot()
            for s in sorok:
                _kiir(f"{'rendben' if s['jo'] else 'FIGYELJ'}  {s['nev']}: {s['szoveg']}")
            return 0 if all(s["jo"] for s in sorok) else 2
        if p.mentes:
            _kiir(f"Kész, a próba-visszatöltés is sikerült: {mentes.keszit(mag.tar, mappa, b.mentes_darab)}")
            return 0
        if p.uj_pin:
            mag.tar.ir("DELETE FROM ertek WHERE kulcs IN ('pin','belepes_zar')")
            mag.tar.ir("DELETE FROM munkamenet")
            mag.tar.naploz("pin_torolve")
        (mappa / LEALLITO).unlink(missing_ok=True)
        k = Kiszolgalo(mag, b.port)
        _pid(mappa, "alfred.pid")
        mag.indit()
        for jel in (signal.SIGINT, signal.SIGTERM):
            signal.signal(jel, lambda *_: threading.Thread(target=k.shutdown, daemon=True).start())
        logging.getLogger("alfred").info("Alfréd %s fut: http://localhost:%d", __version__, b.port)
        if p.megnyit:
            webbrowser.open(f"http://localhost:{b.port}")
        k.serve_forever(poll_interval=0.5)
        k.server_close()
        return 0
    finally:
        mag.leall()


def _pid(mappa: Path, nev: str) -> None:
    """A frissítő ebből tudja, pontosan melyik folyamatot állítsa le, ha a szabályos leállás nem sikerül."""
    try:
        (mappa / nev).write_text(str(os.getpid()), encoding="ascii")
    except OSError:
        pass


def _felugyel(megnyit: bool) -> int:
    """Elindítja Alfrédot, és összeomlás után egyre hosszabb szünettel újraindítja. Szabályos leállásnál kilép."""
    varakozas = 2
    while True:
        kezd = time.monotonic()
        kod = subprocess.run([sys.executable, "-m", "alfred", *(["--megnyit"] if megnyit else [])]).returncode
        if kod == 0:
            return 0
        megnyit = False
        if time.monotonic() - kezd > 600:
            varakozas = 2
        logging.getLogger("alfred").error("Alfréd váratlanul leállt (%s), %d mp múlva újraindítom.", kod, varakozas)
        time.sleep(varakozas)
        varakozas = min(300, varakozas * 2)


def _fut(port: int) -> bool:
    import socket
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


if __name__ == "__main__":
    sys.exit(fo())
