"""Indulás utáni rendszerellenőrzés. Szintek: ok | warn | fail | info."""

import glob
import os
from . import plat
import shutil
import sys
import time
from dataclasses import dataclass

ICON = {"ok": "✓", "warn": "⚠", "fail": "✗", "info": "·"}
MIN_FREE_WARN = 1 * 1024 ** 3
MIN_FREE_FAIL = 200 * 1024 ** 2


@dataclass
class Check:
    level: str
    name: str
    detail: str = ""


def _db(alfred) -> list:
    out = []
    try:
        res = alfred.store.db.execute("PRAGMA integrity_check").fetchone()[0]
        n = {t: alfred.store.db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
             for t in ("events", "notes", "tasks")}
        detail = f"{n['events']} esemény/emlékeztető, {n['notes']} jegyzet, {n['tasks']} feladat"
        out.append(Check("ok" if res == "ok" else "fail", "Adatbázis",
                         detail if res == "ok" else "sérült: " + str(res)))
    except Exception as e:
        out.append(Check("fail", "Adatbázis", str(e)))
    ok, bad = alfred.store.audit_verify()
    out.append(Check("ok" if ok else "fail", "Napló (hash-lánc)",
                     "ép" if ok else f"sérült a #{bad} bejegyzésnél"))
    return out


def _secret(alfred) -> list:
    home = getattr(alfred, "home", None)
    if not home:
        return []
    path = os.path.join(home, "secret.key")
    if not os.path.exists(path):
        return [Check("fail", "Jóváhagyási kulcs", "hiányzik: " + path)]
    mode = os.stat(path).st_mode & 0o777
    if plat.POSIX_PERMS and mode & 0o077:
        return [Check("warn", "Jóváhagyási kulcs", f"túl nyitott jogosultság ({oct(mode)}), kellene: chmod 600 {path}")]
    return [Check("ok", "Jóváhagyási kulcs", "megvan, jogosultság rendben")]


def _agents(alfred) -> list:
    reg = alfred.registry
    if reg.errors:
        return [Check("warn", "Ügynökök", "hibás fájl: " + " | ".join(reg.errors))]
    return [Check("ok", "Ügynökök", f"{len(reg.agents)} betöltve ({len(reg.custom())} egyéni)")]


def _work(alfred) -> list:
    out = []
    due = alfred.store.due_reminders(alfred.clock())
    if due:
        out.append(Check("warn", "Emlékeztetők", f"{len(due)} lemaradt (zárás alatt járt le) – mindjárt megjelenik"))
    waiting = alfred.store.list_tasks("waiting_network") + alfred.store.list_tasks("waiting_approval")
    if waiting:
        out.append(Check("info", "Feladatok", f"{len(waiting)} várakozó feladat (/feladatok)"))
    return out


def _disk(alfred) -> list:
    d = getattr(alfred, "data", None)
    if not d or not os.path.isdir(d):
        return []
    free = shutil.disk_usage(d).free
    gb = free / 1024 ** 3
    lvl = "fail" if free < MIN_FREE_FAIL else "warn" if free < MIN_FREE_WARN else "ok"
    return [Check(lvl, "Szabad hely", f"{gb:.1f} GB")]


def _model(alfred, deep: bool) -> list:
    llm = alfred.llm
    name = getattr(llm, "model", "?")
    if not llm.available():
        return [Check("warn", "Modell (Ollama)",
                      "nem érhető el – a naptár/jegyzet/feladat parancsok működnek, a beszélgetés nem. "
                      "Próbáld: systemctl status ollama")]
    models = getattr(llm, "models", lambda: None)()
    if models is not None and not any(m.startswith(name) for m in models):
        return [Check("fail", "Modell (Ollama)", f"fut, de a(z) {name} nincs letöltve (ollama pull {name})")]
    ctx = getattr(llm, "num_ctx", None)
    out = [Check("ok", "Modell (Ollama)", f"{name} elérhető" + (f", kontextus: {ctx} token" if ctx else ""))]
    if deep:
        t0 = time.time()
        try:
            r = llm.chat([{"role": "user", "content": "Válaszolj egyetlen szóval: ok"}], max_tokens=8)
            dt = time.time() - t0
            lvl = "ok" if r.strip() and dt < 25 else "warn"
            out.append(Check(lvl, "Modell-teszt", f"{dt:.1f} mp, válasz: „{r.strip()[:30]}”"))
        except Exception as e:
            out.append(Check("warn", "Modell-teszt", f"nem sikerült: {e}"))
    return out


def _oracle(alfred) -> list:
    o = getattr(alfred.toolbox, "oracle", None)
    if not o:
        return []
    st = o.status()
    names = {"claude": "Claude", "chatgpt": "ChatGPT", "gemini": "Gemini"}
    ready = [names[k] for k, v in st["services"].items() if v]
    keys = [names[k] for k, v in st["keys"].items() if v]
    out = [Check("info", "Internet / Oracle",
                 ("online" if st["online"] else "offline") + "; kulcs: " + (", ".join(keys) or "nincs") +
                 ("; kész: " + ", ".join(ready) if ready else ""))]
    for pr in st["problems"]:
        out.append(Check("warn", "Oracle kulcsfájl", pr))
    return out


def _banner(alfred) -> list:
    sm = getattr(alfred, "sysmon", None)
    if not sm:
        return []
    snap = sm.snapshot()
    lvl, why = sm.level(snap)
    parts = []
    parts.append(f"CPU {snap['temp']:.0f} °C" if snap["temp"] is not None else "CPU-hő nem olvasható")
    if snap["mem"]:
        parts.append(f"szabad RAM {snap['mem']['available'] / 1024 ** 3:.1f} GB")
    ms = snap["models"]
    if ms is None:
        parts.append("Ollama nem válaszol")
    elif ms:
        m = ms[0]
        parts.append(f"betöltve: {m.get('name', '?')} (VRAM {m.get('size_vram', 0) / 1024 ** 3:.1f} GB)")
    else:
        parts.append("modell nincs betöltve")
    return [Check({"ok": "ok", "warn": "warn", "critical": "fail"}[lvl], "Banner (rendszerfigyelő)",
                  ", ".join(parts) + (" – " + "; ".join(why) if why else ""))]


def _chronos(alfred) -> list:
    mcp = getattr(alfred.toolbox, "mcp", None)
    gc = getattr(alfred.toolbox, "gcal", None)
    gline = []
    if gc is not None and gc.enabled():                            # D2: Google Naptár állapota (csak ha bekapcsolták)
        st, why = gc.state()
        gline = [Check("ok" if st == "KÉSZ" else "warn", "Google Naptár", f"{st} – {why}")]
    if mcp is None:
        return [Check("info", "Chronos (Google MCP)", "nincs bekötve (opcionális: ~/.config/alfred/mcp.toml)")] + gline
    out = list(gline)
    if mcp.specs:
        from .roster import owner_of, BY_ID
        def _who(n):
            o = owner_of(f"chronos.{n}")
            return f"{n} → {BY_ID[o].team}" if o in BY_ID else n
        out.append(Check("ok", "Chronos (Google MCP)", f"{len(mcp.specs)} engedélyezett eszköz: " + ", ".join(_who(n) for n in sorted(mcp.specs))))
    else:
        out.append(Check("info", "Chronos (Google MCP)", "az mcp.toml üres/kommentezett – a Google-funkciók nincsenek beállítva"))
    for pr in mcp.problems:
        out.append(Check("warn", "Chronos: mcp.toml", pr))
    return out


def _rose(alfred) -> list:
    r = getattr(alfred.toolbox, "rose", None)
    kx = getattr(r, "kiwix", None)
    if not kx:
        return [Check("info", "Rose (Kiwix)", "nincs bekötve")]
    if kx.available():
        books = kx.discover_books()
        return [Check("ok", "Rose (Kiwix)", f"fut ({len(books)} könyv)" if books else "fut, de nem látok könyvet")]
    return [Check("info", "Rose (Kiwix)", f"nem fut ({kx.base}) – az offline kutatás nem megy; indítsd: "
                                          "kiwix-serve --port 8080 ~/alfred/data/zim/*.zim")]


def _pepper(alfred) -> list:
    tb = alfred.toolbox
    docs, mail = getattr(tb, "docs", None), getattr(tb, "mail", None)
    out = []
    if docs:
        try:
            out.append(Check("ok", "Pepper: dokumentum-mappa",
                             f"{len(docs.list())} dokumentum, kuka: {docs.trash_count()} ({docs.root})"))
        except Exception as e:
            out.append(Check("warn", "Pepper: dokumentum-mappa", repr(e)))
        if not docs.pdftotext:
            out.append(Check("info", "Pepper: PDF-olvasás", "nincs pdftotext – a PDF-ek szövege nem olvasható "
                                                             "(sudo apt install poppler-utils)"))
    if mail:
        for pr in mail.problems:
            out.append(Check("warn", "Pepper: mail.env", pr))
        out.append(Check("ok" if mail.configured() else "info", "Pepper: levelezés", mail.status_text()))
    return out


def _crypto(alfred) -> list:
    """W1.12 (A47): a titkosítás állapota; használhatatlan kulcs = hiba (alap-ellenőrzés)."""
    out = []
    box = getattr(getattr(alfred, "store", None), "box", None)
    if box is not None:                                    # W1.12 (A47)
        from .cryptobox import counts as _ccounts
        cs = box.status()
        cnt = _ccounts(alfred.store)
        enc = sum(v["encrypted"] for v in cnt.values())
        if cs["key_file"] and not cs["usable"]:
            out.append(Check("fail", "Titkosítás", cs.get("error", "a kulcs nem használható") +
                             " – helyreállítás: python -m alfred --helyreallitas KÓD"))
        elif not cs["key_file"] and enc:
            out.append(Check("fail", "Titkosítás", f"{enc} titkosított mező van, de nincs kulcsfájl (data.key) – "
                             "másold vissza a mentésből, majd: --helyreallitas KÓD"))
        elif cs["key_file"]:
            out.append(Check("ok", "Titkosítás", f"BE (AES-256-GCM, DPAPI-kulcs); titkosított mezők: {enc}"))
        else:
            out.append(Check("info", "Titkosítás", "KI – a Gépházban kapcsolható be (mentéssel indul)"
                             + ("" if cs["available"] else "; a titkosító könyvtár nem érhető el")))
    return out


def _office(alfred) -> list:
    """W3B.10: az iroda-csapat (Stark, Zeus, Athena) önellenőrzése – kódból, modell nélkül."""
    out = []
    tb = alfred.toolbox
    oo = getattr(tb, "office_out", None)
    if oo is not None:
        try:
            os.makedirs(oo.root, exist_ok=True)
            probe = os.path.join(oo.root, ".alfred-irasproba")
            open(probe, "w").close()
            os.remove(probe)
            out.append(Check("ok", "Stark: Kimenet mappa", oo.root))
        except OSError as e:
            out.append(Check("warn", "Stark: Kimenet mappa", f"nem írható ({e.strerror or e}) – az irodai fájlok nem menthetők"))
        from .office import find_pdf_engine
        kind, _ = find_pdf_engine()
        out.append(Check("ok" if kind else "info", "Stark: PDF-készítő", kind or "nincs Edge/Chrome/LibreOffice – PDF nem készíthető"))
    cl = getattr(tb, "clients", None)
    if cl is not None:
        n = alfred.store.db.execute("SELECT COUNT(*) FROM clients").fetchone()[0]
        pr = alfred.store.db.execute("SELECT COUNT(*) FROM prices").fetchone()[0]
        out.append(Check("ok", "Zeus: ügyfelek", f"{n} ügyfél, {pr} árlista-tétel"))
    fi = getattr(tb, "finance", None)
    if fi is not None:
        due = fi.due_items()
        late = sum(1 for d in due if d["late"])
        out.append(Check("warn" if late else "ok", "Athena: számlák",
                         f"{len(fi.invoices('nyitott'))} nyitott, ebből {late} késedelmes" if late else f"{len(fi.invoices('nyitott'))} nyitott számla"))
    fl = getattr(tb, "flows", None)
    if fl is not None:
        allf = fl.all()
        bad = [n for n, f in allf.items() if f.get("error")]
        out.append(Check("warn" if bad else "ok", "Athena: láncok",
                         f"{len(allf) - len(bad)} lánc" + (f"; hibás: {', '.join(bad)}" if bad else "")))
    return out


def _w1(alfred) -> list:
    out = []
    for e in getattr(alfred, "boot", []) or []:
        out.append(Check({"fail": "fail", "warn": "warn"}.get(e["level"], "info"), "Indítás", e["text"]))
    try:
        v = alfred.store.db.execute("PRAGMA user_version").fetchone()[0]
        out.append(Check("ok", "Adatbázis-séma", f"{v}. verzió"))
    except Exception as e:
        out.append(Check("warn", "Adatbázis-séma", repr(e)))
    pm = getattr(alfred, "power", None)
    if pm:
        p = pm.policy()
        out.append(Check("info", "Energia", f"{p['reason']} (állapot: {p['state']}, keep_alive: {p['keep_alive']})"))
    if getattr(alfred, "safe_mode", False):
        out.append(Check("warn", "Biztonságos mód", "BE: csak olvasás, Telegram és háttérmunkák (fájlrendezés, láncok) nélkül"))
    st = getattr(alfred, "settings", None)
    if st and st.flag("mode.readonly"):
        out.append(Check("warn", "Csak olvasás mód", "BE: a nem olvasó eszközök tiltva"))
    n = getattr(alfred, "notifier", None)
    if n:
        out.append(Check("info", "Postaláda", f"{n.unread_count()} olvasatlan"))
    return out


def _optional(alfred=None) -> list:
    out = []
    v = getattr(getattr(alfred, "toolbox", None), "voice", None)
    if v is not None:                                   # W6: a hang a saját mappájában (ALFRED_HOME/hang)
        st = v.status()
        out.append(Check("ok" if st["stt"] else "info", "Hang: beszédfelismerés",
                         f"whisper.cpp + {st['model']}" if st["stt"] else "nincs telepítve (menu.cmd → 9 Hang telepítése)"))
        out.append(Check("ok" if st["tts"] else "info", "Hang: felolvasás",
                         f"Piper + {st['voice']}" if st["tts"] else "nincs telepítve (menu.cmd → 9 Hang telepítése)"))
    from .terminal import data_dir
    z = glob.glob(os.path.join(data_dir(), "zim", "*.zim"))
    out.append(Check("info", "Tudásbázis (ZIM)", f"{len(z)} fájl" if z else "nincs"))
    return out


def run_checks(alfred, deep: bool = True, optional: bool = True) -> list:
    checks = [Check("ok" if sys.version_info >= (3, 11) else "fail", "Python",
                    ".".join(map(str, sys.version_info[:3])))]
    for fn in (_db, _secret, _crypto, _agents, _work, _disk):
        try:
            checks += fn(alfred)
        except Exception as e:
            checks.append(Check("fail", fn.__name__.strip("_"), repr(e)))
    try:
        checks += _model(alfred, deep)
    except Exception as e:
        checks.append(Check("warn", "Modell (Ollama)", repr(e)))
    if optional:
        for fn in (_w1, _office, _oracle, _banner, _chronos, _rose, _pepper):
            try:
                checks += fn(alfred)
            except Exception as e:
                checks.append(Check("warn", fn.__name__.strip("_"), repr(e)))
        checks += _optional(alfred)
    return checks


def summary(checks: list) -> tuple:
    fails = sum(c.level == "fail" for c in checks)
    warns = sum(c.level == "warn" for c in checks)
    if fails:
        return "fail", f"✗ {fails} hiba, {warns} figyelmeztetés – a hibákat javítani kell."
    if warns:
        return "warn", f"⚠ Működőképes, {warns} figyelmeztetéssel."
    return "ok", "✓ Minden rendben, teljes rendszer él."


def format_report(checks: list) -> str:
    lines = [f"  {ICON[c.level]} {c.name}" + (f": {c.detail}" if c.detail else "") for c in checks]
    return "\n".join(lines + ["", summary(checks)[1]])
