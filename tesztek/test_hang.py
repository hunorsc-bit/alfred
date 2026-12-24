"""Magyar hang: felvétel ellenőrzése, felismerés, „hang” csatorna, „Stop”, letöltés ellenőrző összeggel."""

import array
import hashlib
import http.server
import io
import math
import subprocess
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
import wave
from pathlib import Path
from unittest import mock

from alfred import hang
from alfred.ertelmezo import ert, kimondott
from alfred.hang import Hang, HangHiba, tisztit

from tesztek.segitseg import Alap
from tesztek.test_szerver import PIN, Kiszolgalt

KIS = "whisper-small-hu-q8_0.bin"


def felvetel(mp: float = 1.0, ero: int = 6000, rata: int = 16000, csatorna: int = 1) -> bytes:
    ki = io.BytesIO()
    with wave.open(ki, "wb") as w:
        w.setnchannels(csatorna)
        w.setsampwidth(2)
        w.setframerate(rata)
        w.writeframes(array.array("h", (int(ero * math.sin(i / 9)) for i in range(int(mp * rata * csatorna)))).tobytes())
    return ki.getvalue()


def kesz_hang(mappa: Path) -> Hang:
    h = Hang(mappa)
    h.mappa.mkdir(parents=True)
    for n in ("whisper-cli.exe", KIS):
        (h.mappa / n).write_bytes(b"x")
    return h


def felismero(szoveg: str, latott: list | None = None):
    """A whisper-cli helyett: ellenőrzi, hogy a felvétel ott van, és a kért fájlba írja a szöveget."""
    def fut(parancs, cwd=None, **_):
        parancs = [parancs[0], *(Path(cwd) / parancs[1].removeprefix("@")).read_text(encoding="utf-8").splitlines()]
        with wave.open(str(Path(cwd) / parancs[parancs.index("-f") + 1])) as w:
            assert w.getframerate() == 16000
        if latott is not None:
            latott.append(parancs)
        (Path(cwd) / (parancs[parancs.index("-of") + 1] + ".txt")).write_text(szoveg, encoding="utf-8")
        return subprocess.CompletedProcess(parancs, 0, b"", b"")
    return mock.patch.object(hang.subprocess, "run", fut)


class Felismeres(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.mappa = Path(t.name)

    def test_felismeres_utan_a_felvetel_torlodik(self):
        h, latott = kesz_hang(self.mappa), []
        with felismero(" Új teendő, Péter visszahívása.\n", latott):
            self.assertEqual(h.atir(felvetel()), "Új teendő, Péter visszahívása")
        self.assertEqual(latott[0][latott[0].index("-l") + 1], "hu")
        self.assertEqual(sorted(p.name for p in h.mappa.iterdir()), sorted(["whisper-cli.exe", KIS]))

    def test_rossz_vagy_csendes_felvetel_nem_jut_a_felismerohoz(self):
        h = kesz_hang(self.mappa)
        with mock.patch.object(hang.subprocess, "run", side_effect=AssertionError):
            for wav in (b"nem hang", felvetel(ero=0), felvetel(0.1), felvetel(rata=8000), felvetel(csatorna=2), felvetel(31)):
                self.assertRaises(HangHiba, h.atir, wav)

    def test_hiba_es_idotullepes_utan_sem_marad_felvetel(self):
        h = kesz_hang(self.mappa)
        for hiba in (subprocess.TimeoutExpired("x", 1), OSError()):
            with mock.patch.object(hang.subprocess, "run", side_effect=hiba):
                self.assertRaises(HangHiba, h.atir, felvetel())
        with felismero(" [zene] (nevetés) "):
            self.assertRaises(HangHiba, h.atir, felvetel())
        self.assertEqual(len(list(h.mappa.iterdir())), 2)

    def test_telepites_nelkul_megmondja_mit_kell_tenni(self):
        with self.assertRaisesRegex(HangHiba, "telepítőt"):
            Hang(self.mappa).atir(felvetel())
        self.assertFalse(Hang(self.mappa, "../../titok").kesz())

    def test_tisztitas(self):
        self.assertEqual(tisztit(" [BLANK_AUDIO] Mi van ma? "), "Mi van ma?")
        self.assertEqual(tisztit("Levelek."), "Levelek")
        self.assertEqual(tisztit("Napzáró. Napszáró."), "Napzáró")
        self.assertEqual(tisztit("Írd fel. Holnap is kell."), "Írd fel. Holnap is kell.")

    def test_letoltes_csak_egyezo_osszeggel(self):
        adat = b"modell" * 1000

        class K(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Length", str(len(adat)))
                self.end_headers()
                self.wfile.write(adat)

            def log_message(self, *_):
                pass
        sz = http.server.HTTPServer(("127.0.0.1", 0), K)
        threading.Thread(target=sz.serve_forever, daemon=True).start()
        self.addCleanup(sz.server_close)
        self.addCleanup(sz.shutdown)
        h, cim = kesz_hang(self.mappa), f"http://127.0.0.1:{sz.server_port}/m"
        (h.mappa / KIS).unlink()
        with mock.patch.dict(hang.MODELLEK, {KIS: ("gyors", cim, "0" * 64)}):
            self.assertRaises(HangHiba, h.telepit, KIS, lambda _: None)
        self.assertEqual([p.name for p in h.mappa.iterdir()], ["whisper-cli.exe"])
        with mock.patch.dict(hang.MODELLEK, {KIS: ("gyors", cim, hashlib.sha256(adat).hexdigest())}):
            h.telepit(KIS, lambda _: None)
        self.assertTrue(h.kesz())


class Kimondva(unittest.TestCase):
    def test_kimondott_mondatok(self):
        for mondat, eszkoz in {"Új teendő Péter visszahívása": "teendo.uj", "Kész a kettő": "teendo.kesz", "Töröld a hármat": "teendo.torol",
                               "Emlékeztess holnap kilenckor, hogy hívjam fel az üvegest": "emlekezteto.uj", "Alfréd, stop!": "hang.stop", "Stopp!": "hang.stop", "Mégse": "hang.stop", "Még se": "hang.stop"}.items():
            self.assertEqual(ert(mondat).eszkoz, eszkoz, mondat)
        for mondat in ("elég a pénz erre?", "Kész egy ház?", "új teendők", "hogy áll meg a kocsi?"):
            self.assertIsNone(ert(mondat), mondat)


    def test_felrehallott_szavak(self):
        for hallott, jo in {"Hoszd vissza harmadikat": "Hozd vissza harmadikat", "Emlékeztes holnap kilánckor, hogy hívjam fel az üvegest": "Emlékeztess holnap kilenckor, hogy hívjam fel az üvegest",
                            "Napszáró": "Napzáró", "Írt fel, hogy csavart kell rendelni": "Írd fel, hogy csavart kell rendelni",
                            "Írt be a naptárba Pénteken tíz kor helyszíni felmérés": "Írd be a naptárba Pénteken tízkor helyszíni felmérés", "Szói húsz perc múlva, hogy induljak": "Szólj húsz perc múlva, hogy induljak"}.items():
            self.assertEqual(kimondott(hallott), jo)
        # ami nem lesz tőle parancs, az változatlanul megy a modellhez
        for m in ("Milyen szigetelés kell a falba?", "Készül már a ház?", "A holnapi időjárás milyen lesz?", "Mesélj a teendőkről általában", "Kedves Péter, köszönöm a levelét", "Új teendő hétfői szállítás", "Új teendő a szerdai számla"):
            self.assertEqual(kimondott(m), m)


class Stop(Alap):
    def setUp(self):
        super().setUp()
        self.m = self.mag()

    def mond(self, szoveg: str) -> str:
        return self.m.tar.sor("SELECT szoveg FROM uzenet WHERE id=?", self.m.fogad(szoveg, "hang"))["szoveg"]

    def nyitott(self) -> list[str]:
        return [s["szoveg"] for s in self.m.tar.sorok("SELECT szoveg FROM teendo WHERE kesz IS NULL AND torolve IS NULL ORDER BY id")]

    def test_stop_visszavonja_az_utolsot_es_csak_egyszer(self):
        self.mond("új teendő első")
        self.mond("új teendő második")
        self.assertIn("Visszavontam", self.mond("stop"))
        self.assertEqual(self.nyitott(), ["első"])
        self.assertEqual(self.mond("stop"), "Rendben.")
        self.assertEqual(self.nyitott(), ["első"])
        self.mond("kész az 1")
        self.mond("mégse")
        self.assertEqual(self.nyitott(), ["első"])

    def test_stop_nem_nyul_regebbi_dologhoz(self):
        self.mond("új teendő első")
        self.mond("hány óra van")
        self.assertEqual(self.mond("stop"), "Rendben.")
        self.mond("új teendő második")
        self.ora.t += 31
        self.assertEqual(self.mond("stop"), "Rendben.")
        self.assertEqual(self.nyitott(), ["első", "második"])

    def test_stop_elveti_a_varakozo_kerest_es_a_folyamatban_levot(self):
        self.m.fogad("új teendő első", "gep")
        self.m.fogad("töröld az 1-et", "gep")
        self.assertEqual(self.mond("stop"), "Rendben, nem csináltam semmit.")
        self.assertEqual(self.m.kapu.varok(), [])
        kerdes = self.m.fogad("Milyen fa jó teraszra?", "hang")  # a modell sora itt nem fut, tehát függőben marad
        self.assertEqual(self.mond("állj"), "Megállítottam.")
        self.m.feldolgoz(kerdes)
        self.assertEqual(self.m.tar.sor("SELECT szoveg FROM uzenet WHERE id=?", kerdes)["szoveg"], "Megállítottam.")

    def test_stop_az_iphone_naptarabol_nem_torol_magatol(self):
        self.mond("emlékeztess holnap 9-kor: szerelő")
        self.assertIn("nem szólok", self.mond("stop"))
        self.mond("emlékeztess holnap 10-kor: üveges")
        self.m.tar.ir("UPDATE emlekezteto SET naptar='https://x.icloud.com/a.ics' WHERE torolve IS NULL")
        self.assertIn("csúszkát", self.mond("stop"))
        self.assertEqual([v["eszkoz"] for v in self.m.kapu.varok()], ["emlekezteto.torol"])
        self.assertIsNone(self.m.tar.sor("SELECT torolve FROM emlekezteto ORDER BY id DESC")["torolve"])

    def test_hangbol_torles_nincs(self):
        self.mond("új teendő első")
        self.assertIn("nem lehet", self.mond("töröld az 1-et"))
        self.assertEqual((self.nyitott(), self.m.kapu.varok()), (["első"], []))


class Vegpont(Kiszolgalt):
    def setUp(self):
        super().setUp()
        self.hiv("/api/kezdo", {"pin": PIN})
        self.suti = self.suti_fej.split(";")[0]

    def kuld_hang(self, wav: bytes, fej: dict | None = None):
        k = urllib.request.Request(f"http://localhost:{self.port}/api/hang", wav, {"X-Alfred": "1", "Content-Type": "audio/wav", "Cookie": self.suti, **(fej or {})})
        try:
            with urllib.request.urlopen(k) as v:
                return v.status, v.read().decode()
        except urllib.error.HTTPError as h:
            return h.code, h.read().decode()

    def test_hangbol_uzenet_lesz(self):
        self.m.hang = kesz_hang(self.m.mappa)
        with felismero("Új teendő, csavar rendelése."):
            kod, v = self.kuld_hang(felvetel())
        self.assertEqual(kod, 200, v)
        self.assertEqual(self.m.tar.sor("SELECT csatorna,szoveg FROM uzenet WHERE ki='te' ORDER BY id DESC"), {"csatorna": "hang", "szoveg": "Új teendő, csavar rendelése"})

    def test_vedett_vegpont(self):
        self.assertEqual(self.kuld_hang(felvetel(), {"Cookie": ""})[0], 401)
        self.assertEqual(self.kuld_hang(felvetel(), {"X-Alfred": "0"})[0], 403)
        self.assertEqual(self.kuld_hang(felvetel(), {"Origin": "https://masik.hu"})[0], 403)
        self.assertEqual(self.kuld_hang(b"x")[0], 400)
        self.assertEqual(self.kuld_hang(felvetel())[0], 422)
