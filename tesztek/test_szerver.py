import http.client
import json
import threading
from pathlib import Path
from unittest import mock

from alfred.szerver import LEALLITO, Kiszolgalo
from tesztek.segitseg import Alap

PIN = "271828"


class Kiszolgalt(Alap):
    """Futó kiszolgáló és egy egyszerű kérésküldő."""

    def setUp(self):
        super().setUp()
        self.m = self.mag()
        self.k = Kiszolgalo(self.m, 0)
        self.port = self.k.server_port
        threading.Thread(target=self.k.serve_forever, kwargs={"poll_interval": .05}, daemon=True).start()
        self.addCleanup(self.k.server_close)
        self.addCleanup(self.k.shutdown)
        self.suti = None

    def hiv(self, ut, test=None, fej=None, gazda=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        f = {"Host": gazda or f"localhost:{self.port}", "X-Alfred": "1"}
        if self.suti:
            f["Cookie"] = self.suti
        f.update(fej or {})
        f = {k: v for k, v in f.items() if v is not None}
        c.request("GET" if test is None else "POST", ut, None if test is None else json.dumps(test), f)
        v = c.getresponse()
        torzs = v.read()
        c.close()
        if v.getheader("Set-Cookie"):
            self.suti_fej = v.getheader("Set-Cookie")
        return v.status, (json.loads(torzs) if "json" in (v.getheader("Content-Type") or "") else torzs), v


class Szerver(Kiszolgalt):
    def belep(self):
        self.assertEqual(self.hiv("/api/kezdo", {"pin": PIN})[0], 200)
        self.suti = self.suti_fej.split(";")[0]

    def test_belepes_nelkul_semmi(self):
        for ut in ("/api/uzenetek", "/api/teendok", "/api/hud", "/api/ma", "/api/levelek", "/api/level/1", "/api/admin"):
            self.assertEqual(self.hiv(ut)[0], 401)
        for ut in ("/api/uzenet", "/api/teendo", "/api/beallitas", "/api/engedely/0123456789abcdef", "/api/admin/kulcs", "/api/admin/gmail", "/api/level/kuld", "/api/frissit"):
            self.assertEqual(self.hiv(ut, {})[0], 401)

    def test_elso_pin_csak_a_gepen(self):
        self.assertEqual(self.hiv("/api/kezdo", {"pin": PIN}, gazda="legion.minta.ts.net")[0], 403)
        self.assertEqual(self.hiv("/api/kezdo", {"pin": PIN}, {"X-Forwarded-For": "100.1.1.1"})[0], 403)
        self.assertEqual(self.hiv("/api/kezdo", {"pin": "123456"})[0], 400)
        self.assertEqual(self.hiv("/api/kezdo", {"pin": "111111"})[0], 400)
        self.belep()
        self.assertEqual(self.hiv("/api/kezdo", {"pin": "314159"})[0], 403, "a PIN így nem írható felül")

    def test_zar_rossz_pin_utan(self):
        self.belep()
        self.suti = None
        for _ in range(5):
            self.assertEqual(self.hiv("/api/belepes", {"pin": "000001"})[0], 401)
        self.assertEqual(self.hiv("/api/belepes", {"pin": PIN})[0], 429)
        self.ora.t += 61
        self.assertEqual(self.hiv("/api/belepes", {"pin": PIN})[0], 200)

    def test_idegen_oldal_nem_kuldhet(self):
        self.belep()
        self.assertEqual(self.hiv("/api/uzenet", {"szoveg": "mentés"}, {"X-Alfred": None})[0], 403)
        self.assertEqual(self.hiv("/api/uzenet", {"szoveg": "mentés"}, {"Origin": "https://gonosz.hu"})[0], 403)
        self.assertEqual(self.hiv("/api/en", gazda="gonosz.hu")[0], 403)

    def test_suti_vedett(self):
        self.belep()
        self.assertIn("HttpOnly", self.suti_fej)
        self.assertIn("SameSite=Strict", self.suti_fej)
        self.hiv("/api/belepes", {"pin": PIN}, {"X-Forwarded-Proto": "https"}, gazda="legion.minta.ts.net")
        self.assertIn("Secure", self.suti_fej)

    def test_teljes_ut(self):
        self.belep()
        self.hiv("/api/uzenet", {"szoveg": "új teendő: ablakminta"})
        kod, v, _ = self.hiv("/api/teendo", {"muvelet": "torol", "szam": 1})
        self.assertEqual((kod, v["jo"]), (200, True))
        self.assertEqual(len(self.hiv("/api/teendok")[1]["teendok"]), 1, "jóváhagyásig megmarad")
        sorok = self.hiv("/api/uzenetek")[1]
        self.assertEqual(sorok["engedelyek"][0]["id"], v["engedely"])
        self.assertTrue(self.hiv("/api/engedely/" + v["engedely"], {"dontes": "igen"})[1]["jo"])
        self.assertEqual(self.hiv("/api/teendok")[1]["teendok"], [])

    def test_kilepes(self):
        self.belep()
        self.hiv("/api/kilepes", {})
        self.assertEqual(self.hiv("/api/teendok")[0], 401)

    def test_fajlok(self):
        kod, torzs, v = self.hiv("/")
        self.assertEqual(kod, 200)
        self.assertIn("default-src 'none'", v.getheader("Content-Security-Policy"))
        for ut in ("/../szerver.py", "/%2e%2e/szerver.py", "/..%2fmag.py", "/nincs.js"):
            self.assertEqual(self.hiv(ut)[0], 404, ut)

    def test_hibas_keresek(self):
        self.belep()
        self.assertEqual(self.hiv("/api/uzenet", {"szoveg": "  "})[0], 400)
        self.assertEqual(self.hiv("/api/uzenet", {"szoveg": "a", "agy": "mas"})[0], 400)
        self.assertEqual(self.hiv("/api/teendo", {"muvelet": "kesz", "szam": "1"})[0], 400)
        self.assertEqual(self.hiv("/api/teendo", {"muvelet": "minden"})[0], 400)
        self.assertEqual(self.hiv("/api/uzenet", ["lista"])[0], 400)

    def test_beallitas(self):
        self.belep()
        v = self.hiv("/api/beallitas", {"nev": " Teszt ", "vedett_nevek": ["Kiss Anna", ""], "port": 1, "claude_parancs": "calc"})[1]
        self.assertEqual(sorted(v["valtozott"]), ["nev", "vedett_nevek"])
        self.assertEqual((self.m.b.port, self.m.b.vedett_nevek), (8790, ["Kiss Anna"]))
        self.assertTrue((self.mappa / "beallitas.json").exists())

    def test_leallit_akkor_is_ha_a_jelfajlt_meg_fogja_valaki(self):
        """Windowson a frissen létrehozott jelfájl törlése elsőre elbukhat; ettől a kiszolgáló nem omolhat össze."""
        k = Kiszolgalo(self.m, 0)
        self.addCleanup(k.server_close)
        hibak, eredeti = [], Path.unlink

        def torol(ut, **p):
            if ut.name == LEALLITO and len(hibak) < 2:
                hibak.append(ut)
                raise PermissionError("foglalt")
            return eredeti(ut, **p)

        ki = []
        sz = threading.Thread(target=lambda: ki.append(k.serve_forever(poll_interval=.05)), daemon=True)
        self.k.shutdown()  # a közös kiszolgáló ne vigye el a jelfájlt
        with mock.patch.object(Path, "unlink", torol):
            sz.start()
            (self.m.mappa / LEALLITO).touch()
            sz.join(5)
        self.assertEqual((len(hibak), ki, sz.is_alive()), (2, [None], False))


class FrissitesVegpont(Kiszolgalt):
    belep = Szerver.belep

    def test_frissites(self):
        self.assertEqual(self.hiv("/api/frissites")[0], 401)
        for ut in ("/api/frissites/keres", "/api/frissites/telepit", "/api/frissites/vissza"):
            self.assertEqual(self.hiv(ut, {})[0], 401)
        self.belep()
        kod, v, _ = self.hiv("/api/frissites")
        self.assertEqual(kod, 200)
        self.assertEqual((v["kereses"], v["auto"]), (True, False))
        self.assertNotIn("zip", v)
        kod, v, _ = self.hiv("/api/frissites/telepit", {})
        self.assertEqual(kod, 200)
        self.assertFalse(v["jo"])
        self.assertIn("Nincs telepíthető", v["szoveg"])
        self.assertEqual(self.hiv("/api/frissites/torol", {})[0], 404)


class SzakertoVegpont(Kiszolgalt):
    belep = Szerver.belep

    def test_szakertok(self):
        self.assertEqual(self.hiv("/api/szakertok")[0], 401)
        self.assertEqual(self.hiv("/api/szakertok/munka", {})[0], 401)
        self.belep()
        kod, v, _ = self.hiv("/api/szakertok")
        self.assertEqual(kod, 200)
        self.assertEqual(len(v["szakertok"]), 6)
        self.m.szakertok._indit = lambda: None
        kod, v, _ = self.hiv("/api/szakertok/munka", {"szoveg": "melyik ablak jobb?", "agy": "helyi"})
        self.assertTrue(v["jo"], v)
        self.assertEqual(self.hiv("/api/szakertok/munka", {"szoveg": "x", "agy": "kulso"})[0], 400)
        az = self.m.tar.sor("SELECT id FROM munka")["id"]
        self.assertTrue(self.hiv("/api/szakertok/leallit", {"az": az})[1]["jo"])
        self.assertFalse(self.hiv("/api/szakertok/leallit", {"az": az})[1]["jo"])
