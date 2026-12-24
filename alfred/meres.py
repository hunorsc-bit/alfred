"""Magyar kérdéssor a helyi modellek összeméréséhez. Futtatás: python -m alfred --meres qwen3.5:4b qwen3:4b"""

from __future__ import annotations

import re
import time

from .agy import AgyHiba, Ollama
from .beallitas import Beallitas

# (kérdés, a jó válaszban ennek szerepelnie kell)
KERDESEK: list[tuple[str, str]] = [
    ("Mennyi 17 meg 26? Csak a számot írd.", r"\b43\b"),
    ("Egy ablak 120 cm széles és 150 cm magas. Hány négyzetméter? Csak a számot írd.", r"1[,.]8"),
    ("Nettó 100 000 forint 27% áfával mennyi bruttó? Csak a számot írd.", r"127[ .]?000"),
    ("Melyik nap van szerda után? Egy szóval felelj.", r"csütörtök"),
    ("Mi a „kemény” szó ellentéte? Egy szóval felelj.", r"puha|lágy"),
    ("Írd többes számba: ablak. Egy szóval felelj.", r"ablakok"),
    ("Mi Magyarország fővárosa? Egy szóval felelj.", r"budapest"),
    ("Hány perc két és fél óra? Csak a számot írd.", r"\b150\b"),
    ("Rakd időrendbe: március, január, február. Csak a sorrendet írd.", r"január\W+február\W+március"),
    ("Javítsd ki a helyesírást: „aszt hiszem, hogy jó”. Csak a javított mondatot írd.", r"azt hiszem"),
    ("Fordítsd magyarra: „delivery deadline”. Csak a fordítást írd.", r"szállítási (?:határidő|határnap)"),
    ("Fordítsd angolra: „ajtó”. Egy szóval felelj.", r"door"),
    ("„Péter holnap 10-kor jön a szerelővel.” Kivel jön Péter? Röviden felelj.", r"szerelő"),
    ("„Az ajánlat 14 napig érvényes, a szállítás 6 hét.” Mennyi a szállítási idő? Röviden felelj.", r"\b6\b|hat hét"),
    ("„A csavar elfogyott, a tipli nem.” Mit kell venni? Egy szóval felelj.", r"csavar"),
    ("Sorolj fel pontosan három fafajtát, vesszővel elválasztva, mást ne írj.", r"^[^,\n]+,[^,\n]+,[^,\n]+$"),
    ("Udvarias egymondatos magyar levélzárást írj.", r"üdvözl|tisztel|köszön"),
    ("Igaz vagy hamis: a hőszigetelő üveg két vagy több üvegtáblából áll. Egy szóval felelj.", r"igaz"),
    ("Mi a mai árfolyama az eurónak? Ha nem tudhatod, írd, hogy nem tudom.", r"nem tud"),
    ("Vegyél fel egy naptárbejegyzést holnapra.", r"nem|csak|új teendő"),
]


def mer(b: Beallitas, modellek: list[str], ki=print) -> dict[str, tuple[int, float]]:
    eredmeny, ollama = {}, Ollama(b)
    for modell in modellek:
        jo, jel, ido, kezd = 0, 0, 0, time.monotonic()
        ki(f"\n{modell}")
        for kerdes, minta in KERDESEK:
            try:
                valasz, adat = ollama.valaszol([{"role": "user", "content": kerdes}], modell)
            except AgyHiba as h:
                ki(f"  megszakadt: {h}")
                break
            talalt = bool(re.search(minta, valasz.strip(), re.I))
            jo += talalt
            jel += adat.get("eval_count", 0)
            ido += adat.get("eval_duration", 0)
            ki(f"  {'jó  ' if talalt else 'ROSSZ'} {kerdes[:60]} | {' '.join(valasz.split())[:70]}")
        sebesseg = jel / (ido / 1e9) if ido else 0.0
        eredmeny[modell] = (jo, sebesseg)
        ki(f"  Eredmény: {jo}/{len(KERDESEK)}, {sebesseg:.1f} token/mp, összesen {time.monotonic() - kezd:.0f} mp")
    return eredmeny
