"""5.0 (F2) – tudás: levélmappa és weboldal a tudástárba, tanulás a javításaidból, magyar kérdés-válasz minőségmérő.

- Levél: a Gépházban / mondatban kijelölt IMAP-mappa(ák) új levelei (és a PDF/Office/szöveg mellékletek) CSAK OLVASVA kerülnek egy
  gyűjteménybe; óránként szinkronizál (a web-tick), a mappát nem módosítja. Forrás: „levél: tárgy (feladó, dátum)”.
- Weboldal: a Scout által olvasott oldal szövege egy gyűjteménybe; előtte Sentinel-promptinjekció-szűrés (magas szintnél nem menti).
- Javítás: „javítsd: <kérdés> → <helyes válasz>” – a következő hasonló kérdésnél ELŐSZÖR ezt mondja (forrás: a te javításod),
  és ugyanez a pár a minőségmérő kérdéssora is.
- Minőségmérő: a javítások + a saját kérdés-válasz párjaid alapján megnézi, hogy a keresés a legjobb 3 találatban megtalálja-e a
  helyes választ (a javítás felülírása NÉLKÜL) – százalék + előző méréshez képest.
A levél és a weboldal IDEGEN TARTALOM: a válaszoló modell karanténban (eszköz nélkül) dolgozik vele (lásd kbase.cite).
"""
import os
import re
import shutil
import tempfile

from .notebook import _fold, _terms

SCHEMA = """
CREATE TABLE IF NOT EXISTS kb_mail(id INTEGER PRIMARY KEY, coll TEXT NOT NULL, folder TEXT NOT NULL, last_uid INTEGER NOT NULL DEFAULT 0,
  uidvalidity TEXT NOT NULL DEFAULT '', last_sync TEXT NOT NULL DEFAULT '', last_error TEXT NOT NULL DEFAULT '', UNIQUE(coll, folder));
CREATE TABLE IF NOT EXISTS kb_fix(id INTEGER PRIMARY KEY, question TEXT NOT NULL, answer TEXT NOT NULL, terms TEXT NOT NULL, added TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS kb_qa_runs(id INTEGER PRIMARY KEY, ts TEXT NOT NULL, total INTEGER NOT NULL, hits INTEGER NOT NULL);
"""
MAX_MAIL_FOLDERS = 10
MAX_FIXES = 2000
ATT_EXTS = (".pdf", ".docx", ".xlsx", ".pptx", ".csv", ".txt", ".md")


class KnowError(Exception):
    pass


def ensure(kb):
    kb.db.executescript(SCHEMA)
    kb.db.commit()


# ---------------------------------------------------------------- szöveg betöltése (levél, web)
def ingest_text(kb, collection: str, key: str, name: str, text: str, kind: str, agent: str = None) -> dict:
    """Ál-útvonalas dokumentum (mail:… / web:…) – a mappafigyelés nem törli, a forrásellenőrzés nem hiányolja."""
    from .kbase import KBError, MAX_CHUNKS_PER_DOC
    from .notebook import chunks
    import hashlib
    text = (text or "").strip()
    if not text:
        raise KBError("nincs szöveg")
    c = kb.coll(collection, create=True, agent=agent)
    sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
    old = kb.db.execute("SELECT id, sha FROM kb_docs WHERE coll=? AND path=?", (c["id"], key)).fetchone()
    if old and old["sha"] == sha:
        return {"collection": c["name"], "doc": name, "chunks": 0, "skipped": True}
    rows = [p for p in chunks(text)][:MAX_CHUNKS_PER_DOC]
    with kb.db.lock:
        if old:
            kb.db.execute("DELETE FROM kb_chunks WHERE doc=?", (old["id"],))
            kb.db.execute("DELETE FROM kb_docs WHERE id=?", (old["id"],))
        did = kb.db.execute("INSERT INTO kb_docs(coll,path,name,sha,mtime,kind,pages,chunks,ocr,added) VALUES(?,?,?,?,?,?,?,?,?,?)",
                            (c["id"], key, name[:200], sha, 0, kind, 0, len(rows), 0, kb.clock().isoformat(timespec="seconds"))).lastrowid
        for i, part in enumerate(rows):
            kb.db.execute("INSERT INTO kb_chunks(coll,doc,pos,page,text,terms) VALUES(?,?,?,?,?,?)",
                          (c["id"], did, i, 0, part, " ".join(_terms(part))))
        kb.db.commit()
    kb._audit("kb.ingest_text", {"collection": c["name"], "kind": kind, "doc": name[:80], "chunks": len(rows)})
    emb = kb.embed_missing(c["id"], limit=200)
    return {"collection": c["name"], "doc": name, "chunks": len(rows), "embedded": emb["done"], "embed_note": emb["note"], "skipped": False}


def _att_text(kb, name: str, data: bytes) -> str:
    low = name.lower()
    if not low.endswith(ATT_EXTS):
        return ""
    d = tempfile.mkdtemp(prefix="alfred-att-")
    try:
        p = os.path.join(d, re.sub(r"[^\w.\- ]", "_", name)[:120] or "melleklet.txt")
        with open(p, "wb") as f:
            f.write(data)
        r = kb._read(p)
        return "\n\n".join(t for _, t in r["pages"])
    except Exception:
        return ""
    finally:
        shutil.rmtree(d, ignore_errors=True)


# ---------------------------------------------------------------- levélmappák
def mail_folders(kb) -> list:
    return [dict(r) for r in kb.db.execute("SELECT * FROM kb_mail ORDER BY coll, folder").fetchall()]


def mail_add(kb, mail, collection: str, folder: str) -> dict:
    if mail is None or not mail.configured():
        raise KnowError("a levelezés nincs beállítva (Gépház → Integrációk → IMAP)")
    folder = str(folder or "").strip()
    if not mail.FOLDER_RE.match(folder):
        raise KnowError("érvénytelen mappanév")
    if len(mail_folders(kb)) >= MAX_MAIL_FOLDERS:
        raise KnowError(f"legfeljebb {MAX_MAIL_FOLDERS} levélmappa figyelhető")
    c = kb.coll(collection, create=True)
    kb.db.execute("INSERT OR IGNORE INTO kb_mail(coll, folder) VALUES(?,?)", (c["name"], folder))
    kb.db.commit()
    kb._audit("kb.mail_folder", {"collection": c["name"], "folder": folder})
    return mail_sync(kb, mail, c["name"], folder)


def mail_remove(kb, collection: str, folder: str) -> bool:
    cur = kb.db.execute("DELETE FROM kb_mail WHERE coll=? COLLATE NOCASE AND folder=?", (collection, folder))
    kb.db.commit()
    return cur.rowcount > 0


def mail_sync(kb, mail, collection: str = None, folder: str = None, limit: int = 30) -> dict:
    """A kijelölt mappák új levelei a gyűjteménybe. Csak olvas; hibánál a mappa következő körben újra próbálkozik."""
    from .pepper import MailError
    tot = {"messages": 0, "attachments": 0, "errors": []}
    if mail is None or not mail.configured():
        return dict(tot, errors=["a levelezés nincs beállítva"])
    for r in mail_folders(kb):
        if collection and r["coll"].lower() != collection.lower():
            continue
        if folder and r["folder"] != folder:
            continue
        try:
            got = mail.fetch_folder(r["folder"], r["last_uid"], limit)
        except MailError as e:
            kb.db.execute("UPDATE kb_mail SET last_error=? WHERE id=?", (str(e)[:200], r["id"]))
            kb.db.commit()
            tot["errors"].append(f"{r['folder']}: {e}")
            continue
        last = r["last_uid"]
        if r["uidvalidity"] and got["uidvalidity"] and got["uidvalidity"] != r["uidvalidity"]:
            last = 0                                   # a szerver újraszámozta a mappát: elölről (a sha miatt nem duplikál)
        for m in got["messages"]:
            label = f"levél: {m['subject'] or '(nincs tárgy)'} ({m['from'][:60]}, {m['date'][:16]})"
            body = f"Tárgy: {m['subject']}\nFeladó: {m['from']}\nDátum: {m['date']}\n\n{m['text']}"
            try:
                if m["text"].strip():
                    ingest_text(kb, r["coll"], f"mail:{r['folder']}:{m['uid']}", label, body, "levél")
                    tot["messages"] += 1
                for name, data in m["attachments"]:
                    t = _att_text(kb, name, data)
                    if t.strip():
                        ingest_text(kb, r["coll"], f"mail:{r['folder']}:{m['uid']}:{name}", f"melléklet: {name} ({m['subject'][:60]})", t, "melléklet")
                        tot["attachments"] += 1
            except Exception as e:
                tot["errors"].append(f"{m['subject'][:40]}: {e}")
            last = max(last, m["uid"])
        kb.db.execute("UPDATE kb_mail SET last_uid=?, uidvalidity=?, last_sync=?, last_error='' WHERE id=?",
                      (last, got["uidvalidity"] or r["uidvalidity"], kb.clock().isoformat(timespec="seconds"), r["id"]))
        kb.db.commit()
    return tot


# ---------------------------------------------------------------- weboldal
def save_web(kb, scout, url: str, collection: str) -> dict:
    from .sentinel import scan_injection
    if scout is None:
        raise KnowError("nincs webolvasó")
    r = scout.read(url)
    text = r.get("text") or ""
    inj = scan_injection(text)
    if inj["level"] == "magas":
        raise KnowError("az oldalon erős promptinjekció-jel van (" + ", ".join(h["type"] for h in inj["hits"][:3]) + ") – nem mentem a tudástárba")
    title = (r.get("title") or r.get("url") or url)[:120]
    out = ingest_text(kb, collection, "web:" + r.get("url", url), f"weboldal: {title}", f"{title}\n{r.get('url', url)}\n\n{text}", "weboldal")
    out["warning"] = "közepes promptinjekció-jel: a szöveg adatként kezelve" if inj["level"] == "közepes" else ""
    return out


# ---------------------------------------------------------------- javítások
def _fix_terms(q: str) -> set:
    return set(_terms(q))


def correct(kb, question: str, answer: str) -> dict:
    q, a = " ".join(str(question or "").split())[:400], " ".join(str(answer or "").split())[:1500]
    if len(q) < 3 or len(a) < 1:
        raise KnowError("kérdés és helyes válasz is kell: „javítsd: <kérdés> → <helyes válasz>”")
    if kb.db.execute("SELECT COUNT(*) FROM kb_fix").fetchone()[0] >= MAX_FIXES:
        raise KnowError("túl sok javítás – a régieket a Memória oldalon nézd át")
    terms = " ".join(sorted(_fix_terms(q)))
    old = kb.db.execute("SELECT id FROM kb_fix WHERE terms=?", (terms,)).fetchone()
    if old:
        kb.db.execute("UPDATE kb_fix SET answer=?, question=?, added=? WHERE id=?", (a, q, kb.clock().isoformat(timespec="seconds"), old["id"]))
    else:
        kb.db.execute("INSERT INTO kb_fix(question, answer, terms, added) VALUES(?,?,?,?)", (q, a, terms, kb.clock().isoformat(timespec="seconds")))
    kb.db.commit()
    kb._audit("kb.correct", {"question": q[:80]})
    return {"question": q, "answer": a, "updated": bool(old)}


def find_fix(kb, question: str):
    qt = _fix_terms(question)
    if not qt:
        return None
    best, score = None, 0.0
    for r in kb.db.execute("SELECT * FROM kb_fix").fetchall():
        ft = set(r["terms"].split())
        if not ft:
            continue
        s = len(qt & ft) / max(len(ft), len(qt))
        if s > score:
            best, score = dict(r), s
    return best if score >= 0.6 else None


def fixes(kb) -> list:
    return [dict(r) for r in kb.db.execute("SELECT id, question, answer, added FROM kb_fix ORDER BY id DESC").fetchall()]


# ---------------------------------------------------------------- minőségmérő
def quality(kb, collection: str = None) -> dict:
    items = fixes(kb)
    if not items:
        raise KnowError("még nincs mérőkérdés: a javításaid („javítsd: <kérdés> → <helyes válasz>”) adják a kérdéssort")
    hits, misses = 0, []
    for it in items[:200]:
        res = kb.hybrid(it["question"], collection, k=3)
        want = set(_terms(it["answer"]))
        got = set()
        for h in res["hits"][:3]:
            got |= set(_terms(h["text"]))
        ok = bool(want) and len(want & got) / len(want) >= 0.6
        hits += ok
        if not ok:
            misses.append(it["question"])
    total = min(len(items), 200)
    prev = kb.db.execute("SELECT total, hits FROM kb_qa_runs ORDER BY id DESC LIMIT 1").fetchone()
    kb.db.execute("INSERT INTO kb_qa_runs(ts,total,hits) VALUES(?,?,?)", (kb.clock().isoformat(timespec="seconds"), total, hits))
    kb.db.commit()
    pct = round(100 * hits / total)
    prev_pct = round(100 * prev["hits"] / prev["total"]) if prev and prev["total"] else None
    return {"total": total, "hits": hits, "pct": pct, "prev_pct": prev_pct, "misses": misses[:10]}


# ---------------------------------------------------------------- eszközök
def add_tools(tb, kb):
    from .tools import Tool, ToolError
    from .kbase import KBError
    from .pepper import MailError
    from .scout import ScoutError
    ensure(kb)
    orig_cite = kb.cite

    def cite_with_fix(q, collection=None, agent=None):         # a javításod az első
        f = find_fix(kb, q)
        r = orig_cite(q, collection, agent)
        if f is None:
            return r
        return {"text": f"A javításod szerint ({f['added'][:10]}): {f['answer']}\n\n— A tudástár szerint —\n{r['text']}",
                "sources": ["[javítás] " + f["question"][:80]] + r["sources"]}
    kb.cite = cite_with_fix

    def guard(fn):
        def w(**kw):
            try:
                return fn(**kw)
            except (KnowError, KBError, MailError, ScoutError) as e:
                raise ToolError(str(e))
        return w

    def t_mail_folder(collection, folder, stop="0"):
        if str(stop) in ("1", "igen", "true"):
            ok = mail_remove(kb, collection, folder)
            return {"text": f"A(z) {folder} mappa figyelése leállt." if ok else "Ez a mappa nem volt figyelve."}
        r = mail_add(kb, getattr(tb, "mail", None), collection, folder)
        return {"text": f"A(z) „{folder}” levélmappa a(z) „{collection}” gyűjteménybe kerül (csak olvasva, óránként frissül). "
                        f"Most: {r['messages']} levél, {r['attachments']} melléklet." + ("\nHiba: " + "; ".join(r["errors"][:3]) if r["errors"] else "")}

    def t_mail_sync(collection=None):
        fs = mail_folders(kb)
        if not fs:
            return {"text": "Nincs figyelt levélmappa. Példa: „figyeld a Szállítók levélmappát a Beszerzés gyűjteménybe”"}
        r = mail_sync(kb, getattr(tb, "mail", None), collection)
        return {"text": f"Levélmappák szinkronizálva: {r['messages']} új levél, {r['attachments']} melléklet."
                        + ("\nHiba: " + "; ".join(r["errors"][:3]) if r["errors"] else "")
                        + "\nFigyelt mappák: " + ", ".join(f"{x['folder']} → {x['coll']}" for x in fs)}

    def t_save_web(url, collection):
        r = save_web(kb, getattr(tb, "scout", None), url, collection)
        if r.get("skipped"):
            return {"text": "Ez az oldal változatlanul már benne van a gyűjteményben."}
        return {"text": f"Elmentve a(z) „{r['collection']}” gyűjteménybe: {r['doc']} – {r['chunks']} rész." + (f"\n({r['warning']})" if r["warning"] else "")}

    def t_correct(question, answer):
        r = correct(kb, question, answer)
        return {"text": ("Frissítettem a javítást" if r["updated"] else "Megjegyeztem a javítást") +
                        f": „{r['question']}” → {r['answer']}\nLegközelebb ezt mondom először, és a minőségmérő is ezzel számol."}

    def t_quality(collection=None):
        r = quality(kb, collection)
        trend = "" if r["prev_pct"] is None else f" (előző mérés: {r['prev_pct']}%)"
        txt = f"Tudástár-minőség: {r['hits']}/{r['total']} kérdésnél a legjobb 3 találatban benne volt a helyes válasz – {r['pct']}%{trend}."
        if r["misses"]:
            txt += "\nNem találta: " + "; ".join(m[:60] for m in r["misses"][:5])
        return {"text": txt}

    tb.add(Tool("kb.mail_folder", "IMAP-levélmappa figyelése egy tudástár-gyűjteménybe, csak olvasva (collection, folder, stop?)", "write",
                {"collection": (str, True), "folder": (str, True), "stop": (str, False)}, guard(t_mail_folder), sensitive=True))
    tb.add(Tool("kb.mail_sync", "a figyelt levélmappák új leveleinek betöltése a tudástárba most (collection?)", "write",
                {"collection": (str, False)}, guard(t_mail_sync), sensitive=True))
    tb.add(Tool("kb.save_web", "weboldal szövegének mentése egy tudástár-gyűjteménybe, injekciószűréssel (url, collection)", "write",
                {"url": (str, True), "collection": (str, True)}, guard(t_save_web), sensitive=True))
    tb.add(Tool("kb.correct", "javítás megjegyzése: erre a kérdésre ez a helyes válasz (question, answer)", "write",
                {"question": (str, True), "answer": (str, True)}, guard(t_correct), sensitive=True))
    tb.add(Tool("kb.quality", "a tudástár magyar kérdés-válasz minőségének mérése a javításaid alapján (collection?)", "read",
                {"collection": (str, False)}, guard(t_quality), sensitive=True))
