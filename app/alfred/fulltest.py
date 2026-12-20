"""Teljes teszt egy paranccsal: tesztcsomag + önellenőrzés + rendszerellenőrzés + a TESZTKARTYA kézi pontjai.

Windowson: `teszt.cmd` (a gyökérben) vagy menü T. Közvetlenül: `cd app && python -m alfred.fulltest [--jelentes fájl]`.
Mindhárom lépés külön folyamatban fut, a valódi adatokhoz csak a --check nyúl (olvasva).
Kilépési kód: 0 = minden automatikus lépés rendben, 1 = valahol hiba.
"""
import os
import re
import subprocess
import sys
import time

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(APP)


def _run(args, timeout):
    t0 = time.time()
    try:
        p = subprocess.run([sys.executable] + args, cwd=APP, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout)
        return p.returncode, (p.stdout or "") + (p.stderr or ""), round(time.time() - t0)
    except subprocess.TimeoutExpired:
        return None, f"időtúllépés ({timeout} mp)", timeout
    except OSError as e:
        return None, f"nem indítható: {e}", 0


def parse_unittest(text: str) -> dict:
    ran = re.findall(r"^Ran (\d+) tests?", text, re.M)
    res = re.findall(r"^(OK|FAILED)\b(.*)$", text, re.M)
    bad = re.findall(r"^(?:FAIL|ERROR): (.+)$", text, re.M)
    return {"ran": int(ran[-1]) if ran else 0, "ok": bool(res) and res[-1][0] == "OK",
            "detail": (res[-1][0] + res[-1][1]).strip() if res else "nincs eredménysor", "bad": bad[:20]}


def parse_selfcheck(text: str) -> dict:
    m = re.search(r"HIBA (\d+)", text)
    errs = []
    if "\nHibák:" in text:
        errs = [ln.strip() for ln in text.split("\nHibák:", 1)[1].splitlines() if ln.startswith("  ")][:20]
    return {"errors": int(m.group(1)) if m else None, "list": errs}


def manual_items(path: str = None) -> tuple:
    """A TESZTKARTYA legfrissebb része: (cím, [kézi pontok])."""
    path = path or os.path.join(ROOT, "TESZTKARTYA.txt")
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            lines = f.read().splitlines()
    except OSError:
        return "", []
    title, items = "", []
    for i, ln in enumerate(lines):
        if ln.startswith("TESZTKARTYA "):
            if title:
                break
            title = ln.split(" - ")[0].strip()
        elif title and ln.strip().startswith("[ ]"):
            items.append(ln.strip()[3:].strip())
    return title, items


def run(check: bool = True) -> dict:
    steps = []
    code, out, sec = _run(["-m", "unittest", "discover", "-s", "tests", "-t", "."], 1200)
    u = parse_unittest(out)
    ok = code == 0 and u["ok"]
    steps.append({"name": "Tesztcsomag", "ok": ok, "seconds": sec,
                  "text": f"{u['ran']} teszt – {u['detail']}" if code is not None else out,
                  "details": u["bad"]})
    code, out, sec = _run(["-m", "alfred.selfcheck"], 900)
    s = parse_selfcheck(out)
    steps.append({"name": "Önellenőrzés", "ok": code == 0 and s["errors"] == 0, "seconds": sec,
                  "text": (f"HIBA {s['errors']}" if s["errors"] is not None else out[-300:].strip()),
                  "details": s["list"]})
    if check:
        code, out, sec = _run(["-m", "alfred", "--check", "--gyors"], 300)
        fails = [ln.strip() for ln in out.splitlines() if ln.strip()[:1] in ("✗", "⚠")][:15]
        steps.append({"name": "Rendszerellenőrzés", "ok": code == 0, "seconds": sec,
                      "text": f"kilépési kód: {code}" if code is not None else out, "details": fails})
    title, items = manual_items()
    return {"steps": steps, "ok": all(st["ok"] for st in steps), "card": title, "manual": items}


def report(res: dict) -> str:
    out = ["ÖSSZESÍTÉS: " + ("RENDBEN – minden automatikus lépés zöld" if res["ok"] else "HIBA – lásd lent"), ""]
    for i, st in enumerate(res["steps"], 1):
        out.append(f"{i}. {st['name']}: {'OK' if st['ok'] else 'HIBA'} | {st['text']} | {st['seconds']} mp")
        if not st["ok"]:
            out += [f"     - {d}" for d in st["details"]]
    if res["manual"]:
        out += ["", f"Kézzel kipróbálandó ({res['card']}) – ezt a gép nem tudja helyetted ellenőrizni:"]
        out += [f"  [ ] {m}" for m in res["manual"]]
    return "\n".join(out)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    print("Teljes teszt: tesztcsomag, önellenőrzés, rendszerellenőrzés (néhány perc)…", flush=True)
    res = run(check="--check-nelkul" not in argv)
    txt = report(res)
    print(txt)
    try:                                                # Z1: a 10.0 KÉSZ-kritérium 4. feltétele ezt olvassa
        from . import __build__
        from .kesz10 import save_fulltest
        save_fulltest(res, __build__)
    except OSError:
        pass
    if "--jelentes" in argv:
        with open(argv[argv.index("--jelentes") + 1], "w", encoding="utf-8") as f:
            f.write(txt + "\n")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
