"""AI-szakértői rendszer: kiválasztás, munka lépésenként, összegzés, ellenőrzés, leállítás, felület."""

from alfred.agy import AgyHiba, Valasz
from alfred.ertelmezo import ert
from alfred.szakertok import ALAP, SZAKERTO, valaszt
from tesztek.segitseg import Alap


class AlAgy:
    """Az agy helyett: megjegyzi, kit milyen szereppel kérdeztek, és a szerep alapján válaszol."""

    def __init__(self, hibas=(), forras="helyi", ellenor="Rendben."):
        self.hivasok, self.hibas, self.forras, self.ellenor = [], set(hibas), forras, ellenor
        self.most = ""

    def valaszol(self, uzenetek, kert="auto", szerep=""):
        self.hivasok.append((uzenetek[-1]["content"], kert, szerep))
        for k in self.hibas:
            if SZAKERTO[k].szerep in szerep:
                raise AgyHiba(f"{k} nem érhető el")
        if "Ellenőrző vagy" in szerep:
            return Valasz(self.ellenor, self.forras)
        if "szakértőid válaszaiból" in szerep:
            return Valasz("ÖSSZEGZÉS", self.forras)
        return Valasz("szakértői válasz", "helyi" if kert == "helyi" else self.forras)


class Szakertok(Alap):
    def _mag(self, agy):
        m = self.mag()
        m.agy = agy
        return m

    def utolso(self, m):
        return m.tar.sor("SELECT * FROM uzenet ORDER BY id DESC LIMIT 1")

    def test_valasztas(self):
        kik = valaszt("Írj ajánlatlevelet 6 ablakra, és számold ki a bruttó árat 27% áfával")
        self.assertLessEqual(len(kik), 3)
        self.assertTrue({"iro", "szamolo"} <= set(kik), kik)
        self.assertEqual(valaszt("mi a véleményed erről?"), ["elemzo"])
        self.assertEqual(valaszt("valami egészen más"), ["elemzo"])

    def test_parancsok(self):
        jo = {"szakértők: ajánlat 6 ablakra": ("szakertok.munka", "ajánlat 6 ablakra"),
              "Alfréd, add ki a szakértőknek, hogy számolják ki a párkányt": ("szakertok.munka", "számolják ki a párkányt"),
              "kérdezd meg a szakértőket: melyik üveg jobb?": ("szakertok.munka", "melyik üveg jobb?"),
              "hogy állnak a szakértők?": ("szakertok.allapot", None)}
        for mondat, (eszkoz, szoveg) in jo.items():
            with self.subTest(mondat):
                s = ert(mondat)
                self.assertEqual(s.eszkoz, eszkoz)
                if szoveg:
                    self.assertEqual(s.parameterek["szoveg"], szoveg)
        for mondat in ("szakértők nélkül is megy?", "mit gondolnak a szakértők az áfáról?", "szakértők:", "a szakértő szerint jó"):
            with self.subTest(mondat):
                s = ert(mondat)
                self.assertFalse(s and s.eszkoz.startswith("szakertok"), mondat)

    def test_munka_vegig(self):
        m = self._mag(AlAgy(ellenor="1. Hiányzik az ablakok mérete."))
        az, kik = m.szakertok.kiad("ajánlat 6 ablakra, számold ki a bruttó árat", hatter=False)
        m.szakertok.futtat(az)
        munka = m.tar.sor("SELECT * FROM munka WHERE id=?", az)
        self.assertEqual(munka["allapot"], "kesz")
        self.assertIn("ÖSSZEGZÉS", munka["eredmeny"])
        self.assertIn("Hiányzik az ablakok mérete", munka["eredmeny"])
        lepesek = m.tar.sorok("SELECT * FROM munkalepes WHERE munka=? ORDER BY sorszam", az)
        self.assertEqual([l["szakerto"] for l in lepesek], [*kik, "osszegzes", "ellenorzo"])
        self.assertTrue(all(l["allapot"] == "kesz" for l in lepesek))
        # minden szakértő a saját szerepét kapta, az alap szabályokkal együtt
        szerepek = [h[2] for h in m.agy.hivasok[:len(kik)]]
        for k, sz in zip(kik, szerepek):
            self.assertTrue(sz.startswith(ALAP) and SZAKERTO[k].szerep in sz)
        u = self.utolso(m)
        self.assertIn("Kész a szakértői munka", u["szoveg"])
        self.assertIn("a gépen", u["szoveg"])

    def test_rendben_ellenorzes_nem_kerul_bele(self):
        m = self._mag(AlAgy())
        az, _ = m.szakertok.kiad("melyik a jobb, a fa vagy a műanyag ablak?", hatter=False)
        m.szakertok.futtat(az)
        self.assertNotIn("ellenőrző", m.tar.sor("SELECT eredmeny FROM munka WHERE id=?", az)["eredmeny"])

    def test_szamolo_csak_a_gepen(self):
        m = self._mag(AlAgy(forras="claude"))
        az, kik = m.szakertok.kiad("számold ki: 6 ablak, darabja 85 000 Ft nettó, mennyi a bruttó ár?", "auto", hatter=False)
        self.assertIn("szamolo", kik)
        m.szakertok.futtat(az)
        sz = m.tar.sor("SELECT agy FROM munkalepes WHERE munka=? AND szakerto='szamolo'", az)
        self.assertEqual(sz["agy"], "helyi")

    def test_csak_a_gepen_mindenki(self):
        m = self._mag(AlAgy(forras="claude"))
        m.szakertok._indit = lambda: None
        v = self.kerdez(m, "szakértők: csak a gépen, írj ajánlatot 6 ablakra")
        self.assertIn("Kiadtam a munkát", v["szoveg"])
        munka = m.tar.sor("SELECT * FROM munka ORDER BY id DESC LIMIT 1")
        self.assertEqual(munka["kert"], "helyi")

    def test_egy_szakerto_hibas_a_tobbi_dolgozik(self):
        m = self._mag(AlAgy(hibas={"iro"}))
        az, kik = m.szakertok.kiad("írj levelet és számold ki az árat", hatter=False)
        m.szakertok.futtat(az)
        self.assertEqual(m.tar.sor("SELECT allapot FROM munka WHERE id=?", az)["allapot"], "kesz")
        self.assertEqual(m.tar.sor("SELECT allapot FROM munkalepes WHERE munka=? AND szakerto='iro'", az)["allapot"], "hiba")

    def test_mindenki_hibas(self):
        m = self._mag(AlAgy(hibas={"elemzo"}))
        az, _ = m.szakertok.kiad("valami egészen más", hatter=False)
        m.szakertok.futtat(az)
        self.assertEqual(m.tar.sor("SELECT allapot FROM munka WHERE id=?", az)["allapot"], "hiba")
        u = self.utolso(m)
        self.assertEqual(u["allapot"], "hiba")

    def test_leallitas(self):
        m = self._mag(AlAgy())
        az, _ = m.szakertok.kiad("valami egészen más", hatter=False)
        self.assertTrue(m.szakertok.leallit(az))
        m.szakertok.futtat(az)
        self.assertEqual(m.tar.sor("SELECT allapot FROM munka WHERE id=?", az)["allapot"], "megallitva")
        self.assertEqual(m.agy.hivasok, [])
        self.assertFalse(m.szakertok.leallit(az))

    def test_stop_leallitja(self):
        m = self._mag(AlAgy())
        m.szakertok._indit = lambda: None   # ne induljon el a háttérben
        self.kerdez(m, "szakértők: melyik ablak jobb?")
        self.assertEqual(self.kerdez(m, "stop")["szoveg"], "Leállítottam a szakértői munkát.")
        self.assertEqual(m.tar.sor("SELECT allapot FROM munka ORDER BY id DESC LIMIT 1")["allapot"], "megallitva")

    def test_ures_es_hosszu(self):
        m = self._mag(AlAgy())
        for rossz in ("", "x" * 4001):
            v = m.gombbol("szakertok.munka", {"szoveg": rossz}, "telefon")
            self.assertFalse(v["jo"])

    def test_felbemaradt_munka_ujrainditaskor(self):
        m = self._mag(AlAgy())
        az, _ = m.szakertok.kiad("valami", hatter=False)
        from alfred.szakertok import Koordinator
        Koordinator(m)
        self.assertEqual(m.tar.sor("SELECT allapot FROM munka WHERE id=?", az)["allapot"], "megszakadt")

    def test_attekintes_szamol(self):
        m = self._mag(AlAgy())
        az, kik = m.szakertok.kiad("melyik a jobb?", hatter=False)
        m.szakertok.futtat(az)
        a = m.szakertok.attekintes()
        elemzo = next(s for s in a["szakertok"] if s["kulcs"] == "elemzo")
        self.assertEqual(elemzo["db"], 1)
        self.assertEqual(next(s for s in a["szakertok"] if s["kulcs"] == "iro")["db"], 0)
        self.assertEqual(a["munkak"][0]["lepesek"][-2]["nev"], "Alfréd összegzése")

    def test_allapot_parancs(self):
        m = self._mag(AlAgy())
        self.assertIn("Még nem adtam ki", self.kerdez(m, "hogy állnak a szakértők?")["szoveg"])
        az, _ = m.szakertok.kiad("melyik a jobb?", hatter=False)
        m.szakertok.futtat(az)
        self.assertIn("kész", self.kerdez(m, "szakértői munkák")["szoveg"])

    def test_regebbi_adattar_is_indul(self):
        """Visszaállás után a régebbi program is elindul az újabb adattáron."""
        m = self._mag(AlAgy())
        m.tar.ir("PRAGMA user_version=99")
        m.tar.bezar()
        from alfred.tar import Tar
        t = Tar(self.mappa / "alfred.db")
        self.addCleanup(t.bezar)
        self.assertIsNotNone(t.sor("SELECT COUNT(*) db FROM munka"))
