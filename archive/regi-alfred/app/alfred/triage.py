"""7.1-C2: levél-triázs és csendes órák – Pepper.

`mail.triage`: a postaláda legutóbbi (alapból olvasatlan) leveleit négy csoportba sorolja – sürgős / fontos /
tájékoztató / mellőzhető. MODELL NÉLKÜL, szabályokkal: csak a feladót, a tárgyat és két fejlécet (List-Unsubscribe,
Precedence) nézi – a levél szövegét nem olvassa, így semmi nem megy modellhez, és nincs mit „rábeszélni”.
Minden besorolás mellett ott az ok. A VIP-feladók (Gépház → mail.vip) mindig legalább fontosak.

`mail.quiet`: a csendes órák (notify.quiet.*) megnézése és beállítása – ugyanaz a szabály, amit az értesítések követnek
(csendes órában a külső értesítés – Windows, Telegram – vár, a Postaládába minden bekerül).
"""
import re

from .text import fold

CATS = (("urgent", "Sürgős", "🔴"), ("important", "Fontos", "🟠"), ("info", "Tájékoztató", "🔵"), ("skip", "Mellőzhető", "⚪"))
URGENT = re.compile(r"\b(surgos\w*|azonnal\w*|halaszthatatlan|felszolit\w*|lejar\w*|hatarido\w*|utolso figyelmeztet\w*|"
                    r"felfuggeszt\w*|letilt\w*|kikapcsol\w*|vegrehajt\w*|behajt\w*|urgent|asap|immediately|final notice|overdue|"
                    r"deadline|ma (?:delig|estig|este|lejar)|meg ma)\b")
IMPORTANT = re.compile(r"\b(\w*szamla\w*|\w*ajanlat\w*|megrendel\w*|\w*szerzodes\w*|visszaigazol\w*|egyeztet\w*|talalkoz\w*|meghivo\w*|"
                       r"invoice|offer|contract|meeting|interju\w*|allasajanlat\w*|szamlakivonat\w*|nav|ugyfelkapu|adoig\w*)\b")
PROMO = re.compile(r"\b(hirlevel\w*|newsletter|akcio\w*|kedvezmeny\w*|kupon\w*|black friday|cyber monday|ajandek\w*|nyeremeny\w*|"
                   r"webinar\w*|leiratkoz\w*|unsubscribe|promo\w*|sale|\d{1,2} ?%)")
AUTO_FROM = re.compile(r"(no-?reply|do-?not-?reply|donotreply|notification|ertesit|mailer-daemon|newsletter|hirlevel|marketing|"
                       r"info@|news@|hello@|team@|support@|ugyfelszolgalat)")
NOTICE = re.compile(r"\b(ertesit\w*|visszaigazol\w*|rendeles\w*|szallit\w*|csomag\w*|kezbesit\w*|jelszo\w*|belepes\w*|bejelentkez\w*|"
                    r"biztonsagi|kod\w*|receipt|order|shipped|delivery|security alert|sign-?in)\b")


def _addr(frm: str) -> str:
    m = re.search(r"<([^>]+)>", frm or "")
    return (m.group(1) if m else (frm or "")).strip().lower()


def vip_list(raw: str) -> list:
    return [x.strip().lower().lstrip("@") for x in re.split(r"[,;\s]+", raw or "") if x.strip()][:50]


def is_vip(frm: str, vips: list) -> bool:
    a = _addr(frm)
    return bool(a) and any(a == v or a.endswith("@" + v) or a.endswith("." + v) for v in vips)


def classify(row: dict, vips=()) -> tuple:
    """-> (kategória, ok). Csak feladó + tárgy + bulk jelzés."""
    subj, frm = fold(row.get("subject", "")), fold(row.get("from", ""))
    auto = bool(AUTO_FROM.search(_addr(row.get("from", "")) + " " + frm))
    vip = is_vip(row.get("from", ""), list(vips))
    m = URGENT.search(subj)
    if m and (vip or not row.get("bulk")):
        return "urgent", f"a tárgyban: „{m.group(0)}”" + (" · VIP-feladó" if vip else "")
    if vip:
        return "important", "VIP-feladó"
    if row.get("bulk") or PROMO.search(subj):
        return "skip", "hírlevél / tömeges levél" if row.get("bulk") else f"reklám jel a tárgyban: „{PROMO.search(subj).group(0)}”"
    m = IMPORTANT.search(subj)
    if m:
        return "important", f"a tárgyban: „{m.group(0)}”"
    if subj.startswith(("re:", "valasz:", "vá:", "va:")) and not auto:
        return "important", "válasz egy beszélgetésben"
    if auto or NOTICE.search(subj):
        return "info", "automatikus értesítés"
    return "important", "személyes feladó"


def triage(rows: list, vips=()) -> dict:
    out = {c: [] for c, _, _ in CATS}
    for r in rows:
        c, why = classify(r, vips)
        out[c].append({**r, "why": why})
    return out


def text(groups: dict, quiet_note: str = "") -> str:
    total = sum(len(v) for v in groups.values())
    if not total:
        return "Nincs osztályozandó levél."
    lines = ["Levél-triázs (" + " · ".join(f"{lab}: {len(groups[c])}" for c, lab, _ in CATS) + ")"]
    for c, lab, ico in CATS:
        if not groups[c]:
            continue
        lines.append(f"\n{ico} {lab}")
        for r in groups[c][:10 if c != "skip" else 5]:
            lines.append(f"  {r['i']}. {r['from'][:60]} – {r['subject'][:90]}  [{r['why']}]")
        if c == "skip" and len(groups[c]) > 5:
            lines.append(f"  … és még {len(groups[c]) - 5}.")
    lines.append("\nModell nélkül, csak a feladó és a tárgy alapján – a levelek szövegét nem olvastam. "
                 "Megnyitás: „olvasd el a 2. levelet”; válasz-tervezet: „válasz-tervezet a 2. levélre”.")
    if quiet_note:
        lines.append(quiet_note)
    return "\n".join(lines)


def add_tools(tb, store, clock):
    from .settings import Settings
    from .tools import Tool, ToolError
    from .pepper import MailError

    st = Settings(store)

    def quiet_state(now=None) -> str:
        if not st.flag("notify.quiet.enabled"):
            return "A csendes órák ki vannak kapcsolva."
        a, b = st.get("notify.quiet.from"), st.get("notify.quiet.to")
        from .postbox import _hm
        now = now or clock()
        cur = now.hour * 60 + now.minute
        x, y = _hm(a), _hm(b)
        on = (x <= cur < y) if x <= y else (cur >= x or cur < y)
        return f"Csendes órák: {a}–{b}" + (" – MOST AKTÍV: a külső értesítések (Windows, Telegram) reggelig várnak." if on else ".")

    def t_triage(n=None, all=None):
        try:
            rows = tb.mail.list(int(n or 20), "", not bool(int(all or 0)))
        except MailError as e:
            raise ToolError(str(e))
        for i, r in enumerate(rows, 1):
            r["i"] = i
        g = triage(rows, vip_list(st.get("mail.vip")))
        q = quiet_state()
        return {"text": text(g, q if "AKTÍV" in q else ""), "untrusted_external": True,
                "counts": {c: len(g[c]) for c, _, _ in CATS}}

    def t_quiet(on=None, start=None, end=None):
        changed = []
        try:
            if start:
                st.set("notify.quiet.from", start)
                changed.append("kezdet")
            if end:
                st.set("notify.quiet.to", end)
                changed.append("vége")
            if on is not None and str(on) != "":
                st.set("notify.quiet.enabled", "1" if str(on).lower() in ("1", "be", "igen", "true", "on") else "0")
                changed.append("be/ki")
        except ValueError as e:
            raise ToolError(f"érvénytelen érték: {e} (időpont: ÓÓ:PP, pl. 22:00)")
        return {"text": ("Beállítva. " if changed else "") + quiet_state()}

    tb.add(Tool("mail.triage", "levél-triázs: sürgős / fontos / tájékoztató / mellőzhető – modell nélkül, feladó és tárgy alapján "
                "(n?=20, all?=1: az olvasottak is)", "read", {"n": (int, False), "all": (int, False)}, t_triage,
                untrusted_output=True, sensitive=True))
    tb.add(Tool("mail.quiet", "csendes órák megnézése/beállítása (on? be|ki, start? ÓÓ:PP, end? ÓÓ:PP) – ekkor a külső "
                "értesítések várnak", "write", {"on": (str, False), "start": (str, False), "end": (str, False)}, t_quiet))
