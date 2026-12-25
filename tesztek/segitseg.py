"""Közös tesztsegédek: vezérelhető óra, ál-Ollama és ál-Claude. Valódi hálózat és modell nem kell."""

import json
import os
import stat
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from alfred.beallitas import Beallitas
from alfred.mag import Mag


class Ora:
    def __init__(self, t=1_798_100_000.0):
        self.t = t

    def __call__(self):
        return self.t


class AlOllama:
    """Az Ollama két végpontját utánozza, és megjegyzi, mit kapott."""

    def __init__(self, valasz="helyi válasz", modellek=("qwen3.5:4b",), kod=200):
        self.valasz, self.modellek, self.kod, self.kapott = valasz, modellek, kod, []
        kulso = self

        class K(BaseHTTPRequestHandler):
            def log_message(self, *_): pass

            def _ki(self, kod, adat):
                t = json.dumps(adat).encode()
                self.send_response(kod)
                self.send_header("Content-Length", str(len(t)))
                self.end_headers()
                self.wfile.write(t)

            def do_GET(self):
                self._ki(200, {"models": [{"name": m} for m in kulso.modellek]})

            def do_POST(self):
                kulso.kapott.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                v = kulso.valasz(kulso.kapott[-1]) if callable(kulso.valasz) else kulso.valasz
                self._ki(kulso.kod, {"message": {"content": v}, "eval_count": 10, "eval_duration": 5 * 10**8})

        self.szerver = ThreadingHTTPServer(("127.0.0.1", 0), K)
        self.cim = f"http://127.0.0.1:{self.szerver.server_port}"
        threading.Thread(target=self.szerver.serve_forever, daemon=True).start()

    def bezar(self):
        self.szerver.shutdown()
        self.szerver.server_close()


def al_claude(mappa: Path, valasz="Claude válasza", hiba=False, kod=0) -> str:
    """Futtatható ál-Claude: elmenti a paramétereket, a bemenetet és a környezetet, majd a dokumentált JSON-t adja vissza."""
    naplo, szkript = mappa / "claude-hivas.json", mappa / "al_claude.py"
    szkript.write_text(
        "import json,os,sys\n"
        "be=sys.stdin.buffer.read().decode('utf-8')\n"
        f"open({str(naplo)!r},'w',encoding='utf-8').write(json.dumps({{'arg':sys.argv[1:],'be':be,'env':dict(os.environ),'cwd':os.getcwd()}}))\n"
        f"v={valasz!r}\n"
        "v=v.replace('{BE}',be)\n"
        f"sys.stdout.buffer.write(json.dumps({{'type':'result','subtype':'success','is_error':{hiba!r},'result':v}}).encode())\n"
        f"sys.exit({kod})\n", encoding="utf-8")
    if sys.platform == "win32":
        ut = mappa / "claude.cmd"
        ut.write_text(f'@"{sys.executable}" "{szkript}" %*\n', encoding="utf-8")
    else:
        ut = mappa / "claude"
        ut.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{szkript}" "$@"\n', encoding="utf-8")
        ut.chmod(ut.stat().st_mode | stat.S_IXUSR)
    return str(ut)


class Alap(unittest.TestCase):
    def setUp(self):
        self._ideigl = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.mappa = Path(self._ideigl.name)
        self.ora = Ora()
        self.addCleanup(self._ideigl.cleanup)

    def mag(self, **beall) -> Mag:
        beall.setdefault("ollama_cim", "http://127.0.0.1:9")   # itt nincs semmi: az Ollama „nem fut”
        beall.setdefault("claude_parancs", str(self.mappa / "nincs-ilyen"))
        m = Mag(self.mappa, Beallitas(**beall), self.ora)
        self.addCleanup(m.tar.bezar)
        self.addCleanup(m.iratok.bezar)
        return m

    def ollama(self, **k) -> AlOllama:
        o = AlOllama(**k)
        self.addCleanup(o.bezar)
        return o

    def kerdez(self, m: Mag, szoveg: str, **k) -> dict:
        az = m.fogad(szoveg, **k)
        m.feldolgoz(az)
        return m.tar.sor("SELECT * FROM uzenet WHERE id=?", az)

    def claude_hivas(self) -> dict | None:
        ut = self.mappa / "claude-hivas.json"
        return json.loads(ut.read_text(encoding="utf-8")) if ut.exists() else None


os.environ.pop("ALFRED_ADAT", None)
