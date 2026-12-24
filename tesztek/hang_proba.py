"""Valódi próba a felismerővel: kimondott magyar mondatokból a várt művelet lesz-e. Nem egységteszt, külön indul.

python -m tesztek.hang_proba MAPPA   (hangonként egy almappa, benne 01.wav, 02.wav, … a MONDATOK sorrendjében)
"""

import array
import io
import os
import sys
import time
import wave
from pathlib import Path

from alfred.beallitas import adatmappa
from alfred.ertelmezo import ert, kimondott
from alfred.hang import MODELLEK, RATA, SZOKINCS, Hang, HangHiba

MONDATOK = [
    ("Új teendő, Péter visszahívása.", "teendo.uj"), ("Mik a teendőim?", "teendo.lista"), ("Kész az első.", "teendo.kesz"), ("Kész a kettő.", "teendo.kesz"),
    ("Hozd vissza a harmadikat.", "teendo.visszahoz"), ("Emlékeztess holnap kilenckor, hogy hívjam fel az üvegest.", "emlekezteto.uj"),
    ("Szólj húsz perc múlva, hogy nézzem meg a szállítást.", "emlekezteto.uj"), ("Mi van ma?", "naptar.mutat"), ("Mi lesz pénteken?", "naptar.mutat"),
    ("Írd be a naptárba, pénteken tízkor helyszíni felmérés.", "naptar.uj"), ("Mutasd a leveleimet.", "level.lista"), ("Reggeli lap.", "lap.reggeli"),
    ("Napzáró.", "lap.napzaro"), ("Hány óra van?", "ido.most"), ("Stop!", "hang.stop"), ("Mégse.", "hang.stop"), ("Mit tudsz?", "sugo.mutat"),
    ("Írd fel, hogy csavart kell rendelni a hatvani házhoz.", "teendo.uj"), ("Milyen szigetelés kell egy könnyűszerkezetes ház falába?", None),
    ("Fogalmazz egy udvarias választ az ajánlatkérésre.", None),
]


def atalakit(ut: Path) -> bytes:
    """Bármilyen mintavételű, egycsatornás WAV-ból 16 kHz-es."""
    with wave.open(str(ut)) as w:
        rata, be = w.getframerate(), array.array("h", w.readframes(w.getnframes()))
    n = int(len(be) * RATA / rata)
    r = rata / RATA  # három minta súlyozott átlaga: enyhe szűrés, hogy a magas hangok ne torzítsanak
    ki = array.array("h", (int(.25 * be[max(0, int(i * r) - 1)] + .5 * be[min(len(be) - 1, int(i * r))] + .25 * be[min(len(be) - 1, int(i * r) + 1)]) for i in range(n)))
    t = io.BytesIO()
    with wave.open(t, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATA)
        w.writeframes(ki.tobytes())
    return t.getvalue()


def fo(mappa: str) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    h, jo, idok = Hang(adatmappa()), 0, []
    if os.environ.get("HANG_OPCIOK"):
        h.opciok = [SZOKINCS if x == "SZOKINCS" else x for x in os.environ["HANG_OPCIOK"].split()]
    if os.environ.get("HANG_MODELL"):
        h.valasztott = list(MODELLEK)[os.environ["HANG_MODELL"] == "pontos"]
    print("opciók:", " ".join(h.opciok)[:60])
    print("felismerő:", h.modell() or "nincs telepítve")
    for hang in sorted(p for p in Path(mappa).iterdir() if p.is_dir()):
        for i, (mondat, vart) in enumerate(MONDATOK, 1):
            k = time.perf_counter()
            try:
                szoveg = h.atir(atalakit(hang / f"{i:02}.wav"))
            except HangHiba as e:
                szoveg = f"({e})"
            idok.append(time.perf_counter() - k)
            javitott = kimondott(szoveg)
            lett = getattr(ert(javitott), "eszkoz", None)
            jo += lett == vart
            print(f"{'OK ' if lett == vart else 'ROSSZ'} {idok[-1]:4.1f} mp | {hang.name} | {mondat} | {szoveg} | {'' if javitott == szoveg else javitott} | {lett}")
    print(f"{jo}/{len(idok)} jó művelet, átlag {sum(idok) / len(idok):.1f} mp")
    return 0 if jo >= len(idok) * .7 else 1


if __name__ == "__main__":
    if sys.argv[1:2] == ["--mondatok"]:
        for i, (m, _) in enumerate(MONDATOK, 1):
            Path(sys.argv[2], f"{i:02}.txt").write_text(m, encoding="utf-8")
    else:
        sys.exit(fo(sys.argv[1]))
