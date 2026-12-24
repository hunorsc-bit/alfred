"""Weboldal adatokból („6 ötlet”, a videó „Website builder” pontjának helyi változata) – Steve.

„weboldal: Kiss Pékség; cím: Debrecen, Fő u. 1.; telefon: +36 30 123 4567; nyitvatartás: H–P 6–18; szolgáltatások: kenyér, kalács;
leírás: …” → egyetlen önálló HTML-fájl a Kimenet mappába (beágyazott stílus, külső betöltés, szkript és követés nélkül,
telefonon is olvasható). MODELL NÉLKÜL: csak azt írja ki, amit megadtál – kitalált adat nincs. Minden érték HTML-escape-elve;
külső link csak https. Feltöltés (Netlify stb.) nincs: a fájlt te teszed fel, ha akarod.
"""
import html
import re
from urllib.parse import quote

from .text import fold

FIELDS = {  # kulcs (ékezet nélkül) -> mező
    "cim": "address", "helyszin": "address", "telefon": "phone", "tel": "phone", "email": "email", "e-mail": "email",
    "nyitvatartas": "hours", "nyitva": "hours", "szolgaltatasok": "services", "kinalat": "services", "termekek": "services",
    "leiras": "about", "rolunk": "about", "bemutatkozas": "about", "web": "url", "weboldal": "url", "facebook": "facebook",
    "szin": "color", "jelmondat": "tagline", "szlogen": "tagline",
}
COLORS = {"zold": "#15803d", "kek": "#1d4ed8", "piros": "#b91c1c", "narancs": "#c2410c", "lila": "#7e22ce", "barna": "#7c4a2d",
          "fekete": "#111827", "turkiz": "#0f766e", "arany": "#a16207", "rozsaszin": "#be185d"}


class SiteError(Exception):
    pass


def parse(spec: str) -> dict:
    """„Név; kulcs: érték; …” -> {"name", "address", …}. Az első, kulcs nélküli rész a név."""
    parts = [p.strip() for p in re.split(r"\s*;\s*|\n+", str(spec or "")) if p.strip()]
    if not parts:
        raise SiteError("mi legyen az oldal neve? (pl. „weboldal: Kiss Pékség; cím: …; telefon: …”)")
    d = {}
    for p in parts:
        m = re.match(r"^([^:]{1,25}):\s*(.*)$", p)
        k = FIELDS.get(re.sub(r"[^a-z-]", "", fold(m.group(1).lower()))) if m else None
        if k:
            d[k] = m.group(2).strip()[:1200]
        elif "name" not in d:
            d["name"] = (m.group(2) if m and fold(m.group(1).lower()).strip() in ("nev", "cegnev", "uzlet") else p).strip()[:120]
        else:
            d["about"] = (d.get("about", "") + " " + p).strip()[:1200]
    if not d.get("name"):
        raise SiteError("hiányzik az oldal neve (az első rész, pl. „Kiss Pékség”)")
    return d


def _https(u: str) -> str:
    u = (u or "").strip()
    if u and not re.match(r"^[a-z]+://", u, re.I):
        u = "https://" + u
    return u if re.match(r"^https://[\w.-]+\.[a-z]{2,}(?:[/?#][^\s\"'<>]*)?$", u, re.I) else ""


def render(d: dict) -> str:
    e = lambda s: html.escape(str(s or ""), quote=True)
    color = COLORS.get(re.sub(r"[^a-z]", "", fold((d.get("color") or "").lower())), "#0f766e")
    services = [s.strip() for s in re.split(r"\s*[,•]\s*", d.get("services", "")) if s.strip()][:24]
    contact = []
    if d.get("address"):
        maps = "https://www.google.com/maps/search/?api=1&query=" + quote(d["address"])
        contact.append(f'<li><b>Cím:</b> <a href="{e(maps)}" rel="noopener">{e(d["address"])}</a></li>')
    if d.get("phone"):
        tel = re.sub(r"[^\d+]", "", d["phone"])
        contact.append(f'<li><b>Telefon:</b> <a href="tel:{e(tel)}">{e(d["phone"])}</a></li>')
    if d.get("email") and re.match(r"^[\w.+'-]+@[\w-]+(?:\.[\w-]+)+$", d["email"]):
        contact.append(f'<li><b>E-mail:</b> <a href="mailto:{e(d["email"])}">{e(d["email"])}</a></li>')
    for key, label in (("url", "Web"), ("facebook", "Facebook")):
        u = _https(d.get(key, ""))
        if u:
            contact.append(f'<li><b>{label}:</b> <a href="{e(u)}" rel="noopener">{e(u.removeprefix("https://"))}</a></li>')
    sec = []
    if d.get("about"):
        sec.append(f"<section><h2>Rólunk</h2><p>{e(d['about'])}</p></section>")
    if services:
        sec.append("<section><h2>Kínálatunk</h2><ul class=\"tags\">" + "".join(f"<li>{e(s)}</li>" for s in services) + "</ul></section>")
    if d.get("hours"):
        sec.append(f"<section><h2>Nyitvatartás</h2><p>{e(d['hours'])}</p></section>")
    if contact:
        sec.append("<section><h2>Elérhetőség</h2><ul class=\"contact\">" + "".join(contact) + "</ul></section>")
    if not sec:
        raise SiteError("adj meg legalább egy adatot: cím, telefon, nyitvatartás, szolgáltatások vagy leírás")
    desc = e((d.get("tagline") or d.get("about") or d["name"])[:160])
    return f"""<!doctype html>
<html lang="hu">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{desc}">
<title>{e(d['name'])}</title>
<style>
:root{{--c:{color};--bg:#fafaf9;--fg:#1c1917;--muted:#57534e;--card:#fff}}
@media (prefers-color-scheme:dark){{:root{{--bg:#1c1917;--fg:#f5f5f4;--muted:#a8a29e;--card:#292524}}}}
*{{box-sizing:border-box}}body{{margin:0;font:17px/1.6 system-ui,-apple-system,"Segoe UI",sans-serif;background:var(--bg);color:var(--fg)}}
header{{background:var(--c);color:#fff;padding:56px 16px 40px;text-align:center}}h1{{margin:0;font-size:clamp(28px,7vw,48px)}}
header p{{margin:8px 0 0;opacity:.9}}main{{max-width:760px;margin:0 auto;padding:16px}}
section{{background:var(--card);border-radius:14px;padding:18px 20px;margin:16px 0;box-shadow:0 1px 3px rgba(0,0,0,.08)}}
h2{{margin:0 0 8px;font-size:20px;color:var(--c)}}ul{{margin:0;padding:0;list-style:none}}
.tags{{display:flex;flex-wrap:wrap;gap:8px}}.tags li{{border:1px solid var(--c);border-radius:999px;padding:4px 12px}}
.contact li{{padding:4px 0}}a{{color:var(--c);overflow-wrap:anywhere}}footer{{text-align:center;color:var(--muted);font-size:14px;padding:24px 16px}}
</style>
</head>
<body>
<header><h1>{e(d['name'])}</h1>{f"<p>{e(d['tagline'])}</p>" if d.get('tagline') else ""}</header>
<main>
{chr(10).join(sec)}
</main>
<footer>© {e(d['name'])}</footer>
</body>
</html>
"""


def add_tools(tb):
    from .tools import Tool, ToolError

    def t_make(spec):
        try:
            d = parse(spec)
            page = render(d)
        except SiteError as ex:
            raise ToolError(str(ex))
        out = getattr(tb, "office_out", None)
        if out is None:
            raise ToolError("a Kimenet mappa nincs bekötve")
        dst = out.reserve((re.sub(r"[^\w -]", "", d["name"]).strip()[:60] or "weboldal") + ".html")
        with open(dst, "w", encoding="utf-8") as f:
            f.write(page)
        lab = {"address": "cím", "phone": "telefon", "email": "e-mail", "hours": "nyitvatartás", "services": "kínálat",
               "about": "leírás", "url": "web", "facebook": "Facebook"}
        got = [v for k, v in lab.items() if d.get(k)]
        return {"text": f"Weboldal kész: {dst}\nTartalom: {', '.join(got)}. Csak a megadott adatok vannak rajta, külső betöltés nincs.\n"
                        "Megnyitás: kattints rá duplán. Feltöltés (pl. Netlify Drop) nincs – ha kell, te teszed fel.",
                "file": dst}

    tb.add(Tool("site.make", "egyoldalas weboldal (HTML) a megadott adatokból a Kimenet mappába – modell és feltöltés nélkül (spec)",
                "write", {"spec": (str, True)}, t_make))

