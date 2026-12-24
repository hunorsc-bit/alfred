"""Magyar beszédfelismerés a gépen, a whisper.cpp programmal. A hang nem megy ki, és felismerés után azonnal törlődik."""

from __future__ import annotations

import array
import difflib
import hashlib
import io
import os
import re
import secrets
import subprocess
import sys
import threading
import urllib.request
import wave
import zipfile
from pathlib import Path

RATA, LEGROVIDEBB, LEGHOSSZABB = 16000, 0.3, 30.0
CSEND = 60  # ennél halkabb felvételen nincs beszéd; ilyenkor a felismerő kitalálna valamit
IDOKORLAT = 90
MODELLEK = {  # fájlnév: (rövid név, letöltés, ellenőrző összeg)
    "whisper-small-hu-q8_0.bin": ("gyors, magyarra tanított", "https://huggingface.co/maharg/whisper-small-hu-q8_0.bin/resolve/main/whisper-small-hu-q8_0.bin",
                                  "7c8c70c885d4c1197646eba8d0ee8f5522638769f937ae36d5047b5c9e80a1d4"),
    "ggml-large-v3-turbo-q5_0.bin": ("nagyobb, lassabb, többnyelvű", "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo-q5_0.bin",
                                     "394221709cd5ad1f40c46e6031ca61bce88931e6e088c188294c6d5a55ffa7e2"),
}
PROGRAM = ("https://github.com/ggml-org/whisper.cpp/releases/download/v1.9.2/whisper-bin-x64.zip", "49dcc16de826f20bd53d44f947a1ae49dfa81f86cad67a64d80820cb192d674a")


# Ezt a szövegrészt a felismerő előzménynek veszi, így könnyebben hallja Alfréd szavait.
SZOKINCS = ("Alfréd, új teendő: csavar rendelése. Mik a teendőim? Kész az első. Kész a kettő. Hozd vissza a hármat. Emlékeztess holnap kilenckor, hogy hívjam fel Pétert. "
            "Szólj tíz perc múlva. Mi van ma? Írd be a naptárba. Mutasd a leveleimet. Reggeli lap. Napzáró. Stop.")
OPCIOK = ["-bs", "5", "-nf", "--prompt", SZOKINCS]


class HangHiba(Exception):
    """Emberi nyelvű hiba: ezt látja a felhasználó."""


def _ellenoriz(wav: bytes) -> bytes:
    """Csak ép, 16 kHz-es, egycsatornás felvételt enged tovább, és újraírja a fejlécét."""
    try:
        with wave.open(io.BytesIO(wav)) as w:
            jo, nyers = (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, RATA), w.readframes(int(RATA * LEGHOSSZABB) + 1)
    except (wave.Error, EOFError) as h:
        raise HangHiba("Hibás hangfelvétel.") from h
    hossz = len(nyers) / 2 / RATA
    if not jo or len(nyers) % 2 or hossz > LEGHOSSZABB:
        raise HangHiba("Hibás vagy túl hosszú hangfelvétel.")
    minta = array.array("h", nyers)
    if sys.byteorder == "big":
        minta.byteswap()
    if hossz < LEGROVIDEBB or (sum(x * x for x in minta[::4]) / max(1, len(minta[::4]))) ** .5 < CSEND:
        raise HangHiba("Nem hallottam semmit.")
    ki = io.BytesIO()
    with wave.open(ki, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATA)
        w.writeframes(nyers)
    return ki.getvalue()


def tisztit(szoveg: str) -> str:
    """A felismerő jegyzetei ([zene], (nevetés)) és a mondatvégi pont nélkül: így a parancsszabályok is felismerik."""
    s = " ".join(re.sub(r"\[[^\]]*\]|\([^)]*\)|[♪*]+", " ", szoveg).split())
    mondatok = re.findall(r"[^.!?]+[.!?]*", s)
    # Rövid felvételnél a modell néha megismétli a mondatot: ilyenkor az első kell.
    if len(mondatok) > 1 and all(difflib.SequenceMatcher(None, mondatok[0].strip().lower(), m.strip().lower()).ratio() > .8 for m in mondatok[1:]):
        s = mondatok[0].strip()
    return re.sub(r"(?<=\w)\.$", "", s) if s.count(".") == 1 else s


class Hang:
    def __init__(self, mappa: Path, valasztott: str = ""):
        self.mappa, self.valasztott, self._zar = Path(mappa) / "hang", valasztott, threading.Lock()
        self.opciok = OPCIOK

    def _program(self) -> Path | None:
        return next((p for n in ("whisper-cli.exe", "whisper-cli") if (p := self.mappa / n).is_file()), None)

    def modellek(self) -> list[str]:
        return [n for n in MODELLEK if (self.mappa / n).is_file()]

    def modell(self) -> str:
        van = self.modellek()
        return self.valasztott if self.valasztott in van else van[0] if van else ""

    @staticmethod
    def ablak(mp: float) -> int:
        """A modell alapból 30 másodpercet dolgoz fel; rövid mondatnál a harmada is elég, és jóval gyorsabb."""
        return min(1500, max(512, int(mp * 50) + 150))

    def kesz(self) -> bool:
        return bool(self._program() and self.modellek())

    def atir(self, wav: bytes) -> str:
        """A felvétel szövege. Egyszerre egy felismerés fut; a felvétel fájlja mindenképp törlődik."""
        if not self.kesz():
            raise HangHiba("A magyar hang még nincs telepítve. Indítsd el újra a telepítőt a Legion Gón.")
        adat, jel = _ellenoriz(wav), secrets.token_hex(6)
        be, ki = self.mappa / f"be-{jel}.wav", self.mappa / f"ki-{jel}.txt"
        lista = self.mappa / f"kero-{jel}.txt"
        # A fájlnevek szándékosan ékezet nélküli, rövid nevek a program saját mappájában: a felhasználónév ékezete így nem számít.
        # A kapcsolók fájlból mennek: a Windows a parancssorban elrontaná a magyar betűket.
        kapcsolok = ["-m", self.modell(), "-f", be.name, "-l", "hu", "-t", str(max(2, min(8, (os.cpu_count() or 4) // 2))),
                     "-nt", "-np", "-sns", "-otxt", "-of", ki.stem, "-ac", str(self.ablak(len(adat) / 2 / RATA)), *self.opciok]
        extra = {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {}
        with self._zar:
            try:
                be.write_bytes(adat)
                lista.write_text("\n".join(kapcsolok) + "\n", encoding="utf-8", newline="\n")
                f = subprocess.run([str(self._program()), "@" + lista.name], cwd=self.mappa, capture_output=True, stdin=subprocess.DEVNULL, timeout=IDOKORLAT, **extra)
                nyers = ki.read_text(encoding="utf-8", errors="replace") if f.returncode == 0 and ki.is_file() else None
            except subprocess.TimeoutExpired as h:
                raise HangHiba("A beszédfelismerés túl sokáig tartott.") from h
            except OSError as h:
                raise HangHiba("A beszédfelismerő nem indult el.") from h
            finally:
                for t in (be, ki, lista):
                    t.unlink(missing_ok=True)
        if nyers is None:
            raise HangHiba("A beszédfelismerés nem sikerült.")
        if not re.search(r"\w", szoveg := tisztit(nyers)):
            raise HangHiba("Nem értettem. Mondd el újra, kérlek.")
        return szoveg[:2000]

    # --- telepítés
    def telepit(self, melyik: str, kiir) -> None:
        """Letölti a felismerőt és a modellt. Csak akkor kerül a helyére, ha az ellenőrző összege egyezik."""
        self.mappa.mkdir(parents=True, exist_ok=True)
        if sys.platform == "win32" and not self._program():
            zipfajl = self._letolt(*PROGRAM, "whisper.zip", kiir)
            with zipfile.ZipFile(zipfajl) as z:
                for t in z.infolist():
                    nev = Path(t.filename).name
                    if nev == "whisper-cli.exe" or re.fullmatch(r"(?:whisper|ggml[\w-]*)\.dll", nev):
                        (self.mappa / nev).write_bytes(z.read(t))
            zipfajl.unlink()
        nev, (_, cim, osszeg) = melyik, MODELLEK[melyik]
        if not (self.mappa / nev).is_file():
            self._letolt(cim, osszeg, nev, kiir)
        kiir("A magyar hang kész." if self.kesz() else "A modell megvan, de a whisper-cli program hiányzik.")

    def _letolt(self, cim: str, osszeg: str, nev: str, kiir) -> Path:
        resz, cel, h, db, jelzett = self.mappa / (nev + ".resz"), self.mappa / nev, hashlib.sha256(), 0, 0
        try:
            with urllib.request.urlopen(cim, timeout=60) as v, resz.open("wb") as f:
                teljes = int(v.headers.get("Content-Length") or 0)
                while darab := v.read(1 << 20):
                    f.write(darab)
                    h.update(darab)
                    db += len(darab)
                    if teljes and db * 10 // teljes > jelzett:
                        jelzett = db * 10 // teljes
                        kiir(f"{nev}: {jelzett * 10}%")
            if h.hexdigest() != osszeg:
                raise HangHiba(f"A letöltött fájl nem az, aminek lennie kell, ezért töröltem: {nev}")
            os.replace(resz, cel)
        except OSError as hiba:
            raise HangHiba(f"Nem sikerült letölteni: {nev}") from hiba
        finally:
            resz.unlink(missing_ok=True)
        return cel
