import http.client
import json
import os
import signal
import socket
import subprocess
import sys
import time
import unittest
from pathlib import Path

from tesztek.segitseg import Alap

GYOKER = Path(__file__).parent.parent


class Inditas(Alap):
    """Valódi folyamatként indítja Alfrédot."""

    def setUp(self):
        super().setUp()
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self.port = s.getsockname()[1]
        (self.mappa / "beallitas.json").write_text(json.dumps(
            {"port": self.port, "ollama_cim": "http://127.0.0.1:9", "claude_parancs": "nincs-ilyen"}), encoding="utf-8")
        self.env = {**os.environ, "ALFRED_ADAT": str(self.mappa), "PYTHONUTF8": "1"}

    def futtat(self, *arg):
        return subprocess.run([sys.executable, "-m", "alfred", *arg], cwd=GYOKER, env=self.env, capture_output=True, encoding="utf-8", timeout=60)

    def var(self, fusson=True, mp=15):
        for _ in range(mp * 10):
            with socket.socket() as s:
                s.settimeout(.3)
                if (s.connect_ex(("127.0.0.1", self.port)) == 0) == fusson:
                    return
            time.sleep(.1)
        self.fail("nem indult el" if fusson else "nem állt le")

    def indit(self, *arg):
        p = subprocess.Popen([sys.executable, "-m", "alfred", *arg], cwd=GYOKER, env=self.env, stderr=subprocess.DEVNULL)
        self.addCleanup(lambda: (p.poll() is None and p.kill(), p.wait(10)))
        self.var()
        return p

    def test_indul_es_szabalyosan_leall(self):
        p = self.indit("--felugyelt")
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        c.request("GET", "/api/en")
        self.assertFalse(json.loads(c.getresponse().read())["bent"])
        c.close()
        self.assertIn("már fut", self.futtat().stdout)
        f = self.futtat("--leallit")
        self.assertIn("leállt", f.stdout)
        self.assertEqual(p.wait(15), 0, "a felügyelő szabályos leállás után nem indít újra")

    @unittest.skipIf(sys.platform == "win32", "a gyerekfolyamat keresése itt POSIX-módon megy")
    def test_osszeomlas_utan_ujraindul(self):
        p = self.indit("--felugyelt")
        gyerek = int(subprocess.run(["pgrep", "-P", str(p.pid)], capture_output=True, text=True).stdout.split()[0])
        os.kill(gyerek, signal.SIGKILL)
        self.var(fusson=False)
        self.var(fusson=True)
        self.assertIn("leállt", self.futtat("--leallit").stdout)
        self.assertEqual(p.wait(15), 0)

    def test_mentes_es_visszatoltes_parancs(self):
        self.assertEqual(self.futtat("--mentes").returncode, 0)
        ut = next((self.mappa / "mentesek").glob("*.zip"))
        f = self.futtat("--visszatolt", str(ut))
        self.assertEqual(f.returncode, 0, f.stderr)
        self.assertIn("Visszatöltve", f.stdout)
        self.assertEqual(self.futtat("--visszatolt", "nincs.zip").returncode, 1)
        self.assertEqual(self.futtat("--allapot").returncode, 2, "hiányzó modellnél nem mond rendben-t")

    def test_futas_kozben_nincs_visszatoltes(self):
        self.futtat("--mentes")
        ut = next((self.mappa / "mentesek").glob("*.zip"))
        self.indit()
        f = self.futtat("--visszatolt", str(ut))
        self.assertEqual(f.returncode, 1)
        self.assertIn("Állítsd le", f.stdout)
