"""C9 – Dr. Strange: Obsidian-tár (vault) importja a tudástárba.

- A tár mappáját CSAK olvassuk (semmit nem írunk bele). Kihagyjuk: .obsidian, .trash, rejtett mappák, nem .md fájlok.
- Jegyzetenként: YAML-frontmatter (title, tags, aliases), soron belüli #címkék, [[hivatkozás]] / [[cél|felirat]] /
  ![[beágyazás]]. A tudástárba a megtisztított szöveg megy (a hivatkozásból a felirat marad), fejlécként a cím, a
  címkék és a kimenő hivatkozások – így a „mit ír…” kérdések és a forrásmegjelölés a jegyzetre mutatnak.
- Újraimport: a változatlan jegyzet kimarad (hash), a tárból törölt jegyzet a gyűjteményből is kikerül.
- Összegzés: jegyzetek, címkék (top 8), törött hivatkozások, árva jegyzetek (se be-, se kimenő hivatkozás).
- A jegyzetek személyes adatok: az eszköz érzékeny (külső AI-hoz nem megy), a modell nem kap eszközt a tartalomhoz.
"""
import hashlib
import os
import re
from collections import Counter

MAX_NOTES = 3000
MAX_BYTES = 2 * 1024 * 1024
SKIP_DIRS = {".obsidian", ".trash", ".git", "node_modules"}
_FM = re.compile(r"\A---\s*\n(.*?)\n---\s*(?:\n|\Z)", re.S)
_LINK = re.compile(r"(!?)\[\[([^\[\]|#^]+)(?:#[^\[\]|]*)?(?:\^[^\[\]|]*)?(?:\|([^\[\]]+))?\]\]")
_TAG = re.compile(r"(?<![\w/&#])#([^\s#.,;:!?()\[\]{}\"'`]+)")
_CODE = re.compile(r"```.*?```|`[^`\n]*`", re.S)


_BLOCKED = {".ssh", ".gnupg", ".aws", "credentials", "protect", "crypto"}


class VaultError(Exception):
    pass


def _fm_list(v: str) -> list:
    v = v.strip()
    if v.startswith("[") and v.endswith("]"):
        return [x.strip().strip("'\"") for x in v[1:-1].split(",") if x.strip()]
    return [v.strip("'\"")] if v else []


def parse_frontmatter(text: str):
    """Egyszerű YAML-részhalmaz: kulcs: érték, kulcs: [a, b], és kulcs: + „- elem” sorok. -> (dict, törzs)"""
    m = _FM.match(text)
    if not m:
        return {}, text
    meta, key = {}, None
    for line in m.group(1).splitlines():
        if re.match(r"^\s*-\s+", line) and key:
            meta.setdefault(key, [])
            if isinstance(meta[key], list):
                meta[key].append(line.split("-", 1)[1].strip().strip("'\""))
            continue
        km = re.match(r"^([A-Za-z0-9_\-]+)\s*:\s*(.*)$", line)
        if km:
            key, val = km.group(1).lower(), km.group(2)
            meta[key] = _fm_list(val) if val.strip().startswith("[") else (val.strip().strip("'\"") if val.strip() else [])
    return meta, text[m.end():]


def parse_note(text: str, name: str) -> dict:
    meta, body = parse_frontmatter(text)
    tags = meta.get("tags") or meta.get("tag") or []
    tags = [tags] if isinstance(tags, str) else list(tags)
    plain = _CODE.sub(" ", body)
    tags += _TAG.findall(plain)
    tags = sorted({t.lstrip("#").strip().lower() for t in tags if t and t.strip("#").strip() and not t.strip("#").isdigit()})
    aliases = meta.get("aliases") or meta.get("alias") or []
    aliases = [aliases] if isinstance(aliases, str) else list(aliases)
    links, embeds = [], []
    for em, target, label in _LINK.findall(body):
        (embeds if em else links).append(target.strip())

    def repl(m):
        if m.group(1):
            return ""                                    # beágyazás (kép, másik jegyzet) – a szövegbe nem kerül
        return (m.group(3) or m.group(2)).strip()

    clean = _LINK.sub(repl, body)
    title = (meta.get("title") if isinstance(meta.get("title"), str) else "") or name
    head = [f"# {title}"]
    if aliases:
        head.append("Más néven: " + ", ".join(aliases))
    if tags:
        head.append("Címkék: " + ", ".join("#" + t for t in tags))
    if links:
        head.append("Hivatkozik: " + ", ".join(dict.fromkeys(links)))
    return {"title": title, "tags": tags, "aliases": aliases, "links": list(dict.fromkeys(links)), "embeds": embeds,
            "text": "\n".join(head) + "\n\n" + clean.strip()}


def scan(folder: str) -> list:
    out = []
    for root, dirs, files in os.walk(folder):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith(".") and d.lower() not in _BLOCKED)
        for f in sorted(files):
            if f.lower().endswith(".md") and not f.startswith("."):
                out.append(os.path.join(root, f))
                if len(out) > MAX_NOTES:
                    raise VaultError(f"a tár túl nagy (több mint {MAX_NOTES} jegyzet) – importálj egy almappát")
    return out


def _slug(s: str) -> str:
    from .text import fold
    s = re.sub(r"[^a-z0-9]+", "-", fold(s)).strip("-")
    return s[:40] or "tar"


def import_vault(kb, folder: str, collection: str = "", blocked=()) -> dict:
    folder = os.path.abspath(os.path.expanduser(str(folder or "").strip().strip("„”\"'")))
    if not os.path.isdir(folder):
        raise VaultError("nincs ilyen mappa (az Obsidian-tár teljes útvonala kell)")
    if {x.lower() for x in re.split(r"[\\/]", folder)} & set(blocked or ()):
        raise VaultError("ez a mappa védett (kulcsok, jelszótár, rendszer-beállítás) – innen nem importálok")
    files = scan(folder)
    if not files:
        raise VaultError("a mappában nincs .md jegyzet – biztos, hogy ez egy Obsidian-tár?")
    coll = (collection or "").strip() or "obsidian-" + _slug(os.path.basename(folder))
    notes, errors = {}, []
    stats = {"new": 0, "same": 0, "skipped_big": 0}
    for p in files:
        try:
            if os.path.getsize(p) > MAX_BYTES:
                stats["skipped_big"] += 1
                continue
            with open(p, "rb") as fh:
                raw = fh.read()
        except OSError as e:
            errors.append(f"{os.path.basename(p)}: {type(e).__name__}")
            continue
        name = os.path.splitext(os.path.basename(p))[0]
        n = parse_note(raw.decode("utf-8", "replace"), name)
        notes[p] = n
        if not n["text"].strip() or n["text"].strip() == f"# {n['title']}":
            continue                                     # üres jegyzet: a gráfban benne van, a tudástárban nincs
        sha = hashlib.sha256(raw).hexdigest()
        try:
            r = kb.ingest(coll, p, agent="archivum", sha=sha, text=n["text"],
                          name=os.path.relpath(p, folder).replace(os.sep, "/"), embed=False)
        except Exception as e:
            errors.append(f"{os.path.basename(p)}: {str(e)[:80]}")
            continue
        stats["same" if r.get("skipped") else "new"] += 1
    removed = _prune(kb, coll, folder, set(notes))
    emb = {"done": 0, "note": ""}
    try:
        emb = kb.embed_missing(kb.coll(coll)["id"], limit=400)
    except Exception:
        pass
    # gráf: hivatkozások feloldása név vagy álnév szerint (kis-nagybetű független), törött és árva jegyzetek
    index = {}
    for p, n in notes.items():
        index.setdefault(os.path.splitext(os.path.basename(p))[0].lower(), p)
        for a in n["aliases"]:
            index.setdefault(a.lower(), p)
    inbound, broken = Counter(), []
    for p, n in notes.items():
        for l in n["links"]:
            tgt = index.get(l.split("/")[-1].lower())
            if tgt:
                inbound[tgt] += 1
            else:
                broken.append((n["title"], l))
    orphans = [n["title"] for p, n in notes.items() if not n["links"] and not inbound[p]]
    tags = Counter(t for n in notes.values() for t in n["tags"])
    return {"collection": coll, "folder": folder, "notes": len(notes), **stats, "removed": removed, "errors": errors,
            "tags": tags.most_common(8), "broken": broken, "orphans": orphans, "embedded": emb.get("done", 0),
            "embed_note": emb.get("note", "")}


def _prune(kb, coll: str, folder: str, present: set) -> int:
    """A tárból eltűnt jegyzetek kivétele a gyűjteményből (csak ebből a tárból származók)."""
    try:
        c = kb.coll(coll)
    except Exception:
        return 0
    n = 0
    pref = folder + os.sep
    rows = kb.db.execute("SELECT id, path FROM kb_docs WHERE coll=?", (c["id"],)).fetchall()
    with kb.db.lock:
        for r in rows:
            if r["path"].startswith(pref) and r["path"] not in present:
                kb.db.execute("DELETE FROM kb_chunks WHERE doc=?", (r["id"],))
                kb.db.execute("DELETE FROM kb_docs WHERE id=?", (r["id"],))
                n += 1
        kb.db.commit()
    return n


def summary(r: dict) -> str:
    lines = [f"Obsidian-tár betöltve a(z) „{r['collection']}” gyűjteménybe: {r['notes']} jegyzet "
             f"(új/változott {r['new']}, változatlan {r['same']}" + (f", törölve {r['removed']}" if r["removed"] else "") +
             (f", túl nagy {r['skipped_big']}" if r["skipped_big"] else "") + ")."]
    if r["tags"]:
        lines.append("Leggyakoribb címkék: " + ", ".join(f"#{t} ({c})" for t, c in r["tags"]))
    if r["broken"]:
        lines.append(f"Törött hivatkozás: {len(r['broken'])} – pl. " +
                     "; ".join(f"{a} → [[{b}]]" for a, b in r["broken"][:3]))
    if r["orphans"]:
        lines.append(f"Árva jegyzet (se be-, se kimenő hivatkozás): {len(r['orphans'])} – pl. " + ", ".join(r["orphans"][:5]))
    if r["errors"]:
        lines.append(f"Nem sikerült: {len(r['errors'])} – " + "; ".join(r["errors"][:3]))
    if r.get("embed_note"):
        lines.append(r["embed_note"])
    lines.append(f"A tárba nem írtam semmit. Kérdezz így: „mit ír a(z) {r['collection']} a …-ról?”")
    return "\n".join(lines)


def add_tools(tb, kb, blocked=()):
    from .tools import Tool, ToolError

    def t_import(path, collection=""):
        try:
            return {"text": summary(import_vault(kb, path, collection, blocked))}
        except VaultError as e:
            raise ToolError(str(e))

    tb.add(Tool("vault.import", "Obsidian-tár (mappa) betöltése a tudástárba: címkék, [[hivatkozások]], törött és árva jegyzetek – "
                "a tárat csak olvassa (path, collection?)", "write", {"path": (str, True), "collection": (str, False)},
                t_import, sensitive=True))
