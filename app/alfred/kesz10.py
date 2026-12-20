"""Z1 – a 10.0 KÉSZ-kritérium valós állapota (helyben, a gép saját adataiból).

Négy feltétel (docs/ROADMAP.md, #83):
  1. A 14 alapelv: kódban kész (modul + teszt a csomagban) ÉS a célgépen igazolva (a hozzá tartozó TESZTKARTYA-szakaszok
     minden pontja „működik”).
  2. A TESZTKARTYA minden pontja „működik” – a felhasználó jelöli a Gépházban (vagy itt: `--jelol`).
  3. 2 hét hibamentes napi használat ugyanazzal a verzióval (a kérésnapló alapján: 14 nap használat, 0 hibás kérés).
  4. A teljes teszt legutóbbi futása zöld (`teszt.cmd` / `python -m alfred.fulltest`) és a mérleg nem esett vissza.

Nincs becslés: ami nincs mérve, az „nincs mérve”. A jelölések a `settings` táblában vannak (`kesz10.tk`), a kártya
pontjaihoz a szakasz + szöveg ujjlenyomata tartozik – ha a kártya szövege változik, a régi jelölés nem számít.

Parancssor: `python -m alfred.kesz10` (összesítő) · `--lista` (pontok azonosítóval) · `--jelol <id> ok|hiba|nem|torol`.
"""
import hashlib
import json
import os
import re
from datetime import datetime

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(APP)
KEY = "kesz10.tk"
USAGE_DAYS = 14
STATES = {"ok": "működik", "hiba": "hibás", "nem": "nem próbáltam"}
FULLTEST_FILE = "teljes-teszt.json"

# (szám, alapelv, bizonyító modulok, bizonyító tesztek, TESZTKARTYA-szakaszok, amelyek a célgépen igazolják)
PRINCIPLES = [
    (1, "Helyben fut", ["terminal.py", "web.py"], ["test_m1_hordozhato.py", "test_m5_telepites.py"], ["T"]),
    (2, "Helyi Ollama-modellek", ["modelroute.py"], ["test_w2.py"], ["T"]),
    (3, "Az adat a gépen marad", ["cryptobox.py", "permissions.py"], ["test_w112.py", "test_g4.py"], ["T", "H"]),
    (4, "Szakosodott ügynökök (38, mind aktív; az alvónak nincs eszköze)", ["roster.py", "toolgate.py"],
     ["test_w3b_roster.py", "test_e3_figyelok.py"], ["E"]),
    (5, "Központi koordinátor", ["coord90.py", "router.py"], ["test_e5_koordinator.py"], ["K"]),
    (6, "Jóváhagyás külső és visszafordíthatatlan műveletnél", ["permissions.py", "core.py"], ["test_core.py"], ["G"]),
    (7, "Tudásbázis", ["kbase.py"], ["test_g3.py", "test_c9_vault.py"], ["G"]),
    (8, "Tanulás a visszajelzésből", ["learnmetric.py"], ["test_m3_tanulas.py"], ["M"]),
    (9, "Fejlesztési javaslatok rangsorral és visszaméréssel", ["learnmetric.py", "insights.py"], ["test_m3_tanulas.py"], ["M"]),
    (10, "Önfejlesztés csak ellenőrzötten, tesztelve, visszavonhatóan", ["selfdev.py"], ["test_m4_onfejlesztes.py"], ["M"]),
    (11, "USB-telepítés és hordozható változat", ["portable.py"], ["test_m1_hordozhato.py"], ["T", "H"]),
    (12, "Az első telepítés után működő alap-asszisztens", ["postinstall.py"], ["test_m5_telepites.py", "test_u8_ures.py"], ["T", "U8"]),
    (13, "Telepíthető és eltávolítható modulok", ["modules.py"], ["test_m2_modulok.py"], ["M"]),
    (14, "Teljesen magyar, minden tesztelve, nem állít valótlant", ["hufmt.py", "fulltest.py"],
     ["test_m6_nyelv.py", "test_u7_wcag.py"], ["U7", "U8"]),
]


def _iso(dt=None) -> str:
    return (dt or datetime.now()).isoformat(timespec="seconds")


def item_id(section: str, text: str) -> str:
    return hashlib.sha1((section + "|" + " ".join(text.split())).encode("utf-8")).hexdigest()[:10]


def parse_card(path: str = None) -> dict:
    """A TESZTKARTYA legfrissebb része szakaszokra bontva: {title, sections: [{code, title, items: [{id, text}]}]}."""
    path = path or os.path.join(ROOT, "TESZTKARTYA.txt")
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            lines = f.read().splitlines()
    except OSError:
        return {"title": "", "sections": []}
    title, secs, cur = "", [], None
    for ln in lines:
        if ln.startswith("TESZTKARTYA "):
            if title:
                break
            title = ln.split(" - ")[0].strip()
            continue
        if not title:
            continue
        m = re.match(r"^([A-Z][0-9]*)\. (.+)$", ln)
        if m:
            cur = {"code": m.group(1), "title": m.group(2).split(" - ")[0].strip(), "items": []}
            secs.append(cur)
            continue
        s = ln.strip()
        if s.startswith("[ ]"):
            if cur is None:
                cur = {"code": "-", "title": "Egyéb", "items": []}
                secs.append(cur)
            cur["items"].append({"id": item_id(cur["code"], s[3:].strip()), "text": s[3:].strip()})
        elif cur is not None and cur["items"] and s and not s.startswith("[") and ln.startswith("     "):
            cur["items"][-1]["text"] += " " + s       # a pont folytatósora (a ujjlenyomat az első sorból készül)
    return {"title": title, "sections": secs}


class Ready10:
    def __init__(self, store, build: str, measure=None, merleg=None, data_dir: str = None, card_path: str = None,
                 app_dir: str = APP, clock=None):
        self.store, self.build, self.measure, self.merleg = store, build, measure, merleg
        self.data_dir, self.card_path, self.app_dir = data_dir, card_path, app_dir
        self.clock = clock or datetime.now

    # ---------------------------------------------------------------- jelölések
    def marks(self) -> dict:
        try:
            d = json.loads(self.store.get_setting(KEY) or "{}")
            return d if isinstance(d, dict) else {}
        except (ValueError, TypeError):
            return {}

    def mark(self, iid: str, state: str, note: str = "") -> dict:
        card = parse_card(self.card_path)
        ids = {i["id"] for s in card["sections"] for i in s["items"]}
        if iid not in ids:
            raise ValueError("nincs ilyen pont a mostani TESZTKARTYA-n")
        m = self.marks()
        if state in ("", "torol"):
            m.pop(iid, None)
        elif state in STATES:
            note = " ".join(str(note or "").split())[:200]
            m[iid] = {"s": state, "at": _iso(self.clock()), **({"note": note} if note and state == "hiba" else {})}
        else:
            raise ValueError("állapot: ok, hiba, nem vagy torol")
        self.store.set_setting(KEY, json.dumps(m, ensure_ascii=False))
        return self.report()

    # ---------------------------------------------------------------- a négy feltétel
    def _card(self) -> dict:
        card, m = parse_card(self.card_path), self.marks()
        tot = ok = bad = 0
        for s in card["sections"]:
            s_ok = 0
            for it in s["items"]:
                st = m.get(it["id"])
                it["state"] = st["s"] if st else ""
                it["at"] = st["at"] if st else ""
                it["note"] = (st or {}).get("note", "")
                s_ok += it["state"] == "ok"
                bad += it["state"] == "hiba"
            s["ok"], s["total"] = s_ok, len(s["items"])
            s["done"] = bool(s["items"]) and s_ok == len(s["items"])
            tot += len(s["items"])
            ok += s_ok
        card.update(total=tot, ok=ok, bad=bad, done=tot > 0 and ok == tot)
        return card

    def _principles(self, card: dict) -> list:
        secs = {s["code"]: s for s in card["sections"]}
        out = []
        for n, name, mods, tests, codes in PRINCIPLES:
            missing = [x for x in mods if not os.path.isfile(os.path.join(self.app_dir, "alfred", x))]
            missing += [x for x in tests if not os.path.isfile(os.path.join(self.app_dir, "tests", x))]
            code_ok = not missing
            machine = all(secs.get(c, {}).get("done") for c in codes)
            out.append({"n": n, "name": name, "code": code_ok, "missing": missing, "sections": codes,
                        "machine": machine, "done": code_ok and machine})
        return out

    def _usage(self) -> dict:
        if self.measure is None:
            return {"days": 0, "errors": 0, "turns": 0, "since": "", "need": USAGE_DAYS, "done": False, "measured": False}
        u = self.measure.usage(self.build)
        return {"days": u["days"], "errors": u["errors"], "turns": u["turns"], "since": u["since"], "need": USAGE_DAYS,
                "done": u["days"] >= USAGE_DAYS and u["errors"] == 0, "measured": bool(u["since"])}

    def _auto(self) -> dict:
        ft = load_fulltest(self.data_dir)
        reg = []
        if self.merleg is not None:
            try:
                reg = self.merleg.regression()
            except Exception:
                reg = []
        ft_ok = bool(ft) and ft.get("ok") is True and ft.get("build") == self.build
        return {"fulltest": ft, "fulltest_ok": ft_ok, "regression": reg, "done": ft_ok and not reg}

    def report(self) -> dict:
        card = self._card()
        pr = self._principles(card)
        crit = [
            {"key": "alapelvek", "name": "A 14 alapelv kész és a célgépen igazolva", "done": all(p["done"] for p in pr),
             "text": f"kódban {sum(p['code'] for p in pr)}/14 · célgépen igazolva {sum(p['machine'] for p in pr)}/14"},
            {"key": "kartya", "name": "Minden TESZTKARTYA-pont működik", "done": card["done"],
             "text": (f"{card['ok']}/{card['total']} pont működik" + (f", {card['bad']} hibás" if card["bad"] else ""))
             if card["total"] else "nincs TESZTKARTYA a program mellett"},
        ]
        u = self._usage()
        crit.append({"key": "hasznalat", "name": "2 hét hibamentes napi használat", "done": u["done"],
                     "text": (f"{u['days']}/{u['need']} nap a {self.build} verzióval, {u['errors']} hibás kérés"
                              if u["measured"] else "nincs mérve – a verzió első indulása óta nincs kérés")})
        a = self._auto()
        ft = a["fulltest"]
        if not ft:
            t = "a teljes teszt még nem futott ezen a gépen (teszt.cmd)"
        elif ft.get("build") != self.build:
            t = f"a teljes teszt legutóbb a {ft.get('build')} verzión futott – futtasd újra (teszt.cmd)"
        else:
            t = f"teljes teszt {ft.get('at', '')[:16].replace('T', ' ')}: " + ("zöld" if ft.get("ok") else "HIBA") + \
                f" ({ft.get('tests', 0)} teszt)"
        t += " · mérleg: " + ("visszaesés: " + ", ".join(f"{x['name']} {x['old']}→{x['new']}%" for x in a["regression"])
                              if a["regression"] else "nincs visszaesés")
        crit.append({"key": "automata", "name": "Teljes teszt zöld, a mérleg nem esett vissza", "done": a["done"], "text": t})
        done = sum(c["done"] for c in crit)
        return {"build": self.build, "ready": done == len(crit), "done": done, "total": len(crit), "criteria": crit,
                "principles": pr, "card": card, "usage": u}

    def report_text(self) -> str:
        r = self.report()
        L = [f"10.0 KÉSZ-kritérium ({r['build']}): {r['done']}/{r['total']} teljesül" + (" – KÉSZ" if r["ready"] else "")]
        for c in r["criteria"]:
            L.append(f"  {'✓' if c['done'] else '·'} {c['name']}: {c['text']}")
        L.append("Alapelvek (kód / célgép):")
        for p in r["principles"]:
            L.append(f"  {p['n']:>2}. {'✓' if p['code'] else '✗'} / {'✓' if p['machine'] else '·'} {p['name']}"
                     f"  [{', '.join(p['sections'])}]" + (f"  hiányzik: {', '.join(p['missing'])}" if p["missing"] else ""))
        return "\n".join(L)


def save_fulltest(res: dict, build: str, data_dir: str = None) -> str:
    """A teljes teszt eredménye a 4. feltételhez (`<adat>/teljes-teszt.json`)."""
    if data_dir is None:
        from .terminal import data_dir as _dd
        data_dir = _dd()
    tests = 0
    for st in res.get("steps", []):
        m = re.match(r"(\d+) teszt", st.get("text", ""))
        if st.get("name") == "Tesztcsomag" and m:
            tests = int(m.group(1))
    out = {"at": _iso(), "build": build, "ok": bool(res.get("ok")), "tests": tests,
           "steps": [{"name": s["name"], "ok": bool(s["ok"])} for s in res.get("steps", [])]}
    os.makedirs(data_dir, exist_ok=True)
    p = os.path.join(data_dir, FULLTEST_FILE)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)
    os.replace(tmp, p)
    return p


def load_fulltest(data_dir: str = None) -> dict:
    if data_dir is None:
        from .terminal import data_dir as _dd
        data_dir = _dd()
    try:
        with open(os.path.join(data_dir, FULLTEST_FILE), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def main(argv=None) -> int:
    import sys
    from . import __build__
    from .store import Store
    from .terminal import data_dir
    argv = list(sys.argv[1:] if argv is None else argv)
    dd = data_dir()
    st = Store(os.path.join(dd, "alfred.db"))
    try:
        from .measure50 import Measure
        meas = Measure(st, datetime.now, lambda k, d=None: st.get_setting(k, d))
    except Exception:
        meas = None
    rd = Ready10(st, __build__, measure=meas, data_dir=dd)
    try:
        if "--jelol" in argv:
            i = argv.index("--jelol")
            try:
                rd.mark(argv[i + 1], argv[i + 2])
            except (ValueError, IndexError) as e:
                print(f"Hiba: {e}")
                return 2
        if "--lista" in argv:
            for s in rd.report()["card"]["sections"]:
                print(f"{s['code']}. {s['title']} ({s['ok']}/{s['total']})")
                for it in s["items"]:
                    print(f"   {it['id']}  [{STATES.get(it['state'], ' ')}] {it['text'][:90]}")
            return 0
        print(rd.report_text())
    finally:
        st.db.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
