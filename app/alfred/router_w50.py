"""5.0 útválasztó-szabályok: Ultron (háttérfelügyelet, frissítés, mentés) és Jerome (zene, rádió).

A Router._rules a W13-szabályok ELŐTT hívja; csak egyértelmű mondatokra illeszkedik. `f` = fold(text) (hosszmegtartó).
"""
import re

from .router import Route


def w50_rules(text: str, f: str):
    T = lambda m, g: text[m.start(g):m.end(g)].strip(" .,;:!?\"„”") if m and m.group(g) else ""
    s = f.strip()

    # ================================================================ D4: Home Assistant (Jarvis) – csak olvasva
    m = re.match(r"^\s*(?:home ?assistant|ha)\s*:\s*([a-z_]+\.[a-z0-9_]+)\s*[?.!]*$", f)
    if m:
        return Route("intent", "home.state", {"entity": m.group(1)}, 1, 0.9)
    if re.fullmatch(r"\s*(?:mi a helyzet otthon|mi van otthon|otthon(?:i)? allapot\w*|otthon|home ?assistant(?: allapot\w*)?|"
                    r"mutasd a home ?assistant\w*|hogy all az otthon\w*)\s*[?.!]*", f):
        return Route("intent", "home.state", {}, 1, 0.9)

    # ================================================================ D3: Google Workspace (Gmail, Drive, Tasks) – csak olvasva
    m = re.match(r"^\s*(?:keress (?:a |az )?gmail-?(?:ben|en|on)?|gmail(?:-| )?kereses|gmail-?ben keress)\s*:?\s*(.*?)\s*[?.!]*$", f)
    if m:
        return Route("intent", "gmail.search", {"query": text[m.start(1):m.end(1)].strip(" „”\"'")} if m.group(1) else {}, 1, 0.9)
    m = re.match(r"^\s*(?:nyisd meg|olvasd (?:fel|el)|mutasd) (?:a |az )?gmail(?:-| )?level\w*\s*:?\s*(\S*)\s*[.!]*$", f)
    if m:
        return Route("intent", "gmail.read", {"id": text[m.start(1):m.end(1)]} if m.group(1) else {}, 1, 0.9)
    m = re.match(r"^\s*(?:nyisd meg|olvasd (?:fel|el)|mutasd) (?:a |az )?drive(?:-| )?(?:fajl\w*|dokumentum\w*|doksi\w*)\s*:?\s*(\S*)\s*[.!]*$", f)
    if m:
        return Route("intent", "drive.read", {"id": text[m.start(1):m.end(1)]} if m.group(1) else {}, 1, 0.9)
    if re.fullmatch(r"\s*(?:mik |mutasd )?(?:a )?google(?:-| )?(?:feladat\w*|tasks?|teendo\w*)\s*[?.!]*|\s*(?:mik a |mutasd a )?google tasks\w*\s*[?.!]*", f):
        return Route("intent", "gtasks.list", {}, 1, 0.9)

    # ================================================================ D2: naptár-ütközések (helyi + iCal + Google)
    m = re.fullmatch(r"\s*(?:van(?:nak)? (?:valami )?)?(?:utkozes\w*|naptarutkozes\w*|utkozo (?:esemeny|idopont)\w*)"
                     r"(?: (?:a |az )?(?:naptar\w*|heten|jovo heten|kovetkezo (\d{1,2}) napban))?\s*[?.!]*", f) or \
        re.fullmatch(r"\s*(?:mi|mik|milyen esemenyek) utkozik?(?: (?:a |az )?naptar\w*)?(?: (?:a )?kovetkezo (\d{1,2}) napban)?\s*[?.!]*", f)
    if m:
        return Route("intent", "cal.conflicts", {"days": int(m.group(1))} if m.group(1) else {}, 1, 0.9)

    # ================================================================ C9: Obsidian-tár → tudástár
    m = re.match(r"^\s*(?:importald|toltsd be|olvasd be)\s+(?:az?\s+)?obsidian[- ]?(?:tarat|tarom|jegyzeteimet|jegyzeteket|vaultot|mappat)?"
                 r"(?:\s+a tudastarba)?\s*:?\s*(.*?)\s*(?:\((.+?)\))?\s*[.!]*$", f)
    if m:
        a = {}
        if m.group(1):
            a["path"] = text[m.start(1):m.end(1)].strip(" „”\"'")
        if m.group(2):
            a["collection"] = text[m.start(2):m.end(2)].strip()
        return Route("intent", "vault.import", a, 1, 0.9)

    # ================================================================ C7: Terv mód
    m = re.match(r"^\s*(?:tervezd meg|keszits tervet|terv)\s*:\s*(.+)$", f, re.S)
    if m:
        return Route("intent", "plan.make", {"text": text[m.start(1):].strip()}, 1, 0.95)

    # ================================================================ Ultron
    if re.fullmatch(r"(?:ultron,?\s*)?(ultron|hatterfelugyelet|ultron allapot\w*|mit lat ultron|rendben van minden a hatterben)\s*[?.!]*", s):
        return Route("intent", "ultron.status", {}, 1, 0.9)
    if re.fullmatch(r"(?:ultron,?\s*)?(van uj (?:alfred[- ]?)?(?:frissites|verzio|kiadas)|keress (?:uj )?(?:alfred[- ]?)?frissitest|toltsd le a frissitest"
                    r"|nezd meg,? van-?e (?:uj )?frissites)\s*[?.!]*", s):
        return Route("intent", "ultron.update_check", {}, 1, 0.9)
    if re.fullmatch(r"(?:ultron,?\s*)?(frissites(?:ek)? allapota|tavfrissites|milyen verzio fut|melyik verzio fut|varakozo frissites)\s*[?.!]*", s):
        return Route("intent", "ultron.update_status", {}, 1, 0.9)
    m = re.match(r"^\s*(?:ultron,?\s*)?futtasd ujra a hibas (?:utemezett )?feladatot\s*:\s*(.+)$", f)
    if m:
        return Route("intent", "ultron.rerun", {"name": T(m, 1)}, 1, 0.9)
    if re.fullmatch(r"(?:ultron,?\s*)?(ments a pendrive-?ra|mentes a pendrive-?ra|keszits mentest a pendrive-?ra|pendrive-?mentes)\s*[?.!]*", s):
        return Route("intent", "ultron.usb_backup", {}, 1, 0.9)
    if re.fullmatch(r"(?:ultron,?\s*)?(keszits (?:egy )?(?:helyi )?mentest(?: most)?|mentsd el az adatbazist)\s*[?.!]*", s):
        return Route("intent", "ultron.backup", {}, 1, 0.9)

    # ================================================================ 5.0 F2: tudás (levél, web, javítás, minőség) + képmodell
    m = re.match(r"^\s*figyeld (?:a |az )?(.+?) (?:level(?:ezesi )?mappa\w*|mappa\w*) (?:a |az )?(.+?) gyujtemeny\w*\s*[.!]*\s*$", f)
    if m:
        return Route("intent", "kb.mail_folder", {"folder": T(m, 1), "collection": T(m, 2)}, 1, 0.9)
    m = re.match(r"^\s*(?:ne figyeld|allitsd le a figyelest:?) (?:a |az )?(.+?) levelmappa\w* (?:a |az )?(.+?) gyujtemeny\w*\s*[.!]*\s*$", f)
    if m:
        return Route("intent", "kb.mail_folder", {"folder": T(m, 1), "collection": T(m, 2), "stop": "1"}, 1, 0.9)
    if re.fullmatch(r"(szinkronizald a levelmappakat|levelmappak (?:frissitese|szinkron\w*)|toltsd be az uj leveleket a tudastarba)\s*[?.!]*", s):
        return Route("intent", "kb.mail_sync", {}, 1, 0.9)
    m = re.match(r"^\s*(?:mentsd|tedd) (?:el )?(?:a |az )?(.+?) gyujtemenybe (?:ezt az oldalt|az oldalt|a weboldalt)\s*:\s*(https://\S+)\s*$", f) \
        or re.match(r"^\s*(?:mentsd|tedd) (?:el )?a tudastarba\s*:\s*(https://\S+)\s+(?:a |az )?(.+?)(?: gyujtemeny\w*)?\s*$", f)
    if m:
        a1, a2 = T(m, 1), T(m, 2)
        url, coll = (text[m.start(1):m.end(1)].strip(), a2) if a1.lower().startswith("https://") else (text[m.start(2):m.end(2)].strip(), a1)
        return Route("intent", "kb.save_web", {"url": url, "collection": coll}, 1, 0.9)
    m = re.match(r"^\s*(?:javitsd|javitas|tanuld meg)\s*:\s*(.+?)\s*(?:→|->|=>|=)\s*(.+)$", f)
    if m:
        return Route("intent", "kb.correct", {"question": T(m, 1), "answer": text[m.start(2):m.end(2)].strip()}, 1, 0.9)
    if re.fullmatch(r"(merd meg a tudastar minoseget|tudastar[- ]minoseg\w*|mennyire jo a tudastar|minosegmero)\s*[?.!]*", s):
        return Route("intent", "kb.quality", {}, 1, 0.9)
    # 7.1-C6: kódeszközök (Steve), oldal-pillanatkép (Scout), elérhetőség (Banner)
    m = re.match(r"^\s*(?:steve,?\s*)?(?:milyen (?:fuggvenyek|osztalyok)\w* (?:vannak )?(?:ebben|itt|a|az)?|szimbolumok\w*|fuggvenyek(?: listaja)?|kod ?terkep\w*|mutasd a fuggvenyeket)\s*(?::|\s)?\s*(?:ebben|itt)?\s*:?\s*(.*?)\s*[?.!]*$", f)
    if m and (m.group(1) or re.search(r"szimbolum|kod ?terkep|fuggveny", f)):
        a = {"path": text[m.start(1):m.end(1)].strip(" „”\"'")} if m.group(1) else {}
        return Route("intent", "code.symbols", a, 1, 0.9)
    m = re.match(r"^\s*(?:steve,?\s*)?(?:hol (?:hasznalom|hasznaljuk|van hasznalva|hivom|szerepel)|ki hivja|hivatkozasok\w*|keresd a hivatkozasokat)\s*:?\s*(?:a |az )?„?([a-z_$][\w$.]*)”?"
                 r"(?:\s+(?:fuggveny\w*|osztaly\w*|valtozo\w*|metodus\w*))?(?:\s+(?:a |az )?(?:kodban|kodomban))?"
                 r"(?:\s*(?:a |az )?([a-z]:\\[^?!]*?|/[^?!\s]*?)(?:\s*(?:-?ban|-?ben|mappa\w*|fajl\w*))*)?\s*[?.!]*$", f)
    nm = text[m.start(1):m.end(1)] if m else ""
    if m and (re.search(r"[_.$]|[a-z][A-Z]|^[A-Z][a-z]+[A-Z]", nm) or re.search(r"(fuggveny|osztaly|valtozo|metodus)\w*|hivatkozas", f)
              or nm.isascii() and nm[:1].isupper()) and nm.isascii():
        a = {"name": nm}
        if m.group(2):
            a["path"] = text[m.start(2):m.end(2)].strip(" „”\"'")
        return Route("intent", "code.refs", a, 1, 0.9)
    m = re.match(r"^\s*(?:scout,?\s*)?(?:keszits |csinalj |mentsd el (?:az oldalt|egy)\s*)?(?:pillanatkep\w*|oldal-?pillanatkep\w*|mentsd el az oldalt|archivald az oldalt)\s*(?:rola|errol|az oldalrol)?\s*:?\s*(https://\S+)", f)
    if m:
        return Route("intent", "page.snapshot", {"url": text[m.start(1):m.end(1)].rstrip(".,;:!?)")}, 1, 0.9)
    m = re.match(r"^\s*(?:banner,?\s*)?(?:figyeld|kovesd|nezd)\s+(?:az?\s+)?elerhetoseg\w*(?:et)?\s*:?\s*(https://\S+)(?:\s*\(([^)]+)\))?", f) or \
        re.match(r"^\s*(?:banner,?\s*)?(?:uptime|elerhetoseg-?figyel\w*)\s*:?\s*(https://\S+)(?:\s*\(([^)]+)\))?", f)
    if m:
        a = {"url": text[m.start(1):m.end(1)].rstrip(".,;:!?)")}
        if m.group(2):
            a["label"] = text[m.start(2):m.end(2)]
        return Route("intent", "uptime.watch", a, 1, 0.9)
    m = re.match(r"^\s*(?:banner,?\s*)?(?:ne figyeld|allitsd le|hagyd abba)\s+(?:az?\s+)?elerhetoseg\w*(?:et|-figyelest)?\s*:?\s*(\S+)", f)
    if m:
        return Route("intent", "uptime.watch", {"url": text[m.start(1):m.end(1)].rstrip(".,;:!?)"), "stop": 1}, 1, 0.9)
    if re.fullmatch(r"(?:banner,?\s*)?(elerhetoseg\w*|uptime|mi erheto el|elerhetok-?e az oldalaim|oldalak elerhetosege)\s*[?.!]*", s):
        return Route("intent", "uptime.watch", {}, 1, 0.9)
    # 7.1-C5: ütemezés egy mondatból + feladattábla (Forge)
    if re.fullmatch(r"(?:forge,?\s*)?(?:mutasd (?:a )?)?(feladattabla\w*|feladat-?tabla\w*|job ?board|mi fut a hatterben|mi var jovahagyasra es mi fut)\s*[?.!]*", s):
        return Route("intent", "job.board", {}, 1, 0.9)
    m = re.match(r"^\s*(?:forge,?\s*)?(?:utemezd|rendszeresen|ismetlodo feladat)\s*:?\s+(.+)$", f, re.S)
    if m and not re.search(r"[–—-]\s*[a-z][a-z0-9_]*\.[a-z0-9_.]+", f):
        return Route("intent", "job.from_sentence", {"text": text[m.start(1):].strip()}, 1, 0.9)
    if re.match(r"^\s*(?:minden (?:nap|reggel|este|delben|delutan|hetkoznap|hetfo|kedd|szerd|csutortok|pentek|szombat|vasarnap|ora)|naponta|hetkoznaponkent|hetkoznap|hetente|\d{0,2}\s*orankent)", f) \
            and not re.search(r"\b(emlekeztes\w*|szolj|jelezz|ebressz\w*|riaszt\w*|ird be|vedd fel|naptar\w*)\b", f):
        from .jobboard import split_sentence
        try:
            split_sentence(text)
            return Route("intent", "job.from_sentence", {"text": text.strip()}, 1, 0.85)
        except Exception:
            pass
    # 7.1-C4: kimutatás és diagram táblázatból (Stark) – csak ha van .xlsx/.csv fájlnév a mondatban
    mf = re.search(r"((?:[a-z]:\\[^;,]*?|[^\s:;,„”\"']+?)\.(?:xlsx|csv))(?:-?(?:bol|ben|rol|t)\b)?", f)
    if mf and re.search(r"\b(kimutatas\w*|pivot\w*|osszesitsd|osszesites\w*|\w*diagram\w*|grafikon\w*|abrazold|chart)\b", f[:mf.start()] + " " + f[mf.end():]):
        rest = f[:mf.start()] + " " * (mf.end() - mf.start()) + f[mf.end():]
        a = {"name": T(mf, 1)}
        mv = re.search(r"\b(?:ertek\w*|ertekoszlop\w*)\s*:\s*„?([^,;„”()]+?)”?\s*(?=[,;()]|$|\s(?:atlag|darab|osszeg|minimum|maximum|kor|vonal|oszlop)\w*\b)", rest) or \
            re.search(r"\(\s*([^()]+?)\s*\)", rest)
        if mv:
            a["value"] = T(mv, 1)
            rest = rest[:mv.start()] + " " * (mv.end() - mv.start()) + rest[mv.end():]
        mg = re.search(r"(?:^|\s)„?([^\s,;:„”()]+)”?\s+szerint\b", rest)
        if re.search(r"(\w*diagram\w*|grafikon\w*|abrazold|chart)\b", rest):
            if mg:
                a["label"] = text[mg.start(1):mg.end(1)]
            mk = re.search(r"\b(kor|torta|vonal|oszlop)\w*", rest)
            if mk:
                a["kind"] = mk.group(1)
            return Route("intent", "xlsx.chart", a, 1, 0.9)
        if mg:
            a["group"] = text[mg.start(1):mg.end(1)]
        mc = re.search(r"\boszlop(?:ok|mezo)\w*\s*:?\s*„?([^\s,;„”()]+)", rest)
        if mc:
            a["cols"] = text[mc.start(1):mc.end(1)]
        ma = re.search(r"\b(atlag|darab|osszeg|minimum|maximum|legnagyobb|legkisebb)\w*", rest)
        if ma:
            a["agg"] = {"legnagyobb": "max", "legkisebb": "min"}.get(ma.group(1), ma.group(1))
        return Route("intent", "xlsx.pivot", a, 1, 0.9)
    # 7.1-C3: piaci figyelőlista (Gecko) – csak ismert kripto/részvény-jel vagy kifejezett tőzsdei jel (pl. aapl.us)
    from .market import ALIAS as _MA, CRYPTO as _MC
    _known = "|".join(sorted((re.escape(k) for k in list(_MC) + list(_MA)), key=len, reverse=True))
    _sym = rf"(?:{_known}|\^?[a-z0-9-]{{1,8}}\.(?:us|hu|de|uk|jp)|\^[a-z]{{2,5}})"
    m = re.match(rf"^\s*(?:gecko,?\s*)?(?:figyeld|kovesd|tedd (?:fel )?(?:a )?figyelolistara|figyelolistara)\s*(?::\s*)?(?:a |az )?({_sym})(?:-?[aeo]?t)?"
                 r"(?: arfolyam\w*)?\s*[!.]*$", f)
    if m:
        return Route("intent", "market.watch", {"action": "add", "symbol": text[m.start(1):m.end(1)]}, 1, 0.9)
    m = re.match(rf"^\s*(?:vedd le|torold|levesz\w*)(?: a figyelolistarol)?\s*:?\s*(?:a |az )?({_sym})(?:-?[aeo]?t)?(?: a figyelolistarol)?\s*[!.]*$", f)
    if m and "figyelolista" in f:
        return Route("intent", "market.watch", {"action": "remove", "symbol": text[m.start(1):m.end(1)]}, 1, 0.9)
    if re.fullmatch(r"\s*(?:gecko,?\s*)?(?:mutasd (?:a )?|mi van (?:a )?)?(?:figyelolista\w*|piac\w*|tozsde\w*|mi van a piacon|"
                    r"hogy all(?:nak)? a piac\w*|reszvenyeim|kriptoim)\s*[?!.]*", f):
        return Route("intent", "market.quote", {}, 1, 0.9)
    m = re.match(rf"^\s*(?:mennyi|mennyit er|hol tart|hogy all|mennyiert van)?\s*(?:most )?(?:a |az )?({_sym})(?:-?[aeo]?n)?\s*"
                 r"(?:arfolyam\w*|ar\w*|reszveny\w*|most)?\s*[?!.]*$", f)
    if m and re.search(r"\b(mennyi|mennyit|hol tart|hogy all|mennyiert|arfolyam\w*|ara|ar|reszveny\w*)\b", f):
        return Route("intent", "market.quote", {"symbol": text[m.start(1):m.end(1)]}, 1, 0.9)
    m = re.match(rf"^\s*(?:arfolyam|tozsdei ar|reszvenyar|kriptoar)\s*:\s*({_sym})\s*[?!.]*$", f)
    if m:
        return Route("intent", "market.quote", {"symbol": text[m.start(1):m.end(1)]}, 1, 0.9)
    # 7.1-C2: levél-triázs és csendes órák – Pepper
    if re.fullmatch(r"\s*(?:pepper,?\s*)?(?:(?:valogasd|rendezd|szortirozd|triazsold) (?:szet |at |ossze )?(?:a |az )?"
                    r"(?:(?:osszes|minden) )?(?:leveleimet|leveleket|levelet|levelek\w*|postaladat?|beerkezo\w*)|level(?:-| )?triazs\w*|triazs\w*|"
                    r"mi (?:a )?surgos (?:a )?level\w*(?: kozott)?|van surgos level\w*|melyik level surgos)\s*[?!.]*", f):
        return Route("intent", "mail.triage", {"all": 1} if re.search(r"\b(osszes|minden|olvasott)", f) else {}, 1, 0.9)
    m = re.match(r"^\s*(?:pepper,?\s*)?csendes or\w*\s*(?::\s*)?(?:(\d{1,2})[:.]?(\d{2})?\s*(?:-|–|tol|ig|es)\s*(\d{1,2})[:.]?(\d{2})?\w*)?\s*[?!.]*$", f)
    if m:
        if m.group(1):
            hm = lambda h, mm: f"{int(h):02d}:{mm or '00'}"
            return Route("intent", "mail.quiet", {"start": hm(m.group(1), m.group(2)), "end": hm(m.group(3), m.group(4)), "on": "be"}, 1, 0.9)
        return Route("intent", "mail.quiet", {}, 1, 0.9)
    m = re.fullmatch(r"\s*(?:kapcsold|kapcsolja|kapcsolj) (be|ki) (?:a )?csendes or\w*\s*[?!.]*|\s*csendes or\w* (be|ki)\s*[?!.]*", f)
    if m:
        return Route("intent", "mail.quiet", {"on": m.group(1) or m.group(2)}, 1, 0.9)
    # 7.1-C1: Olvasólista (saját RSS) és világhírek – Vision
    m = re.match(r"^\s*(?:vision,?\s*)?(?:rss|olvasolista\w*|(?:add hozza|tedd|vedd fel|tedd fel) (?:az |a )?olvasolista\w*)\s*:?\s*"
                 r"(https?://\S+)(?:\s+(?:neven\s+|nev\s*:\s*)?(.+?))?\s*$", f)
    if m:
        u = text[m.start(1):m.end(1)].rstrip(".,;")
        return Route("intent", "rss.add", {"url": u, **({"name": text[m.start(2):m.end(2)].strip(" „”\"'")} if m.group(2) else {})}, 1, 0.9)
    m = re.match(r"^\s*(?:vision,?\s*)?(?:keress|kereses|keresd)(?: meg)? (?:az |a )?olvasolista\w*(?: kozott)?\s*:?\s*(.+?)\s*[?!.]*$", f)
    if m:
        return Route("intent", "rss.search", {"query": text[m.start(1):m.end(1)].strip(" „”\"'")}, 1, 0.9)
    if re.fullmatch(r"\s*(?:vision,?\s*)?(?:mutasd (?:az |a )?|mi uj (?:az |a )?|mi van (?:az |a )?)?(?:olvasolista\w*|sajat csatornai\w*|"
                    r"sajat rss\w*)(?: tartalma)?\s*[?!.]*", f):
        return Route("intent", "rss.list", {}, 1, 0.9)
    m = re.match(r"^\s*(?:vision,?\s*)?(?:mutasd (?:a )?|mik (?:a )?)?(?:vilaghir\w*|nemzetkozi hir\w*|kulfoldi hir\w*|mi tortent a vilagban|"
                 r"mi ujsag a vilagban)\s*(?::\s*(.+?))?\s*[?!.]*$", f)
    if m:
        return Route("intent", "news.world", {"query": text[m.start(1):m.end(1)].strip()} if m.group(1) else {}, 1, 0.9)
    # „6 ötlet”: weboldal adatokból (Steve)
    m = re.match(r"^\s*(?:steve,?\s*)?(?:keszits |csinalj )?(?:weboldal\w*|honlap\w*)(?: keszites\w*)?\s*:\s*(.+)$", f, re.S)
    if m and ";" in f:
        return Route("intent", "site.make", {"spec": text[m.start(1):m.end(1)].strip()}, 1, 0.9)
    # „6 ötlet”: körlevél – címlista + sablon → piszkozatok a küldési sorba (küldés egyenként, jóváhagyással)
    m = re.match(r"^\s*(?:pepper,?\s*)?(?:korlevel\w*|tomeges level\w*|kuldj korlevelet)\s*:?\s*(.+?)\s*[,;]\s*targy\s*:\s*(.+?)\s*[,;]\s*"
                 r"(?:szoveg|level)\s*:\s*(.+)$", f, re.S)
    if m:
        g = lambda i: text[m.start(i):m.end(i)].strip(" „”\"'")
        return Route("intent", "mailmerge.prepare", {"path": g(1), "subject": g(2), "body": text[m.start(3):m.end(3)].strip()}, 1, 0.9)
    # OpenUltron-ötlet: „mi van a képernyőmön?” – képernyőkép + helyi képmodell, a kép utána törlődik
    m = re.match(r"^\s*(?:jarvis,?\s*)?(?:mi (?:van|lathato|latszik|ez) (?:most )?(?:itt )?a kepernyo(?:mo)?n|mit latsz a kepernyo(?:mo)?n"
                 r"|nezd meg (?:a |ezt a )?kepernyo(?:me)?t|olvasd (?:el|fel) (?:mi van )?a kepernyo(?:mo)?n|segits,? mi (?:van|ez) a kepernyo(?:mo)?n"
                 r"|(?:mi ez a|mit jelent ez a|mi a) hiba a kepernyo(?:mo)?n)\b\s*[?!.]*\s*(?::\s*(.+?))?\s*$", f)
    if m:
        return Route("intent", "screen.ask", {"question": text[m.start(1):m.end(1)].strip()} if m.group(1) else {}, 1, 0.9)
    m = re.match(r"^\s*(?:mi van (?:ezen a|a) kepen|ird le (?:ezt a|a) kepet|nezd meg (?:ezt a|a) kepet)\s*:\s*(.+?)\s*$", f)
    if m:
        return Route("intent", "vision.describe", {"path": text[m.start(1):m.end(1)].strip(" „”\"'")}, 1, 0.9)

    # ================================================================ 5.0: mérések (Banner)
    if re.fullmatch(r"(?:banner,?\s*)?(merd meg a modelleket|modellmeres|melyik modell a legjobb|hasonlitsd ossze a modelleket)\s*[?.!]*", s):
        return Route("intent", "model.bench", {}, 1, 0.9)
    if re.fullmatch(r"(?:banner,?\s*)?(meresek|meresi? (?:osszesito|jelentes)|mutasd a meresek\w*|akku ?meres|mennyit bir az akku"
                    r"|kesz-?e a kiadas|hany napja hasznalom|hang ?meres)\s*[?.!]*", s):
        return Route("intent", "measure.report", {}, 1, 0.9)

    # ================================================================ 5.0 F3: saját eszközök, .alfred csomag
    m = re.match(r"^\s*(?:steve,?\s*)?(?:keszits|csinalj|irj) (?:egy )?(?:sajat )?eszkozt\s*:\s*([a-z0-9][a-z0-9-]{1,29})\s*[–—:-]\s*(.+)$", f)
    if m:
        return Route("intent", "tool.make", {"name": m.group(1), "task": text[m.start(2):m.end(2)].strip()}, 1, 0.9)
    m = re.match(r"^\s*(?:legyen|keszits) eszkoz (?:a |az )?(.+?) lancbol\s*:\s*([a-z0-9][a-z0-9-]{1,29})\s*[.!]*\s*$", f)
    if m:
        return Route("intent", "tool.from_flow", {"flow": T(m, 1), "name": m.group(2)}, 1, 0.9)
    m = re.match(r"^\s*futtasd a sajat eszkozt\s*:?\s*([a-z0-9][a-z0-9-]{1,29})\s*[.!]*\s*$", f)
    if m:
        return Route("intent", "tool.run", {"name": m.group(1)}, 1, 0.9)
    if re.fullmatch(r"(sajat eszkozeim|sajat eszkozok|milyen sajat eszkozeim vannak)\s*[?.!]*", s):
        return Route("intent", "tool.list", {}, 1, 0.9)
    m = re.match(r"^\s*telepitsd (?:a |az )?(?:alfred[- ])?csomagot\s*:\s*(.+?)\s*$", f)
    if m:
        return Route("intent", "pkg.import", {"path": text[m.start(1):m.end(1)].strip(" „”\"'")}, 1, 0.9)
    m = re.match(r"^\s*csomagold be(?: a sajat eszkozt)?\s*:\s*([a-z0-9][a-z0-9-]{1,29})\s*[.!]*\s*$", f) \
        or re.match(r"^\s*exportald (?:a |az )?([a-z0-9][a-z0-9-]{1,29}) (?:sajat )?eszkozt\s*[.!]*\s*$", f)
    if m:
        return Route("intent", "pkg.export", {"name": m.group(1)}, 1, 0.9)

    # ================================================================ Jerome: rádió
    m = re.match(r"^\s*(?:jerome,?\s*)?(?:add hozza|vedd fel) a radiot\s*:\s*(.+?)\s*[–—-]\s*(\S+)\s*$", f)
    if m:
        return Route("intent", "radio.add", {"name": T(m, 1), "url": text[m.start(2):m.end(2)].strip()}, 1, 0.9)
    m = re.match(r"^\s*(?:jerome,?\s*)?(?:vedd le|torold) a radiot\s*:\s*(.+)$", f)
    if m:
        return Route("intent", "radio.remove", {"name": T(m, 1)}, 1, 0.9)
    m = re.match(r"^\s*(?:jerome,?\s*)?(?:inditsd|kapcsold be|szoljon|jatszd)\s+(?:a\s+)?(?:radiot|radio)\s*:?\s*(.+)$", f) \
        or re.match(r"^\s*(?:jerome,?\s*)?radio\s*:\s*(.+)$", f)
    if m and T(m, 1):
        return Route("intent", "radio.play", {"name": T(m, 1)}, 1, 0.9)
    if re.fullmatch(r"(?:jerome,?\s*)?(radioim|radiolista|milyen radioim vannak|radiok)\s*[?.!]*", s):
        return Route("intent", "radio.list", {}, 1, 0.9)

    # ================================================================ Jerome: zene
    if re.fullmatch(r"(?:jerome,?\s*)?((?:allitsd|allits) (?:meg|le) a zenet|zene (?:ki|stop)|ne szoljon a zene)\s*[?.!]*", s):
        return Route("intent", "music.stop", {}, 1, 0.9)
    if re.fullmatch(r"(?:jerome,?\s*)?(szuneteltesd a zenet|zene szunet|folytasd a zenet|zene tovabb)\s*[?.!]*", s):
        return Route("intent", "music.pause", {}, 1, 0.9)
    if re.fullmatch(r"(?:jerome,?\s*)?(kovetkezo szam|kovetkezo dal|ugorj|leptess)\s*[?.!]*", s):
        return Route("intent", "music.next", {}, 1, 0.9)
    if re.fullmatch(r"(?:jerome,?\s*)?(elozo szam|elozo dal)\s*[?.!]*", s):
        return Route("intent", "music.prev", {}, 1, 0.9)
    if re.fullmatch(r"(?:jerome,?\s*)?(milyen zeneim vannak|zenek hangulat szerint|zenemappa|zeneim)\s*[?.!]*", s):
        return Route("intent", "music.moods", {}, 1, 0.9)
    m = re.match(r"^\s*(?:jerome,?\s*)?jatssz(?:al)?\s+(?:valami\s+|egy kis\s+|nekem\s+)?(nyugodt|vidam|fokusz|edzes|romantikus)\w*"
                 r"(?:\s+(?:zenet|dalokat|szamokat|hangulatu\s+zenet))?\s*[?.!]*\s*$", f)
    if m:
        return Route("intent", "music.play", {"mood": m.group(1)}, 1, 0.9)
    m = re.match(r"^\s*(?:jerome,?\s*)?jatszd(?:\s+le)?\s*:\s*(.+)$", f) or re.match(r"^\s*(?:jerome,?\s*)?jatssz\s+(?:zenet|valamit)\s*:\s*(.+)$", f)
    if m and T(m, 1):
        return Route("intent", "music.play", {"query": T(m, 1)}, 1, 0.9)
    if re.fullmatch(r"(?:jerome,?\s*)?(jatssz (?:valami )?zenet|zenet kerek|inditsd a zenet|szoljon a zene)\s*[?.!]*", s):
        return Route("intent", "music.play", {}, 1, 0.9)
    return None
