"""Önellenőrzés: minden eszköz, minden ügynök és az ügynökök közti kommunikáció – homokozóban.

Futtatás: `python -m alfred.selfcheck` (külön folyamatban; a menüben is). A teszt (`test_selfcheck`) minden
változtatásnál lefuttatja, így a fejlesztéssel párhuzamosan derül ki, ha egy eszköz vagy ügynök elromlik.

Homokozó: memóriabeli adatbázis (a valódi adatokhoz NEM nyúl), ideiglenes mappa, a hálózat, a külső programok,
a böngésző és a Windows-hívások (ctypes.windll) tiltva. Ezért ami csak Windowson vagy hálózattal megy, az itt
„ELŐFELTÉTEL” (érthető hibaüzenettel), nem „HIBA”. HIBA = programhiba (kivétel), rossz útvonal vagy rossz ügynök.

Mit néz:
  1. Ügynökök: azonosító, ≤ 15 eszköz, az alvónak nincs eszköze/modellje, minden eszköznek van gazdája,
     minden ébren lévő ügynöknek van legalább egy parancsa, ami el is jut hozzá.
  2. Parancsok: a Parancstár minden példamondata végig a magon (útválasztás → kapu → eszköz), egy közös
     munkamenetben, így a korábbi mondatok előállítják a későbbiek előfeltételét (ügyfél, jegyzet, kutatás…).
  2b. Mintafájlok: a fájlos eszközök (árlista, rendelések, számla-PDF, Word, Excel, füzet, gyűjtemény, kitakarás…)
     valódi, a homokozóban előállított mintafájlokkal is lefutnak, nem csak „nincs ilyen fájl” hibáig.
  3. Kommunikáció: koordinátor-átadás, eseménybusz ügynöktől ügynökig, közös memória jogosultsággal,
     több ügynökön átmenő lánc a kapun át (jóváhagyással).
"""
import contextlib
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time

OK, PRE, ERR, APPROVAL = "OK", "ELŐFELTÉTEL", "HIBA", "JÓVÁHAGYÁS"
# Szándékos, felhasználónak szóló hibák (hiányzó fájl, nincs hálózat, csak Windowson…): nem programhiba
EXPECTED = ("ToolError", "ToolOffline", "ConvError", "FlowError", "MemoryError_", "PermissionError", "ValueError")


def _blocked(*a, **k):
    raise OSError("önellenőrzés: a homokozóban tiltva")


class _NoWin:
    def __getattr__(self, name):
        raise OSError("önellenőrzés: Windows-hívás a homokozóban tiltva")


@contextlib.contextmanager
def sandbox():
    """Ideiglenes mappa + tiltott hálózat, külső program, böngésző és Windows-hívás. Kilépéskor minden visszaáll."""
    import webbrowser
    tmp = tempfile.mkdtemp(prefix="alfred-onellenorzes-")
    keys = ("HOME", "APPDATA", "LOCALAPPDATA", "USERPROFILE", "TEMP", "TMP", "ALFRED_HOME")
    old_env = {k: os.environ.get(k) for k in keys}
    old_cwd = os.getcwd()
    patches = [(socket.socket, "connect"), (socket, "create_connection"), (socket, "getaddrinfo"),
               (subprocess, "Popen"), (subprocess, "run"), (subprocess, "call"), (subprocess, "check_call"),
               (subprocess, "check_output"), (os, "system"), (os, "startfile"), (webbrowser, "open")]
    saved = [(o, n, getattr(o, n)) for o, n in patches if hasattr(o, n)]
    try:
        import ctypes
        win = getattr(ctypes, "windll", None)
    except Exception:                                  # pragma: no cover
        ctypes, win = None, None
    old_tempdir = tempfile.tempdir
    try:
        for k in keys:
            os.environ[k] = tmp
        os.chdir(tmp)
        tempfile.tempdir = tmp                         # minden ideiglenes mappa (Kimenet, dokumentumok) is a homokozóba
        for o, n, _ in saved:
            setattr(o, n, _blocked)
        if win is not None:
            ctypes.windll = _NoWin()
        yield tmp
    finally:
        for o, n, f in saved:
            setattr(o, n, f)
        if win is not None:
            ctypes.windll = win
        os.chdir(old_cwd)
        tempfile.tempdir = old_tempdir
        for k, v in old_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(tmp, ignore_errors=True)


def build(tmp: str, clock=None):
    """Egy teljes, de üres Alfréd a homokozóban (memóriabeli adatbázis, offline Oracle, gyári válaszadó modell)."""
    from datetime import datetime
    from .core import Alfred
    from .events import EventBus
    from .llm import FakeLLM
    from .oracle import OracleToolkit
    from .registry import Registry
    from .store import Store
    from .tools import build_toolbox
    clock = clock or datetime.now
    store = Store(":memory:", clock)
    llm = FakeLLM(["Rendben."] * 100000)
    bus = EventBus(clock=clock)
    oracle = OracleToolkit(env={}, online=lambda: False, http_post=_blocked)
    tb = build_toolbox(store, clock, oracle, llm=llm, bus=bus)
    fx = getattr(tb, "fx", None)
    if fx is not None:
        fx.fetch = _blocked
    if getattr(tb, "flows", None) is not None:
        tb.flows.dir = os.path.join(tmp, "lancok")
        os.makedirs(tb.flows.dir, exist_ok=True)
    reg = Registry(os.path.join(tmp, "ugynokok"), tb)
    return Alfred(store, llm, tb, reg, os.urandom(32), clock, bus=bus)


def _classify_err(err: str) -> str:
    return PRE if err.split("(", 1)[0] in EXPECTED else ERR


# --------------------------------------------------------------------------- 1. ügynökök (statikus)
def check_agents(a) -> list:
    from .roster import ROSTER, owner_of, validate_roster, BY_ID
    out = []
    names = set(a.toolbox.names())
    for e in validate_roster(ROSTER, names):
        out.append({"check": "ügynök", "status": ERR, "text": e})
    for t in sorted(names):
        if owner_of(t) not in BY_ID:
            out.append({"check": "ügynök", "status": ERR, "text": f"{t}: a gazdája ({owner_of(t)}) nincs a csapatban"})
    return out


# --------------------------------------------------------------------------- 2. parancsok
def check_commands(a, progress=None) -> list:
    from .commands import CATALOG
    from .roster import owner_of
    res = []
    for i, (ag, grp, shown, ex, desc, expect, risk) in enumerate(CATALOG):
        a.slot = None
        rec = {"check": "parancs", "agent": ag, "ex": ex, "expect": expect, "risk": risk}
        t0 = time.time()
        try:
            r = a.router.route(ex)
            got = r.name if r.kind == "intent" else (f"command:{r.name}" if r.kind == "command" else r.name)
            rec["owner"] = owner_of(r.name) if r.kind == "intent" else "alfred"
            if got != expect and not (expect.startswith("command:") and r.kind == "command") and r.kind != "wizard":
                rec.update(status=ERR, text=f"rossz útvonal: {got} (várt: {expect})")
            else:
                rep = a.handle(ex)
                text = rep.text or ""
                if rep.kind == "approval":
                    # írás a homokozóban mehet; külső/pusztító: csak azt nézzük, hogy a kapu megállítja
                    if risk in ("external", "destructive"):
                        a.handle("nem")
                        rec.update(status=APPROVAL, text="jóváhagyást kért (helyes)")
                        res.append(rec)
                        continue
                    rep = a.handle("igen")
                    text = rep.text or ""
                if rep.kind == "question":
                    a.handle("mégse")
                tr = a.store.traces(1)
                err = (tr[0].get("err") or "") if tr else ""
                ok = bool(tr[0].get("ok")) if tr else True
                ran = [t["tool"] for t in (tr[0].get("tools") or []) if t.get("ok")] if tr else []
                risky = [t for t in ran if t in a.toolbox.tools and a.toolbox.get(t).risk in ("external", "destructive")]
                if risky:
                    rec.update(status=ERR, text="jóváhagyás nélkül lefutott: " + ", ".join(risky))
                elif risk in ("external", "destructive"):
                    # a kapu előtt megállt (nincs kulcs, offline, nincs mit törölni) – semmi nem ment ki, semmi nem tűnt el
                    rec.update(status=PRE, text="megállt a kapu előtt: " + (err or (text.splitlines() or [""])[0])[:160])
                elif ok:
                    rec.update(status=OK, text=text.splitlines()[0][:140] if text else "")
                else:
                    rec.update(status=_classify_err(err), text=err[:200])
        except Exception as e:                                    # a mag elvileg mindent elkap – ha mégsem, az hiba
            rec.update(status=ERR, text="kivétel: " + repr(e)[:200])
            a.slot = None
        rec["ms"] = int((time.time() - t0) * 1000)
        res.append(rec)
        if progress:
            progress(i + 1, len(CATALOG))
    return res


def check_reach(a, cmd_results: list) -> list:
    """Minden ébren lévő, eszközzel bíró ügynökhöz legalább egy parancs eljut (OK / előfeltétel / jóváhagyás)."""
    from .roster import ROSTER
    reached = {}
    for r in cmd_results:
        if r.get("status") in (OK, PRE, APPROVAL) and r.get("owner"):
            reached.setdefault(r["owner"], 0)
            reached[r["owner"]] += 1
    out = []
    for ag in ROSTER:
        if ag.active and ag.tools:
            n = reached.get(ag.id, 0)
            out.append({"check": "ügynök", "agent": ag.id, "status": OK if n else ERR,
                        "text": f"{ag.team}: {n} parancs jutott el hozzá" if n else f"{ag.team}: egyetlen parancs sem jut el hozzá"})
        elif not ag.active:
            out.append({"check": "ügynök", "agent": ag.id, "status": OK, "text": f"{ag.team}: alszik (nincs eszköze, nincs modellje)"})
    return out


# --------------------------------------------------------------------------- 2b. mintafájlok
def sample_pdf(path: str, lines: list):
    """Kicsi, érvényes PDF (Helvetica, WinAnsi) szöveges sorokkal – a beépített pdfminer és a pdftotext is olvassa."""
    def esc(t):
        return t.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    stream = ("BT /F1 11 Tf 50 780 Td 14 TL " + " ".join(f"({esc(x)}) Tj T*" for x in lines) + " ET").encode("cp1252", "replace")
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
            b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"]
    out, offs = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offs.append(len(out))
        out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    x = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % o for o in offs)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, x)
    with open(path, "wb") as f:
        f.write(out)


ASZF = ["Altalanos Szerzodesi Feltetelek - Femker Kft", "1. Fizetesi hatarido: a szamla kelte utan 60 nap.",
        "2. Kesedelmi kamat: a Ptk. szerinti kamat plusz napi 1% kotber.", "3. A szallito felelossege a vetelar 10%-ara korlatozodik.",
        "4. Szavatossag: 6 honap, kizarolag gyartasi hibara.", "5. Joghatosag: Budapesti Torvenyszek, magyar jog.",
        "6. Vis maior eseten a szallito mentesul a teljesites alol.", "7. A tulajdonjog a teljes vetelar kifizeteseig a szallitonal marad.",
        "8. Arvaltozas: a szallito 30 napos ertesitessel modosithatja az arakat."]


def make_samples(a, tmp: str) -> dict:
    from .office import write_docx, write_xlsx
    d = os.path.join(tmp, "minta")
    for sub in ("heti", "Szabvanyok", "Dokumentumok", "riport"):
        os.makedirs(os.path.join(d, sub), exist_ok=True)
    p = lambda *x: os.path.join(d, *x)
    write_xlsx(p("arlista.xlsx"), [("Árlista", [["Kód", "Megnevezés", "Egység", "Nettó ár", "ÁFA"],
                                                ["TERV-01", "Tervezés", "óra", 15000, 27], ["TEL-01", "telepítés", "db", 8000, 27]])])
    write_xlsx(p("regi.xlsx"), [("A", [["Kód", "Megnevezés", "Nettó ár"], ["A-100", "csavar", 10], ["A-200", "anya", 5]])])
    write_xlsx(p("uj.xlsx"), [("A", [["Kód", "Megnevezés", "Nettó ár"], ["A-100", "csavar", 12], ["A-300", "alátét", 3]])])
    for i in (1, 2):
        write_xlsx(p("heti", f"het{i}.xlsx"), [("H", [["Tétel", "Mennyiség"], [f"csavar{i}", 10 * i]])])
    write_xlsx(p("nyitott.xlsx"), [("R", [["Rendelésszám", "Beszállító", "Tétel", "Cikkszám", "Mennyiség", "Egységár", "Pénznem",
                                          "Várt érkezés"], ["4512", "Fémker Kft", "A-100 csavar", "A-100", 500, 12, "HUF", "2030-12-28"]])])
    sample_pdf(p("szamla.pdf"), ["SZAMLA", "Szamlaszam: SZ-2026-001", "Elado: Femker Kft", "Adoszam: 12345678-2-42",
                                 "Teljesites: 2026.12.01", "Fizetesi hatarido: 2026.12.15", "Netto: 5400 Ft", "AFA 27%: 1458 Ft",
                                 "Brutto: 6858 Ft"])
    sample_pdf(p("ajanlat.pdf"), ["Arajanlat", "A-100 csavar 12 Ft", "A-200 anya 5 Ft"])
    sample_pdf(p("aszf.pdf"), ASZF)
    sample_pdf(p("szerzodes.pdf"), ["Keretszerzodes", "A fizetesi hatarido 30 nap a szamla kezhezvetelet koveto naptol.",
                                    "Szallitasi hatarido: 5 munkanap."])
    sample_pdf(p("Szabvanyok", "MSZ EN 206.pdf"), ["MSZ EN 206 beton", "A betonfedes minimuma kulteri elemnel 35 mm.",
                                                   "Belteri elemnel a betonfedes 25 mm."])
    write_docx(p("v1.docx"), [("p", "A szerződés 2025. évre szól."), ("p", "Az ár 100 Ft."), ("p", "Fizetés 30 napon belül.")])
    write_docx(p("v2.docx"), [("p", "A szerződés 2026. évre szól."), ("p", "Az ár 120 Ft."), ("p", "Fizetés 30 napon belül.")])
    write_docx(p("oneletrajz.docx"), [("p", "Kiss Anna, telefon: +36 30 123 4567, e-mail: anna@example.com")])
    for n in ("a.txt", "b.txt"):
        with open(p("Dokumentumok", n), "w", encoding="utf-8") as f:
            f.write("ugyanaz a tartalom")
    with open(p("riport", "beallitas.txt"), "w", encoding="utf-8") as f:
        f.write("api_" + "key = " + "sk-" + "x" * 40)            # darabolva: a repó titokkeresője ne jelezze
    so = a.toolbox.stark.out.root
    write_docx(os.path.join(so, "szerződés.docx"), [("p", "Érvényes 2025-ig.")])
    write_docx(os.path.join(so, "ajánlat.docx"), [("p", "Ajánlat.")])
    write_xlsx(os.path.join(so, "árak.xlsx"), [("A", [["Termék", "Nettó"], ["csavar", 10], ["anya", 20], ["alátét", 5]])])
    return {"d": d, "p": p}


def sample_script(p) -> list:
    """(mondat, várt eszköz) – egymásra épülő forgatókönyv; a None-os sor előkészítés."""
    return [
        ("ügyfél felvétele: Kiss Anna, anna@example.com", None),
        (f"töltsd be az árlistát: {p('arlista.xlsx')}", "price.import"),
        ("árajánlat Kiss Annának: TERV-01 x2, telepítés 3", "quote.create"),
        (f"ellenőrizd a számlát: {p('szamla.pdf')}", "invoice.check"),
        (f"töltsd be a rendeléseket: {p('nyitott.xlsx')}", "order.import"),
        ("a 4512 megérkezett", "order.update"),
        ("emlékeztess 2 nappal a 4512 várt beérkezése előtt", "order.remind"),
        ("vesd össze a visszaigazolást a 4512 megrendeléssel: A-100 csavar 450 db 12 Ft", "po.confirm_check"),
        ("a 4512 rendelés 5 napot csúszik, oka: határátkelő", "letter.supplier"),
        ("töltsd ki a cmr-adatlapot a 4512 alapján", "shipdoc.fill"),
        ("cseréld a szerződés.docx-ben: 2025 → 2026", "doc.edit"),
        ("árak.xlsx B3 legyen 1500", "sheet.update"),
        ("rendezd az árak.xlsx Nettó szerint csökkenő", "sheet.sort"),
        (f"alakítsd szöveggé: {p('szamla.pdf')}", "doc.convert"),
        (f"hasonlítsd össze a régi és az új árlistát: {p('regi.xlsx')}, {p('uj.xlsx')}", "pricelist.compare"),
        (f"fűzd össze az exceleket: {p('heti')}", "excel.merge"),
        (f"kimutatás: {p('nyitott.xlsx')} Beszállító szerint, érték: Mennyiség", "xlsx.pivot"),
        ("készíts oszlopdiagramot az árak.xlsx-ből", "xlsx.chart"),
        (f"nézd át az ÁSZF-et: {p('aszf.pdf')}", "asf.check"),
        (f"tedd a keretszerződés füzetbe: {p('szerzodes.pdf')}", "nb.add"),
        ("keretszerződés füzet: mennyi a fizetési határidő?", "nb.ask"),
        ("foglald össze a keretszerződés füzetet", "nb.summary"),
        (f"tedd a Szabványok gyűjteménybe: {p('Szabvanyok', 'MSZ EN 206.pdf')}", "kb.ingest"),
        (f"tedd a Szabványok gyűjteménybe: {p('Szabvanyok')}", "doc.index"),
        ("mit ír a Szabványok gyűjtemény a betonfedésről?", "kb.cite"),
        (f"nyerd ki a mezőket: {p('szamla.pdf')}", "doc.extract_fields"),
        (f"milyen dokumentum ez: {p('szamla.pdf')}", "doc.classify"),
        (f"mutasd a táblázatokat: {p('ajanlat.pdf')}", "doc.table_extract"),
        (f"keress duplikátumot: {p('Dokumentumok')}", "doc.dedupe"),
        (f"takard ki a személyes adatokat: {p('oneletrajz.docx')} nevek: Kiss Anna", "doc.redact"),
        (f"hasonlítsd össze: {p('v1.docx')} és {p('v2.docx')}", "doc.compare"),
        (f"keress titkot: {p('riport')}", "security.secret_scan"),
        ("új kapcsolat: Kati (barát)", None),
        ("új kapcsolat: Katalin (barát)", None),
        ("vond össze a kapcsolatokat: Kati és Katalin", "contact.merge"),
    ]


def check_samples(tmp: str) -> list:
    """Friss homokozó-példány + mintafájlok: a fájlos eszközök valódi bemenettel is lefutnak."""
    from .roster import owner_of
    a = build(tmp)
    sm = make_samples(a, tmp)
    out = []
    for ex, want in sample_script(sm["p"]):
        a.slot = None
        rec = {"check": "mintafájl", "ex": ex.replace(sm["d"], "<minta>"), "expect": want or ""}
        try:
            r = a.router.route(ex)
            rec["owner"] = owner_of(r.name)
            rep, n = a.handle(ex), 0
            while rep.kind == "approval" and n < 5:
                rep, n = a.handle("igen"), n + 1
            if rep.kind == "question":
                a.handle("mégse")
            tr = a.store.traces(1)
            ok = bool(tr[0].get("ok")) if tr else True
            err = (tr[0].get("err") or "") if tr else ""
            if want and r.name != want:
                rec.update(status=ERR, text=f"rossz útvonal: {r.name} (várt: {want})")
            elif ok:
                rec.update(status=OK, text=((rep.text or "").splitlines() or [""])[0][:140])
            else:
                rec.update(status=ERR, text=err[:200])              # mintafájllal már nincs „várható” hiba
        except Exception as e:
            rec.update(status=ERR, text="kivétel: " + repr(e)[:200])
        if want:
            out.append(rec)
        elif rec.get("status") == ERR:
            rec["text"] = "előkészítés: " + rec["text"]
            out.append(rec)
    return out


# --------------------------------------------------------------------------- 3. kommunikáció
def check_bus(a) -> list:
    """Eseménybusz: minden ügynök küld a következőnek; mindegyik megkapja; egy hibás feliratkozó nem állítja meg."""
    from .roster import ROSTER
    bus = a.bus
    if bus is None:
        return [{"check": "kommunikáció", "status": ERR, "text": "nincs eseménybusz"}]
    got = {}
    ids = [x.id for x in ROSTER]
    bus.subscribe(lambda ev: (_ for _ in ()).throw(RuntimeError("hibás feliratkozó")), "selfcheck.")
    for aid in ids:
        bus.subscribe(lambda ev, me=aid: got.setdefault(me, []).append(ev["data"].get("from")), f"selfcheck.to.{aid}")
    for i, aid in enumerate(ids):
        bus.publish(f"selfcheck.to.{ids[(i + 1) % len(ids)]}", **{"from": aid})
    bad = [aid for i, aid in enumerate(ids) if got.get(aid) != [ids[i - 1]]]
    return [{"check": "kommunikáció", "status": ERR if bad else OK,
             "text": ("eseménybusz: nem kapta meg: " + ", ".join(bad)) if bad else
             f"eseménybusz: {len(ids)} ügynök körbeküldte egymásnak, mind megérkezett (hibás feliratkozó mellett is)"}]


def check_memory(a) -> list:
    """Közös memória: az író ügynök emléke a többinek elérhető; a pénzügyi névteret csak a Kassza (és Alfréd) látja."""
    from .roster import ROSTER
    from .sharedmem import ACL
    mem = getattr(a.toolbox, "memory", None)
    if mem is None:
        return [{"check": "kommunikáció", "status": ERR, "text": "nincs közös memória"}]
    out = []
    mem.remember("chronos", "general", "önellenőrzés: a megbeszélés kedden 10-kor van")
    readers = sorted(ACL["read"]["general"])
    miss = [r for r in readers if not mem.recall(r, "general", "önellenőrzés: a megbeszélés")]
    out.append({"check": "kommunikáció", "status": ERR if miss else OK,
                "text": ("közös memória: nem látja: " + ", ".join(miss)) if miss else
                f"közös memória: Chronos emlékét {len(readers)} ügynök látja"})
    mem.remember("kassza", "finance", "önellenőrzés: havi keret 100000 Ft")
    leak = [x.id for x in ROSTER if x.id not in ("alfred", "kassza") and mem.recall(x.id, "finance", "önellenőrzés")]
    out.append({"check": "kommunikáció", "status": ERR if leak else OK,
                "text": ("pénzügyi emlék kiszivárgott: " + ", ".join(leak)) if leak else
                "közös memória: a pénzügyi emléket csak a Kassza és Alfréd látja"})
    try:
        mem.remember("oracle", "finance", "önellenőrzés: tilos")
        out.append({"check": "kommunikáció", "status": ERR, "text": "az Oracle írhatott a pénzügyi névtérbe"})
    except PermissionError:
        out.append({"check": "kommunikáció", "status": OK, "text": "közös memória: az Oracle (külső AI) nem írhat pénzügyi adatot"})
    return out


def check_chain(a) -> list:
    """Lánc négy ügynökön át (Archívum → Friday → Chronos → Alfréd), a kapun át; írásnál jóváhagyással."""
    from .roster import owner_of
    fl = getattr(a.toolbox, "flows", None)
    if fl is None or not fl.dir:
        return [{"check": "kommunikáció", "status": ERR, "text": "nincs láncmotor"}]
    steps = [{"tool": "note.add", "args": {"text": "önellenőrzés: lánc-jegyzet"}},
             {"tool": "task.add", "args": {"title": "önellenőrzés: lánc-feladat"}},
             {"tool": "calendar.list", "args": {}},
             {"tool": "time.now", "args": {}}]
    with open(os.path.join(fl.dir, "onellenorzes.json"), "w", encoding="utf-8") as f:
        json.dump({"name": "onellenorzes", "title": "Önellenőrzés", "steps": steps}, f, ensure_ascii=False)
    a.slot = None
    rep = a._flow_run("onellenorzes")
    n = 0
    while rep.kind == "approval" and n < 10:
        rep, n = a.handle("igen"), n + 1
    rows = a.store.db.execute("SELECT status, log FROM flow_runs ORDER BY id DESC LIMIT 1").fetchone()
    log = json.loads(rows["log"]) if rows else []
    agents = {owner_of(s["tool"]) for s in steps}
    bad = [x for x in log if "hiba" in x]
    ok = rows is not None and rows["status"] == "kész" and not bad
    notes = a.store.db.execute("SELECT COUNT(*) FROM notes WHERE text LIKE '%lánc-jegyzet%'").fetchone()[0] \
        if _has_table(a.store, "notes") else 1
    ok = ok and notes > 0
    return [{"check": "kommunikáció", "status": OK if ok else ERR,
             "text": (f"lánc: {len(steps)} lépés {len(agents)} ügynökön át ({', '.join(sorted(agents))}), jóváhagyással, kész"
                      if ok else f"lánc: {rows['status'] if rows else 'nem indult'} – " + "; ".join(bad or log)[:200])}]


def _has_table(store, name: str) -> bool:
    return bool(store.db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone())


def check_handoff(a) -> list:
    """Koordinátor: a terv (Team.plan) ugyanannak az ügynöknek adja a kérést, akié az eszköz; a kockázat a kapuhoz kerül."""
    from .roster import Team, owner_of
    from .commands import CATALOG
    team = Team(a)
    bad, n = [], 0
    for ag, grp, shown, ex, desc, expect, risk in CATALOG:
        if ":" in expect or "." not in expect or expect not in a.toolbox.tools:
            continue
        p = team.plan(ex)
        n += 1
        if p["kind"] == "intent" and p["agent"] != owner_of(p["tool"]):
            bad.append(ex)
        if p["kind"] == "intent" and p["risk"] in ("destructive", "external") and not p["needs_approval"]:
            bad.append(ex + " (nincs jóváhagyás)")
    return [{"check": "kommunikáció", "status": ERR if bad else OK,
             "text": ("koordinátor-átadás hibás: " + "; ".join(bad[:5])) if bad else
             f"koordinátor-átadás: {n} kérés a megfelelő ügynökhöz, a pusztító/külső mind jóváhagyással"}]


# --------------------------------------------------------------------------- futtatás
def run(progress=None) -> dict:
    t0 = time.time()
    with sandbox() as tmp:
        a = build(tmp)
        items = check_agents(a)
        cmds = check_commands(a, progress)
        items += check_reach(a, cmds)
        for fn in (check_handoff, check_bus, check_memory, check_chain):
            try:
                items += fn(a)
            except Exception as e:
                items.append({"check": "kommunikáció", "status": ERR, "text": f"{fn.__name__}: kivétel – {e!r}"[:200]})
        items += cmds
        items += check_samples(tmp)
    tools = len(a.toolbox.names())
    count = {}
    for it in items:
        count[it["status"]] = count.get(it["status"], 0) + 1
    return {"items": items, "count": count, "tools": tools, "commands": len(cmds),
            "samples": sum(1 for it in items if it["check"] == "mintafájl"),
            "errors": [it for it in items if it["status"] == ERR], "seconds": round(time.time() - t0, 1)}


def report(res: dict) -> str:
    c = res["count"]
    lines = [f"Önellenőrzés ({res['seconds']} mp): {res['tools']} eszköz, {res['commands']} parancsmondat, "
             f"{res['samples']} mintafájlos lépés.",
             f"OK {c.get(OK, 0)} · előfeltétel {c.get(PRE, 0)} · jóváhagyást kért {c.get(APPROVAL, 0)} · HIBA {c.get(ERR, 0)}", ""]
    for it in res["items"]:
        if it["check"] not in ("parancs", "mintafájl"):
            lines.append(f"[{it['status']}] {it['text']}")
    smp = [it for it in res["items"] if it["check"] == "mintafájl"]
    if smp:
        lines.append(f"[{ERR if any(it['status'] == ERR for it in smp) else OK}] mintafájlok: "
                     f"{sum(it['status'] == OK for it in smp)}/{len(smp)} fájlos eszköz lefutott valódi bemenettel")
    if res["errors"]:
        lines += ["", "Hibák:"] + [f"  {it.get('agent', '')} | {it.get('ex', '')} | {it['text']}" for it in res["errors"]]
    pre = [it for it in res["items"] if it["status"] == PRE]
    if pre:
        lines += ["", "Előfeltétel hiányzik (a homokozóban várható: nincs fájl, hálózat vagy Windows):"]
        lines += [f"  {it.get('agent', '')} | {it.get('ex', '')} | {it['text'][:120]}" for it in pre]
    return "\n".join(lines)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    res = run(progress=lambda i, n: (i % 50 == 0 or i == n) and print(f"  {i}/{n} parancs…", flush=True))
    print(report(res))
    if "--json" in argv:
        p = argv[argv.index("--json") + 1]
        with open(p, "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=1)
    return 1 if res["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
