"""Adattár: egyetlen SQLite-fájl, láncolt naplóval."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
import time
from contextlib import contextmanager
from pathlib import Path

SEMAK = [
    """
    CREATE TABLE uzenet (
        id INTEGER PRIMARY KEY AUTOINCREMENT, ido REAL NOT NULL, ki TEXT NOT NULL, szoveg TEXT NOT NULL,
        forras TEXT, allapot TEXT NOT NULL DEFAULT 'kesz', valasz_erre INTEGER, kulcs TEXT UNIQUE,
        csatorna TEXT, agy TEXT, engedely TEXT);
    CREATE TABLE teendo (
        id INTEGER PRIMARY KEY AUTOINCREMENT, szoveg TEXT NOT NULL, letrehozva REAL NOT NULL,
        kesz REAL, torolve REAL);
    CREATE TABLE engedely (
        id TEXT PRIMARY KEY, ido REAL NOT NULL, lejar REAL NOT NULL, eszkoz TEXT NOT NULL,
        parameterek TEXT NOT NULL, leiras TEXT NOT NULL, ujjlenyomat TEXT NOT NULL, csatorna TEXT NOT NULL,
        allapot TEXT NOT NULL DEFAULT 'var', dontes REAL, eredmeny TEXT);
    CREATE TABLE naplo (
        id INTEGER PRIMARY KEY AUTOINCREMENT, ido REAL NOT NULL, esemeny TEXT NOT NULL,
        reszlet TEXT NOT NULL, lanc TEXT NOT NULL);
    CREATE TABLE kimeno (
        id INTEGER PRIMARY KEY AUTOINCREMENT, ido REAL NOT NULL, cel TEXT NOT NULL, szoveg TEXT NOT NULL,
        kitakart INTEGER NOT NULL, eredmeny TEXT NOT NULL);
    CREATE TABLE munkamenet (
        kulcs TEXT PRIMARY KEY, letrehozva REAL NOT NULL, utoljara REAL NOT NULL, lejar REAL NOT NULL,
        eszkoz TEXT NOT NULL);
    CREATE TABLE ertek (kulcs TEXT PRIMARY KEY, ertek TEXT NOT NULL);
    CREATE INDEX uzenet_valasz ON uzenet(valasz_erre);
    CREATE INDEX engedely_allapot ON engedely(allapot);
    """,
    """
    CREATE TABLE emlekezteto (
        id INTEGER PRIMARY KEY AUTOINCREMENT, szoveg TEXT NOT NULL, mikor REAL NOT NULL, letrehozva REAL NOT NULL,
        szolt REAL, torolve REAL, naptar TEXT NOT NULL DEFAULT '');
    CREATE INDEX emlekezteto_mikor ON emlekezteto(mikor);
    """,
    # 0.7.0: magánközpont (tételek napi pipákkal), szakértők, feladatkártyák, fejlesztési kérések (a 0.6.0 `munka` táblái külön vannak, nem nyúlunk hozzájuk)
    """
    ALTER TABLE teendo ADD COLUMN nap TEXT NOT NULL DEFAULT '';
    ALTER TABLE teendo ADD COLUMN ora TEXT NOT NULL DEFAULT '';
    ALTER TABLE teendo ADD COLUMN fontos INTEGER NOT NULL DEFAULT 0;
    ALTER TABLE uzenet ADD COLUMN szakerto TEXT NOT NULL DEFAULT '';
    ALTER TABLE uzenet ADD COLUMN bizalmas INTEGER NOT NULL DEFAULT 0;
    UPDATE uzenet SET bizalmas=1 WHERE agy='helyi' OR valasz_erre IN (SELECT id FROM uzenet WHERE agy='helyi');
    CREATE TABLE magan (
        id INTEGER PRIMARY KEY AUTOINCREMENT, fajta TEXT NOT NULL, szulo INTEGER NOT NULL DEFAULT 0,
        nap TEXT NOT NULL DEFAULT '', adat TEXT NOT NULL, letrehozva REAL NOT NULL, torolve REAL);
    CREATE INDEX magan_fajta ON magan(fajta, nap);
    CREATE TABLE pipa (
        tetel INTEGER NOT NULL, nap TEXT NOT NULL, ertek REAL NOT NULL, PRIMARY KEY (tetel, nap)) WITHOUT ROWID;
    CREATE TABLE feladatkartya (
        id INTEGER PRIMARY KEY AUTOINCREMENT, cel TEXT NOT NULL, agy TEXT NOT NULL, allapot TEXT NOT NULL, uzenet TEXT NOT NULL DEFAULT '',
        osszegzes TEXT NOT NULL DEFAULT '', ellenorzes TEXT NOT NULL DEFAULT '', forras TEXT NOT NULL DEFAULT '', letrehozva REAL NOT NULL, kesz REAL, torolve REAL);
    CREATE TABLE kartyalepes (
        id INTEGER PRIMARY KEY AUTOINCREMENT, kartya INTEGER NOT NULL, szakerto TEXT NOT NULL, feladat TEXT NOT NULL,
        allapot TEXT NOT NULL DEFAULT 'var', eredmeny TEXT NOT NULL DEFAULT '', forras TEXT NOT NULL DEFAULT '',
        bizalmas INTEGER NOT NULL DEFAULT 0, kezdve REAL, kesz REAL);
    CREATE INDEX kartyalepes_kartya ON kartyalepes(kartya);
    CREATE TABLE fejlesztes (
        id INTEGER PRIMARY KEY AUTOINCREMENT, szoveg TEXT NOT NULL, allapot TEXT NOT NULL DEFAULT 'uj', valasz TEXT NOT NULL DEFAULT '',
        letrehozva REAL NOT NULL, modositva REAL NOT NULL, torolve REAL);
    """,
    # 0.8.0: Céges központ. Az iratok jegyzéke külön fájlban van (iratok.db), mert bármikor újraépíthető.
    """
    CREATE TABLE ceg (
        id INTEGER PRIMARY KEY AUTOINCREMENT, fajta TEXT NOT NULL, szulo INTEGER NOT NULL DEFAULT 0,
        nap TEXT NOT NULL DEFAULT '', adat TEXT NOT NULL, letrehozva REAL NOT NULL, torolve REAL);
    CREATE INDEX ceg_fajta ON ceg(fajta, nap);
    """,
    # 0.9.0: Projektközpont és Tervezőműhely (projektek, munkalapok, határidők, rajzok, dokumentumok)
    """
    CREATE TABLE projekt (
        id INTEGER PRIMARY KEY AUTOINCREMENT, fajta TEXT NOT NULL, szulo INTEGER NOT NULL DEFAULT 0,
        nap TEXT NOT NULL DEFAULT '', adat TEXT NOT NULL, letrehozva REAL NOT NULL, torolve REAL);
    CREATE INDEX projekt_fajta ON projekt(fajta, nap);
    CREATE INDEX projekt_szulo ON projekt(szulo);
    """,
]
KEZDOLANC = "0" * 64


class Tar:
    def __init__(self, ut: Path | str, ora=time.time):
        self.ut, self.ora = str(ut), ora
        self._zar = threading.RLock()
        self._kapcs = sqlite3.connect(self.ut, check_same_thread=False, isolation_level=None, timeout=10)
        self._kapcs.row_factory = sqlite3.Row
        self._kapcs.execute("PRAGMA journal_mode=WAL")
        self._kapcs.execute("PRAGMA synchronous=FULL")
        self.sema_ujabb = 0
        self._frissit_sema()

    def _frissit_sema(self) -> None:
        verzio = self._kapcs.execute("PRAGMA user_version").fetchone()[0]
        # Az újabb változat csak új táblát vesz fel, ezért a régebbi program is el tud indulni rajta (visszaállás után).
        if verzio > len(SEMAK):
            self.sema_ujabb = verzio  # az Állapotokban látszik; a régebbi program így is fut
            return
        for i in range(verzio, len(SEMAK)):
            self._kapcs.executescript(f"BEGIN;{SEMAK[i]}PRAGMA user_version={i + 1};COMMIT;")

    @contextmanager
    def tranzakcio(self):
        """Mind vagy semmi: hiba esetén semmi nem íródik be."""
        with self._zar:
            if self._kapcs.in_transaction:
                yield self
                return
            self._kapcs.execute("BEGIN IMMEDIATE")
            try:
                yield self
            except BaseException:
                self._kapcs.execute("ROLLBACK")
                raise
            self._kapcs.execute("COMMIT")

    def ir(self, sql: str, *p) -> sqlite3.Cursor:
        with self._zar:
            return self._kapcs.execute(sql, p)

    def sorok(self, sql: str, *p) -> list[dict]:
        with self._zar:
            return [dict(s) for s in self._kapcs.execute(sql, p).fetchall()]

    def sor(self, sql: str, *p) -> dict | None:
        talalt = self.sorok(sql, *p)
        return talalt[0] if talalt else None

    def ertek(self, kulcs: str, alap=None):
        s = self.sor("SELECT ertek FROM ertek WHERE kulcs=?", kulcs)
        return json.loads(s["ertek"]) if s else alap

    def ertek_be(self, kulcs: str, ertek) -> None:
        self.ir("INSERT INTO ertek VALUES(?,?) ON CONFLICT(kulcs) DO UPDATE SET ertek=excluded.ertek",
                kulcs, json.dumps(ertek, ensure_ascii=False))

    # --- napló: minden sor az előző sor lenyomatára épül, így az utólagos átírás kiderül
    @staticmethod
    def _lanc(elozo: str, ido: float, esemeny: str, reszlet: str) -> str:
        return hashlib.sha256(f"{elozo}|{ido!r}|{esemeny}|{reszlet}".encode()).hexdigest()

    def naploz(self, esemeny: str, **reszlet) -> None:
        with self.tranzakcio():
            utolso = self.sor("SELECT lanc FROM naplo ORDER BY id DESC LIMIT 1")
            ido, r = float(self.ora()), json.dumps(reszlet, ensure_ascii=False, sort_keys=True)
            lanc = self._lanc(utolso["lanc"] if utolso else KEZDOLANC, ido, esemeny, r)
            self.ir("INSERT INTO naplo(ido,esemeny,reszlet,lanc) VALUES(?,?,?,?)", ido, esemeny, r, lanc)
            # A fej külön is megvan, így a napló végének levágása is kiderül.
            self.ertek_be("naplo_fej", lanc)

    def naplo_ep(self) -> bool:
        elozo = KEZDOLANC
        for s in self.sorok("SELECT * FROM naplo ORDER BY id"):
            if s["lanc"] != self._lanc(elozo, s["ido"], s["esemeny"], s["reszlet"]):
                return False
            elozo = s["lanc"]
        return elozo == self.ertek("naplo_fej", KEZDOLANC)

    def ep(self) -> bool:
        with self._zar:
            return self._kapcs.execute("PRAGMA integrity_check").fetchone()[0] == "ok"

    def masolat(self, cel: Path) -> None:
        """Futás közben is egységes másolat az SQLite saját mentőjével."""
        ki = sqlite3.connect(str(cel))
        try:
            with self._zar:
                self._kapcs.backup(ki)
            ki.execute("PRAGMA journal_mode=DELETE")
        finally:
            ki.close()

    def bezar(self) -> None:
        with self._zar:
            self._kapcs.close()
