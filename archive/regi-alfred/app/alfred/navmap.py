"""U4 (#76): navigációs térkép – a NAV80 menüből számolja, melyik nézet hány lépésből érhető el, és megírja a docs/navigacio.md-t.

Lépés = egy kattintás/koppintás egy navigációs elemen, bármelyik oldalról indulva (a menü mindig látszik).
  asztal (oldalsáv, felső sáv, keskeny sáv): főpont → menüpont vagy alpont (a menüpont további fülnézete)
  telefon: alsó sáv főpontja (Ma, Rád vár, Munka) → felső menüsor; a többi főpont: Több → lap
A főpont maga is lépés: a főpont gombja a főpont első, nézettel rendelkező menüpontját nyitja.

Futtatás: python -m alfred.navmap ../docs/navigacio.md
"""
import sys

from alfred.ui80_nav import NAV80

PHONE_BAR = ("ma", "rad-var", "munka")       # az alsó sáv főpontjai (a többi a Több lapon)
MAX_STEPS = 2


def subs(it):
    """A menüpont fülein lévő további nézetek (a JS n80Subs párja): kategória-fül és ismétlés nélkül."""
    seen, out = {it.get("view")}, []
    for t in it["tabs"]:
        if t.get("view") and not t.get("cat") and t["view"] not in seen:
            seen.add(t["view"])
            out.append(t)
    return out


def _label(s):
    return s.replace(" (alszik)", "")


def routes():
    """{nézet: [(asztal_lépés, telefon_lépés, útvonal), …]} – minden út, ami a menüből a nézethez visz."""
    out = {}
    for m in NAV80:
        items = [it for g in m["groups"] for it in g["items"]]
        first = next((it for it in items if it.get("view")), None)
        phone_first = m["id"] in PHONE_BAR
        for it in items:
            v = it.get("view")
            if v:
                desk = 1 if it is first else 2
                phone = (1 if it is first else 2) if phone_first else 2
                out.setdefault(v, []).append((desk, phone, f"{m['label']} → {_label(it['label'])}"))
            for t in subs(it):
                out.setdefault(t["view"], []).append((2, 2, f"{m['label']} → {_label(it['label'])} › {t['label']}"))
    return out


def steps():
    """{nézet: (asztal, telefon, legrövidebb út)}"""
    best = {}
    for v, rs in routes().items():
        d = min(r[0] for r in rs)
        p = min(r[1] for r in rs)
        path = min(rs, key=lambda r: (r[0] + r[1], len(r[2])))[2]
        best[v] = (d, p, path)
    return best


def render():
    st = steps()
    L = ["# Navigációs térkép", "",
         "Generált fájl (`python -m alfred.navmap ../docs/navigacio.md`), a `ui80_nav.NAV80` menüből. U4 (#76).", "",
         "## Szabályok", "",
         f"- **Lépés** = egy kattintás vagy koppintás egy navigációs elemen, bármelyik oldalról. Minden nézet legfeljebb {MAX_STEPS} lépés.",
         "- **Asztal** (oldalsáv, keskeny sáv, felső sáv): főpont → menüpont. A menüpont további fülnézetei **alpontként** is ott vannak",
         "  (oldalsávban behúzva, felső menüsorban szaggatott kerettel), így egy fül sem igényel harmadik lépést.",
         "- **Telefon**: az alsó sáv főpontja (Ma, Rád vár, Munka) → felső menüsor; a többi főpont a **Több** lapon, ugyanígy alpontokkal.",
         "- **Ctrl K** (és a Több lap keresője): bármelyik menüpont és fül elírástűrő kereséssel – gépelés + Enter.",
         "- **Vissza** (egységes): minden oldalváltás böngésző-előzmény. Vissza: a fejléc **← Vissza** gombja (csak ha van hova),",
         "  Alt+← / egér- és érintés-vissza, kontroller **B** (ha nincs nyitott ablak vagy lap), teljes képernyős módban **Esc**.",
         "  Előzmény nélkül (pl. frissen nyitott ablak) a B és az Esc a Csempékre visz.",
         "- **Rád vár** külön főpont; a „Hamarosan” oldal csak a még el nem készült menüpontok helye.", "",
         "## Főpontok és menüpontok", ""]
    for m in NAV80:
        L.append(f"### {m['label']}")
        L.append("")
        for g in m["groups"]:
            if g["title"]:
                L.append(f"- *{g['title']}*")
            for it in g["items"]:
                pad = "  " if g["title"] else ""
                v = it.get("view")
                sub = ", ".join(f"{t['label']} (`{t['view']}`)" for t in subs(it))
                tail = f" `{v}`" if v else " – *hamarosan*" if "alszik" not in it["label"] else " – *alszik*"
                L.append(f"{pad}- {_label(it['label'])}{tail}" + (f" · alpontok: {sub}" if sub else ""))
        L.append("")
    L += ["## Nézetek – lépésszám", "", "| Nézet | Asztal | Telefon | Legrövidebb út |", "|---|---|---|---|"]
    for v in sorted(st):
        d, p, path = st[v]
        L.append(f"| `{v}` | {d} | {p} | {path} |")
    L.append("")
    return "\n".join(L)


if __name__ == "__main__":
    text = render()
    if len(sys.argv) > 1:
        with open(sys.argv[1], "w", encoding="utf-8") as f:
            f.write(text)
        print("kész:", sys.argv[1], "·", len(steps()), "nézet, legfeljebb", max(max(a, b) for a, b, _ in steps().values()), "lépés")
    else:
        print(text)
