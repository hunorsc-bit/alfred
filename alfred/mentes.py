"""Biztonsági mentés. Egy mentés csak akkor számít késznek, ha a próba-visszatöltése sikerült."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
import time
import zipfile
from pathlib import Path

from . import __version__
from .tar import Tar

TABLAK = ("uzenet", "teendo", "emlekezteto", "engedely", "naplo", "magan", "feladatkartya")


class MentesHiba(Exception):
    pass


def _sha(ut: Path) -> str:
    return hashlib.sha256(ut.read_bytes()).hexdigest()


def _darabok(tar: Tar) -> dict[str, int]:
    return {t: tar.sor(f"SELECT COUNT(*) n FROM {t}")["n"] for t in TABLAK}


def mentesek(mappa: Path) -> list[Path]:
    return sorted((mappa / "mentesek").glob("alfred-*.zip"), reverse=True)


def keszit(tar: Tar, mappa: Path, megtart: int = 30) -> Path:
    cel_mappa = mappa / "mentesek"
    cel_mappa.mkdir(exist_ok=True)
    nev = time.strftime("alfred-%Y%m%d-%H%M%S", time.localtime(tar.ora()))
    cel = cel_mappa / f"{nev}.zip"
    with tempfile.TemporaryDirectory(prefix="alfred-mentes-") as ideigl:
        db = Path(ideigl) / "alfred.db"
        tar.masolat(db)
        fajlok = {"alfred.db": db}
        if (mappa / "beallitas.json").exists():
            fajlok["beallitas.json"] = mappa / "beallitas.json"
        lista = {"verzio": __version__, "ido": tar.ora(), "fajlok": {n: _sha(u) for n, u in fajlok.items()}}
        felkesz = Path(ideigl) / "mentes.zip"
        with zipfile.ZipFile(felkesz, "w", zipfile.ZIP_DEFLATED) as z:
            for n, u in fajlok.items():
                z.write(u, n)
            z.writestr("lista.json", json.dumps(lista, ensure_ascii=False, indent=2))
        ellenoriz(felkesz)
        # Előbb a célmappába másoljuk, aztán nevezzük át: félkész mentés soha ne látsszon késznek.
        atmeneti = cel.with_suffix(".folyamatban")
        shutil.copyfile(felkesz, atmeneti)
        os.replace(atmeneti, cel)
    tar.ertek_be("utolso_mentes", tar.ora())
    tar.naploz("mentes", fajl=cel.name)
    for regi in mentesek(mappa)[megtart:]:
        regi.unlink(missing_ok=True)
    return cel


def _kibont(zip_ut: Path, hova: Path) -> dict:
    try:
        with zipfile.ZipFile(zip_ut) as z:
            lista = json.loads(z.read("lista.json"))
            for nev, sha in lista["fajlok"].items():
                if nev not in ("alfred.db", "beallitas.json"):
                    raise MentesHiba(f"Ismeretlen fájl a mentésben: {nev}")
                (hova / nev).write_bytes(z.read(nev))
                if _sha(hova / nev) != sha:
                    raise MentesHiba(f"Sérült fájl a mentésben: {nev}")
    except (OSError, KeyError, ValueError, zipfile.BadZipFile) as h:
        raise MentesHiba("A mentés nem olvasható.") from h
    if not (hova / "alfred.db").exists():
        raise MentesHiba("A mentésből hiányzik az adattár.")
    return lista


def ellenoriz(zip_ut: Path) -> dict[str, int]:
    """Valódi próba-visszatöltés egy ideiglenes mappába."""
    with tempfile.TemporaryDirectory(prefix="alfred-proba-") as ideigl:
        _kibont(zip_ut, Path(ideigl))
        proba = Tar(Path(ideigl) / "alfred.db")
        try:
            if not proba.ep():
                raise MentesHiba("A mentett adattár sérült.")
            if not proba.naplo_ep():
                raise MentesHiba("A mentett napló lánca megszakadt.")
            return _darabok(proba)
        finally:
            proba.bezar()


def visszatolt(zip_ut: Path, mappa: Path) -> dict[str, int]:
    """Csak leállított Alfréd mellett. A mostani adat előbb egy „elozo” mappába kerül."""
    darabok = ellenoriz(zip_ut)
    with tempfile.TemporaryDirectory(prefix="alfred-vissza-", dir=mappa) as ideigl:
        _kibont(zip_ut, Path(ideigl))
        felre = mappa / time.strftime("elozo-%Y%m%d-%H%M%S")
        felre.mkdir()
        for nev in ("alfred.db", "alfred.db-wal", "alfred.db-shm", "beallitas.json"):
            if (mappa / nev).exists():
                os.replace(mappa / nev, felre / nev)
        for nev in ("alfred.db", "beallitas.json"):
            if (Path(ideigl) / nev).exists():
                os.replace(Path(ideigl) / nev, mappa / nev)
    return darabok
