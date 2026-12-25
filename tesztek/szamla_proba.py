"""A számlaolvasó mérése kitalált számlákon (tesztek/mintak/szamlak.json).

    python -m tesztek.szamla_proba          pontosság mintánként
    python -m tesztek.szamla_proba --zavar  sok ezer összekevert sorrendű változat; mennyi a jelöletlen hiba

Csendes hiba: rossz érték, amelyet a program nem jelölt bizonytalannak. Ebből nullának kell lennie az ép mintákon.
A szöveg PDF-ből való, a fotó (OCR) hibáit nem tartalmazza; azt az ocr_proba.py méri Windowson.
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

from alfred import szamla

ADAT = json.loads((Path(__file__).parent / "mintak" / "szamlak.json").read_text(encoding="utf-8"))


def olvas(sorok: list[str]) -> dict:
    return szamla.olvas("\n".join(sorok), False, ADAT["sajat_nev"], ADAT["sajat_ado"], ADAT["ma"])


def merleg(r: dict, minta: dict) -> tuple[int, list[str], list[str]]:
    """Hány mező jó, mi a jelzett hiba, mi a csendes hiba."""
    jo, jelzett, csendes = 0, [], []
    for mezo, vart in minta["jo"].items():
        kapott = r["mezok"][mezo]
        if kapott == vart:
            jo += 1
        else:
            (jelzett if mezo in r["bizonytalan"] else csendes).append(f"{mezo}: {kapott!r}, a jó: {vart!r}")
    return jo, jelzett, csendes


def zavar(magok: int = 40) -> dict[str, int]:
    """Szomszédos sorokat cserél és hasábokat tör szét, ahogy egy rosszul tagolt PDF-ből jönne."""
    ossz = csendes = 0
    for minta in ADAT["szamlak"]:
        for mag in range(magok):
            v, sorok = random.Random(f"{minta['nev']}-{mag}"), list(minta["szoveg"])
            for _ in range(v.choice([1, 2, 3])):
                j = v.randrange(len(sorok))
                if v.random() < 0.6 and j + 1 < len(sorok):
                    sorok[j], sorok[j + 1] = sorok[j + 1], sorok[j]
                else:
                    sorok[j:j + 1] = sorok[j].split("   ")
            ossz += sum(1 for m in minta["jo"] if m not in minta["bizonytalan"])
            csendes += sum(1 for x in merleg(olvas(sorok), minta)[2] if x.split(":")[0] not in minta["bizonytalan"])
    return {"mezo": ossz, "csendes": csendes}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--zavar" in sys.argv:
        print(zavar(200))
    else:
        for m in ADAT["szamlak"]:
            jo, jelzett, csendes = merleg(olvas(m["szoveg"]), m)
            print(f"{m['nev']}: {jo}/{len(m['jo'])}", *(f"\n   jelzett: {x}" for x in jelzett), *(f"\n   CSENDES HIBA: {x}" for x in csendes))
