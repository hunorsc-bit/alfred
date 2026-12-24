"""A mag: üzenet be, válasz ki. Közben értelmező, jóváhagyó kapu, eszköz vagy agy, és napló."""

from __future__ import annotations

import logging
import queue
import shutil
import threading
import time
from pathlib import Path

from . import __version__, mentes
from .agy import Agy, AgyHiba
from .beallitas import Beallitas
from .ertelmezo import claude_keres, ert
from .eszkozok import ESZKOZOK, EszkozHiba
from .kapu import Dontes, Kapu, szabaly
from .tar import Tar

naplo = logging.getLogger("alfred")
NAP_MP = 86400
ELOZMENY = 10
CSATORNAK = ("telefon", "gep", "hang")


class Mag:
    def __init__(self, mappa: Path, b: Beallitas | None = None, ora=time.time, agy=None):
        self.mappa, self.b = Path(mappa), b or Beallitas.betolt(Path(mappa))
        self.tar = Tar(self.mappa / "alfred.db", ora)
        self.kapu = Kapu(self.tar, self.b.engedely_perc)
        self.agy = agy or Agy(self.b, self.tar)
        self._sor: queue.Queue[int | None] = queue.Queue()
        self._all = threading.Event()
        self._szalak: list[threading.Thread] = []

    # --- élettartam
    def _felbemaradtak(self) -> None:
        """Leállás közben félbemaradt kérést nem futtatunk újra magunktól, csak jelezzük."""
        n = self.tar.ir("UPDATE uzenet SET allapot='hiba', szoveg='Közben újraindultam. Küldd el újra, kérlek.' "
                        "WHERE allapot='dolgozom'").rowcount
        self.kapu.felbemaradt()
        self.tar.naploz("indulas", verzio=__version__, felbemaradt=n)

    def indit(self) -> None:
        self._felbemaradtak()
        for cel, nev in ((self._dolgozo, "dolgozo"), (self._or, "or")):
            sz = threading.Thread(target=cel, name=nev, daemon=True)
            sz.start()
            self._szalak.append(sz)

    def leall(self) -> None:
        self._all.set()
        self._sor.put(None)
        for sz in self._szalak:
            sz.join(timeout=5)
        self.tar.naploz("leallas")
        self.tar.bezar()

    def _dolgozo(self) -> None:
        while (az := self._sor.get()) is not None:
            try:
                self.feldolgoz(az)
            except Exception:
                naplo.exception("feldolgozási hiba")

    def _or(self) -> None:
        """Percenként: lejárt engedélyek, napi mentés, lomtár ürítése."""
        while not self._all.wait(60):
            try:
                self.karbantart()
            except Exception:
                naplo.exception("karbantartási hiba")

    def karbantart(self) -> None:
        most = self.tar.ora()
        self.kapu.lejarat()
        if most - self.tar.ertek("utolso_mentes", 0) >= NAP_MP:
            mentes.keszit(self.tar, self.mappa, self.b.mentes_darab)
        self.tar.ir("DELETE FROM teendo WHERE torolve IS NOT NULL AND torolve < ?", most - 30 * NAP_MP)
        self.tar.ir("DELETE FROM munkamenet WHERE lejar < ?", most)
        self.tar.ir("DELETE FROM kimeno WHERE ido < ?", most - 90 * NAP_MP)

    # --- üzenetek
    def fogad(self, szoveg: str, csatorna: str = "telefon", agy: str = "auto", kulcs: str | None = None) -> int:
        """Azonnal visszatér a válasz azonosítójával; a munka a háttérben fut.

        Az azonos kulcsú üzenetet (gyenge térerőn újraküldve) csak egyszer dolgozza fel.
        """
        szoveg = szoveg.strip()
        if not szoveg or len(szoveg) > 20000:
            raise ValueError("Az üzenet üres vagy túl hosszú.")
        if csatorna not in CSATORNAK or agy not in ("auto", "helyi", "claude"):
            raise ValueError("Ismeretlen csatorna vagy agy.")
        with self.tar.tranzakcio():
            if kulcs and (regi := self.tar.sor("SELECT id FROM uzenet WHERE kulcs=?", kulcs)):
                return self.tar.sor("SELECT id FROM uzenet WHERE valasz_erre=?", regi["id"])["id"]
            most = self.tar.ora()
            be = self.tar.ir("INSERT INTO uzenet(ido,ki,szoveg,kulcs,csatorna,agy) VALUES(?,?,?,?,?,?)",
                             most, "te", szoveg, kulcs, csatorna, agy).lastrowid
            ki = self.tar.ir("INSERT INTO uzenet(ido,ki,szoveg,allapot,valasz_erre) VALUES(?,?,?,?,?)",
                             most, "alfred", "", "dolgozom", be).lastrowid
        if ert(szoveg):
            self.feldolgoz(ki)  # szabállyal értett kérés nem vár a modell sorára
        else:
            self._sor.put(ki)
        return ki

    def feldolgoz(self, valasz_az: int) -> None:
        be = self.tar.sor("SELECT u.* FROM uzenet u JOIN uzenet v ON v.valasz_erre=u.id WHERE v.id=? AND v.allapot='dolgozom'",
                          valasz_az)
        if not be:
            return
        try:
            szoveg, forras, engedely = self._valasz(be)
            allapot = "kesz"
        except (EszkozHiba, AgyHiba, mentes.MentesHiba) as h:
            szoveg, forras, engedely, allapot = str(h), "szabaly", None, "hiba"
        except Exception:
            naplo.exception("váratlan hiba")
            szoveg, forras, engedely, allapot = "Váratlan hiba történt. A részletek a naplófájlban vannak.", "szabaly", None, "hiba"
        self.tar.ir("UPDATE uzenet SET szoveg=?, forras=?, allapot=?, engedely=?, ido=? WHERE id=?",
                    szoveg, forras, allapot, engedely, self.tar.ora(), valasz_az)

    def _valasz(self, be: dict) -> tuple[str, str, str | None]:
        szandek = ert(be["szoveg"])
        if szandek:
            return self._muvelet(szandek.eszkoz, szandek.parameterek, be["csatorna"])
        kert, kerdes = be["agy"], claude_keres(be["szoveg"])
        if kerdes and kert != "helyi":
            kert = "claude"
        v = self.agy.valaszol(self._elozmeny(be["id"], kerdes or be["szoveg"]), kert)
        self.tar.naploz("valasz", agy=v.forras)
        return v.szoveg + (f"\n\n({v.megjegyzes})" if v.megjegyzes else ""), v.forras, None

    def _elozmeny(self, eddig: int, utolso: str) -> list[dict]:
        """Csak az agyakkal folytatott beszélgetés; a teendőparancsok nem tartoznak rájuk."""
        sorok = self.tar.sorok("SELECT u.ki, u.szoveg FROM uzenet u LEFT JOIN uzenet v ON v.valasz_erre=u.id "
                               "WHERE u.id<? AND CASE u.ki WHEN 'te' THEN v.forras ELSE u.forras END IN ('helyi','claude') "
                               "AND u.allapot='kesz' ORDER BY u.id DESC LIMIT ?", eddig, ELOZMENY)
        elozmeny = [{"role": "user" if s["ki"] == "te" else "assistant", "content": s["szoveg"][:4000]} for s in reversed(sorok)]
        return [*elozmeny, {"role": "user", "content": utolso}]

    # --- műveletek
    def gombbol(self, eszkoz: str, p: dict, csatorna: str) -> dict:
        """A felület gombjai ugyanazon a kapun mennek át, mint a beírt mondat."""
        try:
            szoveg, _, engedely = self._muvelet(eszkoz, p, csatorna)
        except (EszkozHiba, mentes.MentesHiba) as h:
            return {"jo": False, "szoveg": str(h), "engedely": None}
        return {"jo": True, "szoveg": szoveg, "engedely": engedely}

    def _muvelet(self, nev: str, p: dict, csatorna: str) -> tuple[str, str, str | None]:
        e = ESZKOZOK[nev]
        dontes = szabaly(e.kockazat, csatorna)
        if dontes is Dontes.TILOS:
            self.tar.naploz("tiltott", eszkoz=nev, csatorna=csatorna)
            return "Törölni hangból nem lehet. Írd be, és utána hagyd jóvá.", "szabaly", None
        leiras = nev
        if e.elokeszit:
            p, leiras = e.elokeszit(self, p)
        if dontes is Dontes.VAR:
            return f"Jóváhagyást kérek.\n{leiras}", "szabaly", self.kapu.ker(nev, p, leiras, csatorna)
        eredmeny = e.fut(self, p)
        self.tar.naploz("eszkoz", eszkoz=nev)
        return eredmeny, "szabaly", None

    def engedelyez(self, az: str) -> tuple[bool, str]:
        m = self.kapu.enged(az)
        if not m:
            return False, "Ez a kérés már lejárt, vagy döntöttél róla."
        nev, p = m
        try:
            jo, eredmeny = True, ESZKOZOK[nev].fut(self, p)
        except (EszkozHiba, mentes.MentesHiba) as h:
            jo, eredmeny = False, str(h)
        except Exception:
            naplo.exception("engedélyezett művelet hibája")
            jo, eredmeny = False, "A művelet nem sikerült."
        self.kapu.lezar(az, jo, eredmeny)
        self.tar.naploz("eszkoz", eszkoz=nev, engedely=az, jo=jo)
        self._kozol(eredmeny, jo)
        return jo, eredmeny

    def elutasit(self, az: str) -> bool:
        jo = self.kapu.elutasit(az)
        if jo:
            self._kozol("Rendben, nem csináltam semmit.", True)
        return jo

    def _kozol(self, szoveg: str, jo: bool) -> None:
        self.tar.ir("INSERT INTO uzenet(ido,ki,szoveg,forras,allapot) VALUES(?,?,?,?,?)",
                    self.tar.ora(), "alfred", szoveg, "szabaly", "kesz" if jo else "hiba")

    # --- állapot
    def allapot(self) -> list[dict]:
        """Valós mérés, nem kiírt remény: minden sor most ellenőrzött adat."""
        most, ki = self.tar.ora(), []

        def sor(nev, jo, szoveg):
            ki.append({"nev": nev, "jo": jo, "szoveg": szoveg})

        modellek = self.agy.ollama.modellek()
        if modellek is None:
            sor("Helyi modell", False, "az Ollama nem fut")
        elif self.b.helyi_modell not in modellek:
            sor("Helyi modell", False, f"nincs letöltve: {self.b.helyi_modell}")
        else:
            sor("Helyi modell", True, self.b.helyi_modell)
        c = self.agy.claude.allapot()
        sor("Claude", c == "kész", "telepítve" if c == "kész" else c)
        u = self.tar.ertek("utolso_mentes", 0)
        sor("Mentés", most - u < 2 * NAP_MP, time.strftime("%m. %d. %H:%M", time.localtime(u)) if u else "még nincs")
        ep = self.tar.ep() and self.tar.naplo_ep()
        sor("Adattár", ep, "ép" if ep else "sérült, tölts vissza egy mentést")
        szabad = shutil.disk_usage(self.mappa).free / 1e9
        sor("Tárhely", szabad > 5, f"{szabad:.0f} GB szabad")
        return ki
