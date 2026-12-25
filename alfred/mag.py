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
from .hang import Hang
from .kapu import Dontes, Kapu, Kockazat, szabaly
from .merok import GORBE_LEPES, Merok
from .naptar import Naptar, NaptarHiba
from .posta import Posta, PostaHiba
from .tar import Tar
from .titok import Titkok

naplo = logging.getLogger("alfred")
NAP_MP = 86400
ELOZMENY = 10
STOP_MP = 30
CSATORNAK = ("telefon", "gep", "hang")


class Mag:
    def __init__(self, mappa: Path, b: Beallitas | None = None, ora=time.time, agy=None):
        self.mappa, self.b = Path(mappa), b or Beallitas.betolt(Path(mappa))
        self.tar = Tar(self.mappa / "alfred.db", ora)
        self.kapu = Kapu(self.tar, self.b.engedely_perc)
        self.agy = agy or Agy(self.b, self.tar)
        self.titkok = Titkok(self.mappa)
        self.naptar, self.posta = Naptar(self.tar, self.titkok), Posta(self.tar, self.titkok)
        self.hang = Hang(self.mappa, self.b.hang_modell)
        self.munkas = Munkas(self)
        self._frissit = threading.Event()
        self._szal, self._vissza = threading.local(), (0, None)
        self.merok, self.indult = Merok(self.mappa), self.tar.ora()
        self._rendszer: list[dict] | None = None
        self._ep: tuple[float, bool] = (0.0, True)
        self._sor: queue.Queue[int | None] = queue.Queue()
        self._all = threading.Event()
        self._szalak: list[threading.Thread] = []
        self.frissito = frissito.Frissito(self.mappa, self.b.port)
        self.iratok = iratok.Iratok(self)

    # --- élettartam
    def _felbemaradtak(self) -> None:
        """Leállás közben félbemaradt kérést nem futtatunk újra magunktól, csak jelezzük."""
        n = self.tar.ir("UPDATE uzenet SET allapot='hiba', szoveg='Közben újraindultam. Küldd el újra, kérlek.' "
                        "WHERE allapot='dolgozom'").rowcount
        self.kapu.felbemaradt()
        self.munkas.felbemaradtak()
        self.tar.naploz("indulas", verzio=__version__, felbemaradt=n)
        if e := self.frissito.eredmeny():
            self.kozol(str(e.get("szoveg") or "A frissítés véget ért.")[:500], bool(e.get("jo")))
            self.tar.naploz("frissites_eredmeny", jo=bool(e.get("jo")), verzio=str(e.get("verzio", ""))[:20])

    def indit(self) -> None:
        self._felbemaradtak()
        for cel, nev in ((self._dolgozo, "dolgozo"), (self._or, "or"), (self._szinkron, "szinkron"), (self.munkas.ciklus, "munka"), (self._frissites, "frissites"), (self.iratok.ciklus, "iratok")):
            sz = threading.Thread(target=cel, name=nev, daemon=True)
            sz.start()
            self._szalak.append(sz)

    def leall(self) -> None:
        self._all.set()
        self._frissit.set()
        self._sor.put(None)
        self.munkas.sorba(None)
        self.iratok.leall()
        for sz in self._szalak:
            sz.join(timeout=5)
        self.tar.naploz("leallas")
        self.iratok.bezar()
        self.tar.bezar()

    def _dolgozo(self) -> None:
        while (az := self._sor.get()) is not None:
            try:
                self.feldolgoz(az)
            except Exception:
                naplo.exception("feldolgozási hiba")

    def _or(self) -> None:
        """Tíz másodpercenként egy mérés a HUD görbéihez; percenként karbantartás és rendszerellenőrzés."""
        kor = 0
        while True:
            try:
                self.merok.minta()
                if kor % 6 == 0:
                    if kor:
                        self.karbantart()
                    napi.esedekes(self)
                    fejlesztes.atvesz(self)
                    self._rendszer = self.allapot(friss=False)
            except Exception:
                naplo.exception("karbantartási hiba")
            kor += 1
            if self._all.wait(GORBE_LEPES):
                return

    def frissit_most(self) -> None:
        self._frissit.set()

    def _szinkron(self) -> None:
        """Ötpercenként, vagy kérésre azonnal: naptár és levelek a helyi gyorstárba. A hiba az Értesítéseknél látszik."""
        while not self._all.is_set():
            self._frissit.clear()
            self.szinkron()
            self._frissit.wait(300)

    def _frissites(self) -> None:
        """Két perccel indulás után, majd félóránként: van-e új kiadás a GitHubon (lásd frissito.py)."""
        varj = 120
        while not self._all.wait(varj):
            try:
                self.frissito.kor(self)
            except Exception:
                naplo.exception("frissítési hiba")
            varj = 1800

    def szinkron(self) -> None:
        tol = napi.nap_hatarai(self.tar.ora())[0]
        for mi in (lambda: self.naptar.frissit(tol - 38 * NAP_MP, tol + 100 * NAP_MP), self.posta.frissit):  # a havi naptárhoz is elég
            try:
                mi()
            except (NaptarHiba, PostaHiba) as h:
                naplo.warning("szinkron: %s", h)
            except Exception:
                naplo.exception("szinkronhiba")

    def karbantart(self) -> None:
        most = self.tar.ora()
        self.kapu.lejarat()
        if most - self.tar.ertek("utolso_mentes", 0) >= NAP_MP:
            mentes.keszit(self.tar, self.mappa, self.b.mentes_darab)
        self.tar.ir("DELETE FROM teendo WHERE torolve IS NOT NULL AND torolve < ?", most - 30 * NAP_MP)
        magan.karbantart(self)
        ceg.TAR.karbantart(self)
        projekt.TAR.karbantart(self)
        self.iratok.karbantart()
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
        self._szal.valasz = valasz_az
        szakerto, bizalmas = "", False
        try:
            szoveg, forras, engedely, szakerto, bizalmas = self._valasz(be)
            allapot = "kesz"
        except (EszkozHiba, AgyHiba, mentes.MentesHiba) as h:
            szoveg, forras, engedely, allapot = str(h), "szabaly", None, "hiba"
        except Exception:
            naplo.exception("váratlan hiba")
            szoveg, forras, engedely, allapot = "Váratlan hiba történt. A részletek a naplófájlban vannak.", "szabaly", None, "hiba"
        self.tar.ir("UPDATE uzenet SET szoveg=?, forras=?, allapot=?, engedely=?, szakerto=?, bizalmas=?, ido=? WHERE id=? AND allapot='dolgozom'",
                    szoveg, forras, allapot, engedely, szakerto, int(bizalmas), self.tar.ora(), valasz_az)
        if bizalmas:  # a kérdés is ide tartozik: egyik sem mehet ki később előzményként
            self.tar.ir("UPDATE uzenet SET bizalmas=1 WHERE id=?", be["id"])

    def _valasz(self, be: dict) -> tuple[str, str, str | None, str, bool]:
        szandek = ert(be["szoveg"])
        if szandek:
            return *self._muvelet(szandek.eszkoz, szandek.parameterek, be["csatorna"]), "", False
        kert, kerdes = be["agy"], claude_keres(be["szoveg"])
        if kerdes and kert != "helyi":
            kert = "claude"
        kerdes = kerdes or be["szoveg"]
        if nevvel := szakertok.megszolitott(kerdes):
            ki, kerdes = nevvel
        else:
            ki = szakertok.valaszt(kerdes)
        v, sajat = szakertok.kerdez(self, ki, self._elozmeny(be["id"], kerdes), kert)
        self.tar.naploz("valasz", agy=v.forras, szakerto=ki)
        return v.szoveg + (f"\n\n({v.megjegyzes})" if v.megjegyzes else ""), v.forras, None, ki, sajat or be["agy"] == "helyi"

    def _elozmeny(self, eddig: int, utolso: str) -> list[dict]:
        """Csak az agyakkal folytatott beszélgetés; a teendőparancsok nem tartoznak rájuk."""
        sorok = self.tar.sorok("SELECT u.ki, u.szoveg, u.bizalmas FROM uzenet u LEFT JOIN uzenet v ON v.valasz_erre=u.id "
                               "WHERE u.id<? AND CASE u.ki WHEN 'te' THEN v.forras ELSE u.forras END IN ('helyi','claude') "
                               "AND u.allapot='kesz' ORDER BY u.id DESC LIMIT ?", eddig, ELOZMENY)
        elozmeny = [{"role": "user" if s["ki"] == "te" else "assistant", "content": s["szoveg"][:4000], "bizalmas": s["bizalmas"]} for s in reversed(sorok)]
        return [*elozmeny, {"role": "user", "content": utolso}]

    # --- „Stop”: mindig a legutóbbi dologra vonatkozik
    def visszavonhato(self, vissza) -> None:
        """Egy művelet itt hagyja, hogyan lehet visszacsinálni. Csak a következő üzenetig és legfeljebb fél percig él."""
        self._vissza = (getattr(self._szal, "valasz", 0), vissza)

    def stop(self) -> str:
        e = self.tar.sor("SELECT id,ido,allapot,engedely FROM uzenet WHERE ki='alfred' AND id<(SELECT MAX(id) FROM uzenet) ORDER BY id DESC LIMIT 1")
        if not e:
            return "Rendben."
        if self.tar.ir("UPDATE uzenet SET szoveg='Megállítottam.', forras='szabaly', allapot='kesz' WHERE id=? AND allapot='dolgozom'", e["id"]).rowcount:
            return "Megállítottam."
        if self.tar.ora() - e["ido"] > STOP_MP:
            return "Rendben."
        if e["engedely"] and self.kapu.elutasit(e["engedely"]):
            return "Rendben, nem csináltam semmit."
        (az, vissza), self._vissza = self._vissza, (0, None)
        return vissza() if vissza and az == e["id"] else "Rendben."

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
            mit = "Frissíteni" if e.kockazat is Kockazat.RENDSZER else "Törölni"
            return f"{mit} hangból nem lehet. Írd be, és utána hagyd jóvá.", "szabaly", None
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
        self.kozol(eredmeny, jo)
        return jo, eredmeny

    def elutasit(self, az: str) -> bool:
        jo = self.kapu.elutasit(az)
        if jo:
            self.kozol("Rendben, nem csináltam semmit.")
        return jo

    def kerdez_engedely(self, eszkoz: str, p: dict, leiras: str) -> str:
        """Alfréd magától kér jóváhagyást (például frissítéshez): üzenet csúszkával, ugyanazon a kapun át."""
        az = self.kapu.ker(eszkoz, p, leiras, "gep")
        self.tar.ir("INSERT INTO uzenet(ido,ki,szoveg,forras,allapot,engedely) VALUES(?,?,?,?,?,?)",
                    self.tar.ora(), "alfred", f"Jóváhagyást kérek.\n{leiras}", "szabaly", "kesz", az)
        return az

    def kozol(self, szoveg: str, jo: bool = True) -> None:
        self.tar.ir("INSERT INTO uzenet(ido,ki,szoveg,forras,allapot) VALUES(?,?,?,?,?)",
                    self.tar.ora(), "alfred", szoveg, "szabaly", "kesz" if jo else "hiba")

    # --- állapot
    def allapot(self, friss: bool = True) -> list[dict]:
        """Valós mérés, nem kiírt remény. Az adattár teljes átnézése drága, a HUD-nak elég tízpercenként."""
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
        if friss or most - self._ep[0] > 600:
            self._ep = (most, self.tar.ep() and self.tar.naplo_ep())
        ep = self._ep[1]
        sor("Adattár", ep, ("ép" + (", egy újabb Alfréd is használta" if self.tar.sema_ujabb else "")) if ep else "sérült, tölts vissza egy mentést")
        for kulcs, nev in (("gmail", "Gmail"), ("icloud", "iPhone-naptár")):
            if f := self.tar.ertek(kulcs):
                sor(nev, not f["hiba"], f["hiba"] or "bekötve")
        szabad = shutil.disk_usage(self.mappa).free / 1e9
        sor("Tárhely", szabad > 5, f"{szabad:.0f} GB szabad")
        return ki

    def hud(self) -> dict:
        """Minden, amit a HUD kirajzol: mért vagy a saját adattárból megszámolt érték."""
        if self._rendszer is None:
            self._rendszer = self.allapot(friss=False)
        most = self.tar.ora()
        ma = time.mktime((*time.localtime(most)[:3], 0, 0, 0, 0, 0, -1))
        aktivitas = [0] * 48
        for s in self.tar.sorok("SELECT ido FROM naplo WHERE ido>=?", ma):
            t = time.localtime(s["ido"])
            aktivitas[t.tm_hour * 2 + t.tm_min // 30] += 1
        agyak = {n: {"db": 0, "atlag": None} for n in ("szabaly", "helyi", "claude")}
        for s in self.tar.sorok("SELECT v.forras, COUNT(*) db, AVG(v.ido-u.ido) atlag FROM uzenet v JOIN uzenet u ON v.valasz_erre=u.id "
                                "WHERE v.ido>=? AND v.allapot='kesz' GROUP BY v.forras", ma):
            agyak[s["forras"]] = {"db": s["db"], "atlag": round(s["atlag"], 2)}
        return {
            "most": most, "indult": self.indult, "gep": self.merok.most(), "rendszer": self._rendszer,
            "aktivitas": aktivitas, "agyak": agyak,
            "esemenyek": [e for e in self.naptar.esemenyek(*napi.nap_hatarai(most)) if not e["egesz_nap"]]
            + [{"cim": x["szoveg"], "kezd": x["mikor"], "veg": x["mikor"]} for x in napi.emlekeztetok(self, napi.nap_hatarai(most)[1])],
            "kimeno": self.tar.sor("SELECT COUNT(*) db, COALESCE(SUM(kitakart),0) kitakart FROM kimeno WHERE ido>=?", ma),
            "szakertok": {s["szakerto"]: s["db"] for s in self.tar.sorok(
                "SELECT szakerto, COUNT(*) db FROM (SELECT szakerto FROM uzenet WHERE ido>=? AND ki='alfred' AND allapot='kesz' AND forras IN ('helyi','claude') "
                "UNION ALL SELECT szakerto FROM kartyalepes WHERE kesz>=?) GROUP BY szakerto", ma, ma)},
            "munkak": {s["allapot"]: s["db"] for s in self.tar.sorok("SELECT allapot, COUNT(*) db FROM feladatkartya WHERE torolve IS NULL GROUP BY allapot")},
            "teendok": self.tar.sor("SELECT COALESCE(SUM(kesz IS NULL),0) nyitott, COALESCE(SUM(kesz>=?),0) ma_kesz "
                                    "FROM teendo WHERE torolve IS NULL", ma),
            "kozpont": {"gmail": bool(self.tar.ertek("gmail")), "icloud": bool(self.tar.ertek("icloud")), "olvasatlan": len(self.posta.levelek()),
                        "reggeli": self.b.reggeli_ora, "napzaro": self.b.napzaro_ora, "mentes": self.tar.ertek("utolso_mentes", 0), "hang": self.hang.kesz(),
                        "ceg": ceg.allas(self), "projekt": projekt.allas(self), "irat": self.iratok.allapot()["db"]},
        }


from . import ceg, fejlesztes, frissito, iratok, kereses, magan, napi, projekt, szakertok  # noqa: E402, F401  (az eszközeik itt regisztrálnak; a Mag típust használják)
from .munka import Munkas  # noqa: E402
