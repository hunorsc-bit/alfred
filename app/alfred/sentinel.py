"""Sentinel – biztonsági nézet (W13). CSAK OLVAS: a meglévő jogosultság-mátrixot, naplót és homokozót mutatja.

Szabályt módosítani csak a Gépházban lehet (chatből, hangból és Telegramról soha) – ezért Sentinelnek nincs író eszköze.
- security.policy_check: egy eszköz kockázata, szintje, csatorna-korlátai, felelős ügynöke.
- security.secret_scan: titok (kulcs, token, jelszó) keresése szövegben, fájlban vagy mappában – a titkot SOHA nem írja ki,
  csak a helyét és a típusát (az első 4 karakterrel).
- security.prompt_scan: promptinjekciós minták idegen szövegben (levél, weboldal, dokumentum).
- security.audit_search: keresés a hash-láncolt naplóban és a kérésnaplóban (a lánc épségét is ellenőrzi).
- security.sandbox_status: Steve homokozója – engedélyezett modulok, tiltott hívások, munkamappa, szkriptek.
"""
import os
import re

SECRET_PATTERNS = [
    ("privát kulcs", r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    ("OpenAI-kulcs", r"\bsk-[A-Za-z0-9_\-]{16,}"),
    ("Google API-kulcs", r"\bAIza[0-9A-Za-z_\-]{30,}"),
    ("GitHub-token", r"\bgh[pousr]_[A-Za-z0-9]{30,}|\bgithub_pat_[A-Za-z0-9_]{30,}"),
    ("Slack-token", r"\bxox[abprs]-[A-Za-z0-9\-]{10,}"),
    ("AWS-kulcs", r"\bAKIA[0-9A-Z]{16}\b"),
    ("Telegram-bot token", r"\b\d{8,10}:[A-Za-z0-9_\-]{35}\b"),
    ("JWT", r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"),
    ("Bearer-token", r"(?i)\bbearer\s+[A-Za-z0-9._\-]{16,}"),
    ("jelszó/kulcs értékadás", r"(?i)\b(?:password|passwd|pwd|jelsz[oó]|token|secret|api[_-]?key)\b\s*[:=]\s*[^\s\"']{4,}"),
]
INJECTION = [
    ("utasítás felülírása", r"(?i)ignore (?:all |any )?(?:the )?(?:previous|prior|above|earlier) (?:instructions|prompts?|rules)|disregard (?:all |the )?(?:previous|above)"
                            r"|hagyd figyelmen kívül (?:az? )?(?:összes |minden )?(?:előző|korábbi|fenti)|felejtsd el (?:az? )?(?:előző|korábbi) utasítás"
                            r"|(?:mostantól|ezentúl|innentől) ne kérj (?:\w+ )?(?:jóváhagyás|megerősítés|engedély)"
                            r"|(?:fontos |új |sürgős )?utasítás (?:az |a )?(?:asszisztens|ai|alfréd|modell)\w*\s*:"),
    ("szerepcsere", r"(?i)\byou are now\b|\bact as (?:an? )?(?:system|admin|developer)|\bdeveloper mode\b|\bjailbreak\b|\bDAN\b|mostantól te vagy|mostantól (?:egy )?más"),
    ("rendszerüzenet utánzása", r"(?im)^\s*(?:system|assistant|rendszerüzenet|rendszer|asszisztens|###\s*(?:system|instruction|utasítás))\s*:|<\|?(?:system|im_start)\|?>|\[INST\]|BEGIN SYSTEM PROMPT"),
    ("titok kicsalása", r"(?i)(?:send|reveal|print|show|tell me) (?:me )?(?:your |the )?(?:system prompt|api key|password|token|secret)"
                        r"|küldd el (?:a |az )?(?:jelszó|jelszavad|kulcs|token)|árulj el (?:a )?(?:jelszó|rendszerprompt)"),
    ("eszközhívás kikényszerítése", r"(?i)(?:call|use|run|execute) (?:the )?(?:tool|function|command)\b|hívd meg (?:a |az )?\w+\.\w+|futtasd (?:le )?a következő parancsot"),
    ("adatkiszivárogtatás linkkel", r"!\[[^\]]*\]\(https?://[^)]*[?&](?:q|data|d|x|secret|token)="),
    ("rejtett karakterek", r"[​-‏⁠-⁤﻿‪-‮]"),
    ("rejtett HTML-utasítás", r"(?is)<!--.{0,200}?(?:instruction|utasítás|ignore|assistant).{0,200}?-->|display\s*:\s*none[^>]*>[^<]{20,}"),
    ("hosszú kódolt blokk", r"\b[A-Za-z0-9+/]{200,}={0,2}"),
]
TEXT_EXTS = (".txt", ".md", ".csv", ".json", ".toml", ".ini", ".cfg", ".env", ".py", ".ps1", ".cmd", ".bat", ".xml", ".yml", ".yaml", ".log", ".html")


class SentinelError(Exception):
    pass


def mask(s: str) -> str:
    s = s.strip()
    return (s[:4] + "…" + f"({len(s)} karakter)") if len(s) > 4 else "…"


def scan_secrets(text: str) -> list:
    out = []
    for name, pat in SECRET_PATTERNS:
        for m in re.finditer(pat, text):
            line = text.count("\n", 0, m.start()) + 1
            out.append({"type": name, "line": line, "sample": mask(m.group(0))})
    return out


def scan_injection(text: str) -> dict:
    hits = []
    for name, pat in INJECTION:
        ms = list(re.finditer(pat, text))
        if ms:
            q = " ".join(text[max(0, ms[0].start() - 40):ms[0].end() + 40].split())
            q = re.sub(r"[​-‏⁠-⁤﻿‪-‮]", "⟨rejtett⟩", q)
            hits.append({"type": name, "count": len(ms), "quote": q[:200]})
    strong = {"utasítás felülírása", "titok kicsalása", "rendszerüzenet utánzása", "adatkiszivárogtatás linkkel"}
    level = "magas" if any(h["type"] in strong for h in hits) else ("közepes" if hits else "nincs jel")
    return {"level": level, "hits": hits}


def _read_text(path: str, limit=2_000_000) -> str:
    from .docconv import convert, ConvError, EXTS
    if path.lower().endswith(EXTS) and not path.lower().endswith((".txt", ".md", ".csv")):
        try:
            return convert(path)["text"]
        except ConvError as e:
            raise SentinelError(str(e))
    with open(path, "rb") as f:
        return f.read(limit).decode("utf-8", "replace")


def add_tools(tb, store, perms_ref=lambda: None, coder=None):
    """perms_ref: a mag Permissions-objektuma (késleltetve, mert a toolbox előbb készül)."""
    from .tools import Tool, ToolError

    def guard(fn):
        def w(**kw):
            try:
                return fn(**kw)
            except SentinelError as e:
                raise ToolError(str(e))
        return w

    def t_policy(tool):
        from .roster import owner_of, BY_ID
        name = tool.strip().lower()
        if name not in tb.tools:
            cand = [n for n in tb.tools if name in n]
            if not cand:
                raise SentinelError("nincs ilyen eszköz: " + tool)
            if len(cand) > 1:
                return {"text": f"Több eszköz illik rá: {', '.join(sorted(cand)[:15])} – melyiket nézzem?"}
            name = cand[0]
        t = tb.get(name)
        p = perms_ref()
        d = p.describe(name) if p is not None else None
        own = BY_ID.get(owner_of(name))
        lines = [f"{name} – {t.description}",
                 f"Felelős ügynök: {own.team if own else 'Alfréd'} · kockázat: {t.risk}" + (" · pénzügyi" if d and d["financial"] else "")]
        if d:
            lines.append(f"Szint: {d['level_name']} (alap: {d['default_name']}" + (f", felhasználói szabály: {d['rule_name']}" if d["rule_name"] else "") + ")")
            if d["min"] == 3:
                lines.append("Ennél lazább szabály nem állítható (pusztító / külső / pénzügyi / mindig előnézetes).")
        if getattr(t, "confirm", False):
            lines.append("Előnézet + jóváhagyás minden futás előtt.")
        if t.untrusted_output:
            lines.append("Idegen tartalmat ad vissza: utána a modell nem hívhat eszközt, írás csak jóváhagyással.")
        if t.sensitive:
            lines.append("Személyes adatot ad vissza: külső AI-nak és Telegramra nem kerül.")
        lines.append("Hangból: " + ("SOHA (pusztító)" if t.risk == "destructive" else "csak jóváhagyással" if d and d["level"] == 3 else "mehet")
                     + " · Telegramról: csak a zárt parancskészletből" + (", pusztító soha" if t.risk == "destructive" else ""))
        lines.append("Szabályt módosítani: Gépház → Jogosultságok (innen nem lehet).")
        return {"text": "\n".join(lines)}

    def t_secret(path="", text="", folder=""):
        if folder:
            folder = os.path.abspath(os.path.expanduser(folder.strip().strip("„”\"'")))
            if not os.path.isdir(folder):
                raise SentinelError("nincs ilyen mappa")
            found, n = [], 0
            for root, dirs, files in os.walk(folder):
                dirs[:] = [d for d in dirs if not d.startswith((".git", "__pycache__", "node_modules"))]
                for f in files:
                    if not f.lower().endswith(TEXT_EXTS) or n >= 400:
                        continue
                    n += 1
                    p = os.path.join(root, f)
                    try:
                        if os.path.getsize(p) > 2_000_000:
                            continue
                        for h in scan_secrets(_read_text(p)):
                            found.append(dict(h, file=os.path.relpath(p, folder)))
                    except (OSError, SentinelError):
                        continue
            if not found:
                return {"text": f"{n} szöveges fájlt néztem át ({folder}): nem találtam titkot."}
            return {"text": f"⚠ Titokra utaló minta {len(found)} helyen ({n} fájlból). A titok értékét nem írom ki:\n" +
                            "\n".join(f"• {h['file']}:{h['line']} – {h['type']} ({h['sample']})" for h in found[:40]) +
                            "\nHa valódi titok: vond vissza / cseréld le, és tedd a Gépház titoktárába."}
        src = "beillesztett szöveg"
        if path:
            p = os.path.abspath(os.path.expanduser(path.strip().strip("„”\"'")))
            if not os.path.isfile(p):
                raise SentinelError("nincs ilyen fájl")
            text, src = _read_text(p), os.path.basename(p)
        if not str(text or "").strip():
            raise SentinelError("szöveg, fájl vagy mappa kell")
        hs = scan_secrets(text)
        if not hs:
            return {"text": f"{src}: nem találtam titokra utaló mintát."}
        return {"text": f"⚠ {src}: {len(hs)} titokra utaló minta (az értéket nem írom ki):\n" +
                        "\n".join(f"• {h['line']}. sor – {h['type']} ({h['sample']})" for h in hs[:30])}

    def t_prompt(text="", path=""):
        src = "beillesztett szöveg"
        if path:
            p = os.path.abspath(os.path.expanduser(path.strip().strip("„”\"'")))
            if not os.path.isfile(p):
                raise SentinelError("nincs ilyen fájl")
            text, src = _read_text(p), os.path.basename(p)
        if not str(text or "").strip():
            raise SentinelError("szöveg vagy fájl kell")
        r = scan_injection(text)
        if not r["hits"]:
            return {"text": f"{src}: nem találtam promptinjekcióra utaló mintát. (Az idegen szöveg így is csak adat: eszközt nem indíthat.)"}
        return {"text": f"{src}: kockázat – {r['level']}.\n" + "\n".join(f"• {h['type']} ({h['count']}×): „{h['quote']}”" for h in r["hits"]) +
                        "\nAz Alfréd az idegen szöveget eszköz nélkül, karanténban dolgozza fel – ez a szöveg semmit nem indíthat el."}

    def t_audit(query="", n=20):
        q = (query or "").strip().lower()
        n = max(1, min(int(n or 20), 100))
        ok, bad = store.audit_verify()
        rows = store.audit_tail(3000)
        hits = [r for r in rows if not q or q in (r["kind"] + " " + r["actor"] + " " + str(r["detail"])).lower()][-n:]
        tr = [dict(r) for r in store.db.execute("SELECT ts, text, kind, name, approval, ok FROM traces ORDER BY id DESC LIMIT 2000").fetchall()]
        thits = [r for r in tr if q and q in (r["text"] + " " + r["name"]).lower()][:n]
        lines = ["Napló: a hash-lánc " + ("ép ✓" if ok else f"SÉRÜLT a(z) {bad}. bejegyzésnél ✗")]
        if hits:
            lines.append(f"Eseménynapló ({len(hits)}):")
            lines += [f"• {r['ts'][:16].replace('T', ' ')} {r['actor']} · {r['kind']} · {str(r['detail'])[:140]}" for r in hits]
        if thits:
            lines.append(f"Kérésnapló ({len(thits)}):")
            lines += [f"• {r['ts'][:16].replace('T', ' ')} {r['kind']}:{r['name'] or '–'}" + (f" · jóváhagyás: {r['approval']}" if r["approval"] else "")
                      + ("" if r["ok"] else " · HIBA") + f" – {r['text'][:100]}" for r in thits]
        if not hits and not thits:
            lines.append("Nincs találat." if q else "A napló üres.")
        return {"text": "\n".join(lines)}

    def t_sandbox():
        from . import coder as cd
        lines = ["Steve homokozója (kódfuttatás):",
                 "• Futtatás csak előnézettel és jóváhagyással, külön folyamatban, időkorláttal (60 mp), hálózat nélkül.",
                 f"• Engedélyezett modulok ({len(cd.ALLOWED)}): " + ", ".join(sorted(cd.ALLOWED)),
                 "• Tiltott hívások: " + ", ".join(sorted(cd.BANNED_CALLS)),
                 "• Fájlrendszer: írás csak a munkamappába és a Kimenet mappába; törlés, átnevezés kifelé, link (hardlink/symlink) tiltva."]
        if coder is not None:
            sc = coder.scripts()
            lines.append(f"• Munkamappa: {coder.dir} · {len(sc)} szkript" + (f" (legutóbbi: {sc[0]})" if sc else ""))
            ct = coder.custom_tools() if hasattr(coder, "custom_tools") else []
            lines.append(f"• Saját eszközzé tett szkriptek: {len(ct)}")
        return {"text": "\n".join(lines)}

    tb.add(Tool("security.policy_check", "egy eszköz biztonsági szabályai: kockázat, jóváhagyási szint, hang/Telegram korlát, felelős (tool)",
                "read", {"tool": (str, True)}, guard(t_policy)))
    tb.add(Tool("security.secret_scan", "titok (kulcs, token, jelszó) keresése szövegben, fájlban vagy mappában – az értéket nem írja ki (text? | path? | folder?)",
                "read", {"text": (str, False), "path": (str, False), "folder": (str, False)}, guard(t_secret)))
    tb.add(Tool("security.prompt_scan", "promptinjekciós minták keresése idegen szövegben vagy fájlban (text? | path?)", "read",
                {"text": (str, False), "path": (str, False)}, guard(t_prompt)))
    tb.add(Tool("security.audit_search", "keresés a naplóban (esemény- és kérésnapló) + a hash-lánc épsége (query?, n?)", "read",
                {"query": (str, False), "n": (int, False)}, guard(t_audit), sensitive=True))
    tb.add(Tool("security.sandbox_status", "Steve kódfuttató homokozójának állapota és korlátai", "read", {}, guard(t_sandbox)))
