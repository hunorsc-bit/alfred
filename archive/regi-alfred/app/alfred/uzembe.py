"""Üzembe helyezési lista: mi van beállítva a gépen, és mi hiányzik még ahhoz, hogy az egyes ügynökök működjenek.

Csak olvas (beállítások, titoktár – csak hogy VAN-e érték –, integrációk állapota, hangmodul, telepítés utáni jelentés,
mentések). Minden sor valós állapot: „kész”, „hiányzik” (az alaphoz kell) vagy „nincs beállítva” (csak az adott
funkcióhoz kell), mellette a teendő magyarul. Parancssor: `python -m alfred.uzembe`.
"""
import os
import time

# állapotok
KESZ, HIANYZIK, NINCS = "kész", "hiányzik", "nincs beállítva"


def _row(key, group, name, ok, todo, needed=False, detail=""):
    return {"key": key, "group": group, "name": name, "state": KESZ if ok else (HIANYZIK if needed else NINCS),
            "ok": bool(ok), "needed": bool(needed), "todo": "" if ok else todo, "detail": detail}


def _setting(settings, key, default=""):
    try:
        v = settings.get(key) if settings is not None else None
    except Exception:
        v = None
    return default if v is None else str(v)


def _newest_mtime(path: str) -> float:
    best = 0.0
    try:
        for n in os.listdir(path):
            try:
                best = max(best, os.path.getmtime(os.path.join(path, n)))
            except OSError:
                pass
    except OSError:
        pass
    return best


def report(alfred, data_dir: str = None, phone=None, now=None) -> dict:
    """alfred: a futó Alfred; phone: {"enabled": bool} (a webszerver tudja); data_dir: az adatmappa."""
    if data_dir is None:
        from .terminal import data_dir as _dd
        data_dir = _dd()
    now = now or time.time()
    st = getattr(alfred, "settings", None)
    tb = getattr(alfred, "toolbox", None)
    rows = []

    # ---- alap: enélkül nincs használható asszisztens
    rows.append(_row("onboard", "alap", "Első indítási varázsló", _setting(st, "ui.onboarded", "0") == "1",
                     "Nyisd meg az Alfrédet: a varázsló magától indul (újra: Gépház → Beállítások → ui.onboarded = 0).", needed=True))
    from . import postinstall
    rep = postinstall.load(data_dir) or {}
    rows.append(_row("model", "alap", "Helyi modell és platform (telepítés utáni ellenőrzés)",
                     rep.get("state") in ("RENDBEN", "FIGYELEM"),
                     "Gépház → Telepítés utáni ellenőrzés → Ellenőrzés most (vagy menu.cmd → A).", needed=True,
                     detail=(f"{rep.get('state')} · {rep.get('at', '')[:16].replace('T', ' ')}" if rep else "még nem futott")))
    bk = _newest_mtime(os.path.join(data_dir, "backup"))
    age = (now - bk) / 86400 if bk else None
    rows.append(_row("backup", "alap", "Mentés az adatbázisról (7 napon belül)", age is not None and age <= 7,
                     "„mentés most” – Hulk ment; pendrive-ra: „ments a pendrive-ra” (a pendrive gyökerében ALFRED-MENTES.txt).",
                     needed=True, detail=(f"legutóbbi: {int(age)} napja" if age is not None else "még nincs mentés")))
    addr = _setting(st, "user.address") or _setting(st, "user.name")
    rows.append(_row("address", "alap", "Megszólítás", bool(addr.strip()), "Gépház → Beállítások → user.address (pl. Péter)."))

    # ---- elérés
    rows.append(_row("phone", "elérés", "Telefonos elérés (Tailscale)", bool((phone or {}).get("enabled")),
                     "Asztali ikon: „Alfred – telefon” (vagy telefon.cmd), utána a telefonon a CÍM és a PIN."))
    tg_mode, tg_allow = _setting(st, "telegram.mode", "off"), _setting(st, "telegram.allow")
    rows.append(_row("telegram", "elérés", "Telegram (zárt parancskészlet)", tg_mode != "off" and bool(tg_allow.strip()),
                     "Gépház → Telegram → párosítás (bot-token a titoktárba, azonosító az engedélylistára).",
                     detail=f"mód: {tg_mode}"))

    # ---- integrációk (ügynökönként)
    integ = {}
    try:
        integ = {x["adapter"]: x for x in tb.integrations.status()} if tb is not None and getattr(tb, "integrations", None) else {}
    except Exception:
        integ = {}

    def integ_ok(a):
        x = integ.get(a) or {}
        return bool(x.get("enabled")) and all((x.get("secrets") or {}).values())

    rows.append(_row("mail", "funkció", "Levelezés (Pepper, Quicksilver, Zeus)", integ_ok("mail"),
                     "Gépház → Integrációk → Levelezés (Gmail: alkalmazásjelszó – Google-fiók → Biztonság)."))
    rows.append(_row("calendar", "funkció", "Külső naptár (Wong, Chronos)",
                     integ_ok("ical") or integ_ok("caldav") or _setting(st, "gcal.enabled", "0") == "1",
                     "Gépház → Integrációk → iCal-link (Google / Outlook) vagy CalDAV (iCloud)."))
    rows.append(_row("weather", "funkció", "Időjárás városa (Storm)", bool(_setting(st, "weather.city").strip()),
                     "Mondd: „időjárás Budapesten”, vagy Gépház → Beállítások → weather.city."))
    md = _setting(st, "jerome.music_dir").strip()
    md_ok = os.path.isdir(md) if md else os.path.isdir(os.path.join(os.path.expanduser("~"), "Music"))
    rows.append(_row("music", "funkció", "Zenemappa (Jerome)", md_ok, "Gépház → Beállítások → jerome.music_dir (pl. C:\\Users\\…\\Music)."))
    inv = _setting(st, "invoice.watch_dir").strip()
    rows.append(_row("invoice", "funkció", "Számlák figyelt mappája (Ant-Man, Gecko)", bool(inv) and os.path.isdir(inv),
                     "Gépház → Beállítások → invoice.watch_dir (a mappába tett számla az ellenőrzési sorba kerül)."))
    rows.append(_row("company", "funkció", "Cégadatok (Hawkeye, Zeus: megrendelés, ajánlat)",
                     bool(_setting(st, "company.name").strip()), "Gépház → Beállítások → company.name (és fizetési határidő, Incoterms)."))
    vs = {}
    try:
        vs = tb.voice.status() if tb is not None and getattr(tb, "voice", None) else {}
    except Exception:
        vs = {}
    rows.append(_row("voice", "funkció", "Hang: beszédfelismerés és felolvasás (Herald)", bool(vs.get("stt") and vs.get("tts")),
                     "menu.cmd → 9 (Hang telepítése: whisper.cpp + Piper, helyben).",
                     detail=f"felismerés: {'van' if vs.get('stt') else 'nincs'}, felolvasás: {'van' if vs.get('tts') else 'nincs'}"))
    cons = [n for n in ("quicksilver", "falcon", "wong") if _setting(st, f"watch.{n}.consent", "0") == "1"]
    rows.append(_row("watchers", "funkció", "Figyelők háttér-hozzájárulása (Quicksilver, Falcon, Wong)", len(cons) == 3,
                     "Gépház → Figyelők kártya → „Jóváhagyom a forrást” figyelőnként.", detail=f"{len(cons)}/3 jóváhagyva"))
    rows.append(_row("brave", "funkció", "Webkeresés kulcsa (Rose kutatás, opcionális)", integ_ok("brave"),
                     "Gépház → Integrációk → Brave Search (ingyenes kulcs)."))

    need = [r for r in rows if r["needed"]]
    return {"rows": rows, "ready": all(r["ok"] for r in need), "needed_ok": sum(r["ok"] for r in need),
            "needed_total": len(need), "ok": sum(r["ok"] for r in rows), "total": len(rows)}


def report_text(rep: dict) -> str:
    L = [f"Üzembe helyezés: alap {rep['needed_ok']}/{rep['needed_total']}, összesen {rep['ok']}/{rep['total']} beállítva"]
    for r in rep["rows"]:
        mark = "✓" if r["ok"] else ("✗" if r["needed"] else "·")
        L.append(f"  {mark} [{r['group']}] {r['name']}: {r['state']}" + (f" ({r['detail']})" if r["detail"] else "")
                 + (f"\n      → {r['todo']}" if r["todo"] else ""))
    return "\n".join(L)


def main(argv=None) -> int:
    from .terminal import build
    a = build()
    try:
        print(report_text(report(a)))
    finally:
        try:
            a.close()
        except Exception:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
