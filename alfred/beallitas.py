"""Beállítások és adatmappa. Minden személyes adat az adatmappában él, a programmappában soha."""

from __future__ import annotations

import json
import os
import re
import sys
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

PORT = 8790


def adatmappa() -> Path:
    egyedi = os.environ.get("ALFRED_ADAT")
    if egyedi:
        ut = Path(egyedi)
    elif sys.platform == "win32":
        ut = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "AlfredMag"
    else:
        ut = Path.home() / ".local" / "share" / "alfred-mag"
    ut.mkdir(parents=True, exist_ok=True)
    return ut


@dataclass
class Beallitas:
    port: int = PORT
    ollama_cim: str = "http://127.0.0.1:11434"
    helyi_modell: str = "qwen3.5:4b"
    helyi_kontextus: int = 8192
    helyi_idokorlat: int = 180
    claude_be: bool = True
    claude_parancs: str = "claude"
    claude_idokorlat: int = 180
    claude_szunet_perc: int = 30
    nev: str = ""
    vedett_nevek: list[str] = field(default_factory=list)
    mentes_darab: int = 30
    engedely_perc: int = 15
    reggeli_ora: str = "08:00"
    napzaro_ora: str = "17:00"
    emlekezteto_naptarba: bool = False
    hang_modell: str = "whisper-small-hu-q8_0.bin"
    rolam: str = ""             # amit a szakértők tudhatnak; a szűrőn át a Claude-hoz is mehet
    frissites_kereses: bool = True    # félóránként megnézi a GitHubon, van-e új kiadás
    frissites_auto: bool = False      # a zöld tesztű új kiadást jóváhagyás nélkül telepíti

    @classmethod
    def betolt(cls, mappa: Path) -> "Beallitas":
        fajl = mappa / "beallitas.json"
        if not fajl.exists():
            return cls()
        try:
            nyers = json.loads(fajl.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            # Sérült fájl ne akadályozza az indulást: félretesszük, és az alapértékekkel megyünk tovább.
            fajl.replace(fajl.with_suffix(".serult.json"))
            return cls()
        return cls(**cls._tisztit(nyers))

    def ment(self, mappa: Path) -> None:
        cel = mappa / "beallitas.json"
        ideiglenes = cel.with_suffix(".uj")
        ideiglenes.write_text(json.dumps(asdict(self), ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(ideiglenes, cel)

    @classmethod
    def _tisztit(cls, nyers: object) -> dict:
        """Csak ismert, helyes típusú értéket enged be."""
        if not isinstance(nyers, dict):
            return {}
        alap, jo = cls(), {}
        for f in fields(cls):
            if f.name not in nyers:
                continue
            ertek, minta = nyers[f.name], getattr(alap, f.name)
            if isinstance(minta, bool) != isinstance(ertek, bool) or not isinstance(ertek, type(minta)):
                continue
            if isinstance(ertek, int) and not isinstance(ertek, bool) and ertek <= 0:
                continue
            if isinstance(ertek, list):
                ertek = [str(e).strip()[:80] for e in ertek if len(str(e).strip()) >= 2][:200]
            if isinstance(ertek, str):
                ertek = ertek.strip()[:1500 if f.name == "rolam" else 300]
                if not ertek and f.name not in ("nev", "rolam") or f.name.endswith("_ora") and not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", ertek):
                    continue
            jo[f.name] = ertek
        return jo

    def modosit(self, nyers: dict) -> list[str]:
        """A felületről átírható beállítások. Visszaadja, mi változott."""
        szabad = {"nev", "helyi_modell", "claude_be", "vedett_nevek", "reggeli_ora", "napzaro_ora", "emlekezteto_naptarba", "hang_modell", "rolam",
                 "frissites_kereses", "frissites_auto"}
        valtozott = []
        for nev, ertek in self._tisztit({k: v for k, v in nyers.items() if k in szabad}).items():
            if ertek != getattr(self, nev):
                setattr(self, nev, ertek)
                valtozott.append(nev)
        return valtozott
