"""A két agy. Helyben az Ollama dolgozik; nehezebb feladatnál a Claude segít a saját előfizetéseddel.

Egyik modell sem kap eszközt: csak szöveget ír. Műveletet kizárólag Alfréd szabályai indíthatnak.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from dataclasses import dataclass

from .beallitas import Beallitas
from .szuro import Kitakaro
from .tar import Tar

SZEREP = (
    "Alfréd vagy, a felhasználó magyar asszisztense. Magyarul, tömören, tegezve válaszolj, egyszerű szöveggel, Markdown-jelek nélkül. "
    "Amit nem tudsz biztosan, arról mondd meg, hogy nem tudod. "
    "Most csak beszélgetni tudsz: teendőt nem veszel fel, levelet nem küldesz, naptárt nem látsz, és ilyet nem is állítasz magadról. "
    "Ha ilyet kérnek, mondd meg, hogy teendőt így lehet felvenni: új teendő, kettőspont, majd a szöveg. "
    "A szögletes zárójeles jelölők, mint az ÖSSZEG_1, kitakart adatok: változtatás nélkül használd őket."
)


class AgyHiba(Exception):
    """Emberi nyelvű hiba, amit a felület is megmutathat."""


@dataclass
class Valasz:
    szoveg: str
    forras: str            # helyi | claude
    megjegyzes: str = ""


class Ollama:
    def __init__(self, b: Beallitas):
        self.b = b

    def _hiv(self, ut: str, test: dict | None = None, ido: float = 5) -> dict:
        keres = urllib.request.Request(self.b.ollama_cim + ut, headers={"Content-Type": "application/json"},
                                       data=json.dumps(test).encode() if test is not None else None)
        # A gépen belüli hívás soha ne menjen proxyn át.
        nyito = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with nyito.open(keres, timeout=ido) as v:
            return json.loads(v.read())

    def modellek(self) -> list[str] | None:
        """A letöltött modellek; None, ha az Ollama nem fut."""
        try:
            return [m["name"] for m in self._hiv("/api/tags", ido=3).get("models", [])]
        except (OSError, ValueError, KeyError):
            return None

    def valaszol(self, uzenetek: list[dict], modell: str | None = None, szerep: str = SZEREP) -> tuple[str, dict]:
        modell = modell or self.b.helyi_modell
        try:
            v = self._hiv("/api/chat", {
                "model": modell, "stream": False, "think": False, "keep_alive": "10m",
                "options": {"num_ctx": self.b.helyi_kontextus, "temperature": 0.4},
                "messages": [{"role": "system", "content": szerep}, *({"role": u["role"], "content": u["content"]} for u in uzenetek)]}, self.b.helyi_idokorlat)
        except urllib.error.HTTPError as h:
            if h.code == 404:
                raise AgyHiba(f"A helyi modell nincs letöltve ({modell}). Parancs: ollama pull {modell}") from h
            raise AgyHiba(f"A helyi modell hibát jelzett ({h.code}).") from h
        except TimeoutError as h:
            raise AgyHiba("A helyi modell nem válaszolt időben.") from h
        except (OSError, ValueError) as h:
            raise AgyHiba("Az Ollama nem fut a gépen.") from h
        szoveg = re.sub(r"<think>.*?</think>", "", v.get("message", {}).get("content", ""), flags=re.S).strip()
        if not szoveg:
            raise AgyHiba("A helyi modell üres választ adott.")
        return szoveg, v


class Claude:
    """A változatlan Claude Code-ot hívja a gépen bejelentkezett fiókkal, eszközök nélkül."""

    def __init__(self, b: Beallitas, tar: Tar):
        self.b, self.tar = b, tar

    def parancs(self) -> str | None:
        talalt = shutil.which(self.b.claude_parancs)
        if talalt or self.b.claude_parancs != "claude":
            return talalt
        # Az ütemezett indítás PATH-jában nem mindig van benne a telepítő mappája.
        for jelolt in ("claude.exe", "claude"):
            ut = os.path.join(os.path.expanduser("~"), ".local", "bin", jelolt)
            if os.path.isfile(ut):
                return ut
        return None

    def szunet(self) -> float:
        return max(0.0, self.tar.ertek("claude_szunet", 0) - self.tar.ora())

    def allapot(self) -> str:
        if not self.b.claude_be:
            return "kikapcsolva"
        if not self.parancs():
            return "nincs telepítve"
        return "a keret most elfogyott" if self.szunet() else "kész"

    @staticmethod
    def _kornyezet() -> dict:
        """API-kulcs ne kerüljön bele: különben a hívás az előfizetés helyett külön számlára menne."""
        tiltott = {"ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL", "CLAUDECODE"}
        return {k: v for k, v in os.environ.items() if k not in tiltott}

    def valaszol(self, uzenetek: list[dict], szerep: str = SZEREP) -> str:
        # Ami „csak a gépen” készült, vagy saját adatból született, az előzményként sem megy ki.
        uzenetek = [u for u in uzenetek if not u.get("bizalmas")]
        if not uzenetek:
            raise AgyHiba("Ez a kérés nem mehet ki a gépről.")
        if not self.b.claude_be:
            raise AgyHiba("A Claude ki van kapcsolva a beállításokban.")
        ut = self.parancs()
        if not ut:
            raise AgyHiba("A Claude Code nincs telepítve a gépen.")
        if self.szunet():
            raise AgyHiba(f"A Claude-keret elfogyott, {int(self.szunet() // 60) + 1} perc múlva próbálom újra.")
        takaro = Kitakaro(self.b.vedett_nevek)
        sorok = [("Felhasználó" if u["role"] == "user" else "Alfréd") + ": " + takaro.takar(u["content"]) for u in uzenetek]
        kerdes = "A beszélgetés eddig, az utolsó üzenetre válaszolj:\n\n" + "\n\n".join(sorok)
        eredmeny = "hiba"
        try:
            valasz = self._futtat(ut, kerdes, szerep)
            eredmeny = "válasz"
            return takaro.vissza(valasz)
        finally:
            self.tar.ir("INSERT INTO kimeno(ido,cel,szoveg,kitakart,eredmeny) VALUES(?,?,?,?,?)",
                        self.tar.ora(), "claude", kerdes, takaro.darab, eredmeny)
            self.tar.naploz("claude_hivas", karakter=len(kerdes), kitakart=takaro.darab, eredmeny=eredmeny)

    def _futtat(self, ut: str, kerdes: str, szerep: str) -> str:
        parancs = [ut, "-p", "--output-format", "json", "--tools", "", "--safe-mode", "--strict-mcp-config",
                   "--no-session-persistence", "--system-prompt", szerep]
        extra = {"creationflags": 0x08000000} if sys.platform == "win32" else {}  # ne villanjon fel ablak
        with tempfile.TemporaryDirectory(prefix="alfred-") as ures:
            try:
                # Bájtként megy, hogy a Windows ne írja át a sorvégeket: a napló pontosan azt mutassa, ami kiment.
                f = subprocess.run(parancs, input=kerdes.encode(), capture_output=True, timeout=self.b.claude_idokorlat, cwd=ures, env=self._kornyezet(), **extra)
            except subprocess.TimeoutExpired as h:
                raise AgyHiba("A Claude nem válaszolt időben.") from h
            except OSError as h:
                raise AgyHiba("A Claude Code nem indult el.") from h
        ki, hiba = f.stdout.decode("utf-8", "replace"), f.stderr.decode("utf-8", "replace")
        try:
            v = json.loads(ki)
            szoveg, hibas = str(v.get("result") or "").strip(), bool(v.get("is_error"))
        except (ValueError, AttributeError):
            szoveg, hibas = (ki or hiba).strip(), True
        if not hibas and f.returncode == 0 and szoveg:
            return szoveg
        kicsi = szoveg.lower()
        if re.search(r"usage limit|session limit|weekly limit|rate limit|hit your .*limit|limit reached", kicsi):
            self.tar.ertek_be("claude_szunet", self.tar.ora() + self.b.claude_szunet_perc * 60)
            raise AgyHiba("A Claude-keret most elfogyott.")
        if re.search(r"/login|log ?in|auth|credential", kicsi):
            raise AgyHiba("A Claude Code nincs bejelentkezve. Nyisd meg a gépen a claude parancsot, és lépj be.")
        raise AgyHiba("A Claude nem adott választ.")


NEHEZ = re.compile(
    r"\b(?:fogalmaz\w*|írj\s+(?:egy\s+)?(?:\w+\s+)?(?:level\w*|e-?mail\w*|poszt\w*|cikk\w*|ajánlat\w*|szöveg\w*)|elemez\w*|"
    r"foglald\s+össze|összefoglal\w*|hasonlíts\w*|tervezz\w*|fordíts\w*|javíts\w*\s+ki|marketing\w*|weboldal\w*|stratégi\w*)\b", re.I)


def nehez(szoveg: str) -> bool:
    return len(szoveg) > 1200 or bool(NEHEZ.search(szoveg))


class Agy:
    def __init__(self, b: Beallitas, tar: Tar):
        self.b, self.ollama, self.claude = b, Ollama(b), Claude(b, tar)
        self._fut: list[str] = []  # a beszélgetés és egy feladat lépése egyszerre is dolgozhat

    @property
    def most(self) -> str:
        """Ki dolgozik éppen: helyi | claude | üres."""
        return "claude" if "claude" in self._fut else self._fut[-1] if self._fut else ""

    def _hiv(self, nev: str, uzenetek: list[dict], szerep: str) -> str:
        self._fut.append(nev)
        try:
            return self.claude.valaszol(uzenetek, szerep) if nev == "claude" else self.ollama.valaszol(uzenetek, szerep=szerep)[0]
        finally:
            self._fut.remove(nev)

    def valaszol(self, uzenetek: list[dict], kert: str = "auto", szerep: str = SZEREP, claude_elol: bool = False) -> Valasz:
        """kert: auto | helyi | claude. A „helyi” kérés soha nem megy ki a gépről."""
        if kert == "helyi":
            return Valasz(self._hiv("helyi", uzenetek, szerep), "helyi")
        claude_elol = claude_elol or kert == "claude" or nehez(uzenetek[-1]["content"])
        sorrend = ["claude", "helyi"] if claude_elol else ["helyi", "claude"]
        hibak = []
        for nev in sorrend:
            try:
                szoveg = self._hiv(nev, uzenetek, szerep)
            except AgyHiba as h:
                hibak.append(str(h))
                continue
            return Valasz(szoveg, nev, hibak[0] if hibak and (nev == "claude" or kert == "claude" or claude_elol) else "")
        raise AgyHiba("Most egyik agy sem érhető el. " + " ".join(hibak))
