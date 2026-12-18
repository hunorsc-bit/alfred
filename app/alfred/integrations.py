"""Integrációk (W5.9–W5.10, A43) – egységes adapter-keret, beállítás a Gépházban (alkalmazáson belül).

Adapterek: levél (IMAP/SMTP alkalmazásjelszóval: Gmail, iCloud, egyéb), iCal-feliratkozás (Google / Outlook privát
linkje – csak olvasás), CalDAV (iCloud, Nextcloud, Fastmail – olvasás + írás jóváhagyással), Todoist, Trello.
Szabályok:
- Titok (jelszó, token, privát iCal-link) CSAK a titoktárba (DPAPI), soha nem jön vissza a felületre, nem kerül naplóba.
- Hálózat csak https-en (kivéve: localhost); minden külső tartalom IDEGEN (untrusted): az ügynök nem indíthat utána eszközt.
- Írás külső szolgáltatásba = külső művelet: mindig jóváhagyás (A40, 3. szint); offline esetén idempotens sorba kerül
  (azonos kulcs kétszer nem megy ki), és a következő szinkronnál megy ki.
- A külső naptár elemei a Tervezőben/Naptárban csak olvashatók (a forrásukban szerkeszthetők).
"""
import base64
import hashlib
import json
import re
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timedelta, date, timezone
from xml.etree import ElementTree as ET

SCHEMA = """
CREATE TABLE IF NOT EXISTS integ_config(adapter TEXT PRIMARY KEY, config TEXT NOT NULL DEFAULT '{}', enabled INTEGER NOT NULL DEFAULT 0,
  last_sync TEXT, last_status TEXT NOT NULL DEFAULT '', last_ok INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS ext_events(id INTEGER PRIMARY KEY, source TEXT NOT NULL, uid TEXT NOT NULL, title TEXT NOT NULL,
  day TEXT NOT NULL, start TEXT NOT NULL, end TEXT NOT NULL, allday INTEGER NOT NULL DEFAULT 0, location TEXT NOT NULL DEFAULT '',
  updated TEXT NOT NULL, UNIQUE(source, uid, day, start));
CREATE INDEX IF NOT EXISTS ext_events_day ON ext_events(day);
CREATE TABLE IF NOT EXISTS ext_tasks(id INTEGER PRIMARY KEY, source TEXT NOT NULL, ext_id TEXT NOT NULL, title TEXT NOT NULL,
  due TEXT NOT NULL DEFAULT '', list TEXT NOT NULL DEFAULT '', url TEXT NOT NULL DEFAULT '', updated TEXT NOT NULL,
  UNIQUE(source, ext_id));
CREATE TABLE IF NOT EXISTS integ_queue(id INTEGER PRIMARY KEY, adapter TEXT NOT NULL, op TEXT NOT NULL, payload TEXT NOT NULL,
  idem TEXT NOT NULL UNIQUE, status TEXT NOT NULL DEFAULT 'pending', attempts INTEGER NOT NULL DEFAULT 0, last_err TEXT NOT NULL DEFAULT '',
  created TEXT NOT NULL, done TEXT);
"""
MAIL_PRESETS = {
    "gmail": {"label": "Gmail", "imap": "imap.gmail.com:993", "smtp": "smtp.gmail.com:465",
              "help": "Google-fiók → Biztonság → Kétlépcsős azonosítás → Alkalmazásjelszavak: 16 betűs jelszó."},
    "icloud": {"label": "iCloud Mail", "imap": "imap.mail.me.com:993", "smtp": "smtp.mail.me.com:587",
               "help": "appleid.apple.com → Bejelentkezés és biztonság → Alkalmazásspecifikus jelszavak."},
    "egyeb": {"label": "Egyéb (IMAP/SMTP)", "imap": "", "smtp": "",
              "help": "A szolgáltató IMAP (993, SSL) és SMTP (465 SSL vagy 587 STARTTLS) címe és egy alkalmazásjelszó."},
}
OUTLOOK_NOTE = ("Outlook.com / Hotmail levél: a Microsoft 2024 óta csak OAuth-belépést enged IMAP/SMTP-hez, ezért "
                "alkalmazásjelszóval nem köthető be. Az Outlook-naptár a közzétett iCal-linkkel működik (olvasás).")
ADAPTERS = {
    "mail": {"label": "Levelezés (IMAP/SMTP)", "secrets": ["mail.password"], "fields": ["provider", "address", "imap", "smtp"]},
    "ical": {"label": "Naptár-feliratkozás (iCal-link: Google, Outlook)", "secrets": ["ical.urls"], "fields": []},
    "caldav": {"label": "CalDAV-naptár (iCloud, Nextcloud, Fastmail)", "secrets": ["caldav.password"], "fields": ["url", "user"]},
    "todoist": {"label": "Todoist", "secrets": ["todoist.token"], "fields": ["project"]},
    "trello": {"label": "Trello", "secrets": ["trello.key", "trello.token"], "fields": ["board", "list"]},
    "brave": {"label": "Brave Search (webkeresés a kutatáshoz)", "secrets": ["brave.key"], "fields": []},   # 6.0 (G4)
    "homeassistant": {"label": "Home Assistant (helyi hálózat, csak olvasva)", "secrets": ["ha.token"],
                      "fields": ["url", "entities"]},                                                            # 7.2 (D4)
}
SECRET_NAMES = ("mail.password", "ical.urls", "caldav.password", "todoist.token", "trello.key", "trello.token", "brave.key",
                "ha.token")
WINDOW_BACK, WINDOW_FWD = 30, 120          # naptár-szinkron ablak (nap)


class IntegError(Exception):
    pass


def _safe_url(u: str) -> str:
    u = str(u or "").strip()
    if u.startswith("webcal://"):
        u = "https://" + u[len("webcal://"):]
    p = urllib.parse.urlparse(u)
    if p.scheme != "https" and not (p.scheme == "http" and p.hostname in ("localhost", "127.0.0.1")):
        raise IntegError("csak https-cím használható")
    if not p.hostname:
        raise IntegError("érvénytelen cím")
    return u


# ------------------------------------------------------------------ iCalendar (stdlib)
def _unfold(text: str) -> list:
    out = []
    for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if line[:1] in (" ", "\t") and out:
            out[-1] += line[1:]
        elif line:
            out.append(line)
    return out


def _ics_val(v: str) -> str:
    return v.replace("\\n", " ").replace("\\N", " ").replace("\\,", ",").replace("\\;", ";").replace("\\\\", "\\").strip()


def _ics_dt(params: str, v: str):
    """-> (datetime helyi idő szerint, egész napos?)"""
    v = v.strip()
    if "VALUE=DATE" in params.upper() or re.fullmatch(r"\d{8}", v):
        return datetime.strptime(v[:8], "%Y%m%d"), True
    utc = v.endswith("Z")
    d = datetime.strptime(v.rstrip("Z")[:15], "%Y%m%dT%H%M%S")
    if utc:
        d = d.replace(tzinfo=timezone.utc).astimezone().replace(tzinfo=None)
    return d, False


def parse_ics(text: str, w0: datetime, w1: datetime) -> list:
    """VEVENT-ek az ablakban; egyszerű ismétlődés (DAILY/WEEKLY + INTERVAL, BYDAY, COUNT, UNTIL, EXDATE) kibontva."""
    evs, cur = [], None
    for line in _unfold(text):
        if line == "BEGIN:VEVENT":
            cur = {"exdate": set()}
            continue
        if line == "END:VEVENT":
            if cur is not None and "start" in cur:
                evs.append(cur)
            cur = None
            continue
        if cur is None or ":" not in line:
            continue
        head, val = line.split(":", 1)
        name, _, params = head.partition(";")
        name = name.upper()
        if name == "SUMMARY":
            cur["title"] = _ics_val(val)[:160]
        elif name == "UID":
            cur["uid"] = val.strip()[:200]
        elif name == "LOCATION":
            cur["loc"] = _ics_val(val)[:160]
        elif name == "DTSTART":
            cur["start"], cur["allday"] = _ics_dt(params, val)
        elif name == "DTEND":
            cur["end"], _ = _ics_dt(params, val)
        elif name == "DURATION":
            m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?", val.strip())
            if m:
                cur["dur"] = timedelta(days=int(m.group(1) or 0), hours=int(m.group(2) or 0), minutes=int(m.group(3) or 0))
        elif name == "RRULE":
            cur["rrule"] = dict(p.split("=", 1) for p in val.strip().split(";") if "=" in p)
        elif name == "EXDATE":
            for x in val.split(","):
                try:
                    cur["exdate"].add(_ics_dt(params, x)[0])
                except ValueError:
                    pass
        elif name == "STATUS" and val.strip().upper() == "CANCELLED":
            cur["cancelled"] = True
    out = []
    WD = {"MO": 0, "TU": 1, "WE": 2, "TH": 3, "FR": 4, "SA": 5, "SU": 6}
    for e in evs:
        if e.get("cancelled"):
            continue
        st = e["start"]
        dur = (e["end"] - st) if e.get("end") else e.get("dur") or (timedelta(days=1) if e.get("allday") else timedelta(hours=1))
        occ = [st]
        rr = e.get("rrule")
        if rr and rr.get("FREQ") in ("DAILY", "WEEKLY"):
            occ = []
            step = max(1, int(rr.get("INTERVAL", "1") or 1))
            count = int(rr["COUNT"]) if rr.get("COUNT", "").isdigit() else None
            until = None
            if rr.get("UNTIL"):
                try:
                    until = _ics_dt("", rr["UNTIL"])[0]
                except ValueError:
                    until = None
            days = [WD[d[-2:]] for d in rr.get("BYDAY", "").split(",") if d[-2:] in WD] if rr["FREQ"] == "WEEKLY" else []
            n, k = 0, 0
            while n < 2000:
                if rr["FREQ"] == "DAILY":
                    cands = [st + timedelta(days=k * step)]
                else:
                    wk0 = st - timedelta(days=st.weekday()) + timedelta(weeks=k * step)
                    cands = [wk0 + timedelta(days=d) for d in sorted(days)] if days else [st + timedelta(weeks=k * step)]
                    cands = [c.replace(hour=st.hour, minute=st.minute, second=0) for c in cands if c >= st]
                k += 1
                stop = False
                for c in cands:
                    if (until and c > until) or (count is not None and n >= count) or c > w1:
                        stop = True
                        break
                    n += 1
                    occ.append(c)
                if stop or k > 1500:
                    break
        for o in occ:
            if o in e["exdate"] or o + dur < w0 or o > w1:
                continue
            out.append({"uid": e.get("uid") or hashlib.sha1((e.get("title", "") + str(st)).encode()).hexdigest(),
                        "title": e.get("title") or "(cím nélkül)", "start": o, "end": o + dur, "allday": e.get("allday", False),
                        "loc": e.get("loc", "")})
    return out


def make_ics(uid: str, title: str, start: datetime, end: datetime) -> str:
    f = "%Y%m%dT%H%M%S"
    esc = title.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;").replace("\n", " ")
    return ("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//Alfred//HU\r\nBEGIN:VEVENT\r\n"
            f"UID:{uid}\r\nDTSTAMP:{datetime.utcnow().strftime(f)}Z\r\nDTSTART:{start.strftime(f)}\r\nDTEND:{end.strftime(f)}\r\n"
            f"SUMMARY:{esc}\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n")


# ------------------------------------------------------------------ keret
class Integrations:
    def __init__(self, store, secrets=None, clock=datetime.now, opener=None, mail=None):
        self.store, self.secrets, self.clock, self.mail = store, secrets, clock, mail
        self.db = store.db
        self.db.executescript(SCHEMA)
        self.db.commit()
        self.opener = opener or self._urlopen

    @staticmethod
    def _urlopen(req, timeout=25):
        return urllib.request.urlopen(req, timeout=timeout)

    def _now(self):
        return self.clock().strftime("%Y-%m-%dT%H:%M:%S")

    # ---- konfiguráció
    def config(self, adapter: str) -> dict:
        r = self.db.execute("SELECT * FROM integ_config WHERE adapter=?", (adapter,)).fetchone()
        return json.loads(r["config"]) if r else {}

    def _row(self, adapter):
        r = self.db.execute("SELECT * FROM integ_config WHERE adapter=?", (adapter,)).fetchone()
        return dict(r) if r else {"enabled": 0, "last_sync": None, "last_status": "", "last_ok": 0}

    def _secret(self, name):
        if self.secrets is None:
            return None
        try:
            return self.secrets.get(name)
        except Exception:
            return None

    def status(self) -> list:
        out = []
        for a, meta in ADAPTERS.items():
            r = self._row(a)
            cfg = self.config(a)
            out.append({"adapter": a, "label": meta["label"], "enabled": bool(r["enabled"]), "config": cfg,
                        "fields": meta["fields"], "secrets": {s: bool(self._secret(s)) for s in meta["secrets"]},
                        "last_sync": r["last_sync"], "last_status": r["last_status"], "last_ok": bool(r["last_ok"]),
                        "count": self._count(a)})
        return out

    def _count(self, a):
        if a in ("ical", "caldav"):
            return self.db.execute("SELECT COUNT(*) FROM ext_events WHERE source=?", (a,)).fetchone()[0]
        if a in ("todoist", "trello"):
            return self.db.execute("SELECT COUNT(*) FROM ext_tasks WHERE source=?", (a,)).fetchone()[0]
        return None

    def save(self, adapter: str, config: dict = None, secrets: dict = None, enabled=None) -> dict:
        if adapter not in ADAPTERS:
            raise IntegError("ismeretlen integráció")
        meta = ADAPTERS[adapter]
        cfg = self.config(adapter)
        for k, v in (config or {}).items():
            if k not in meta["fields"]:
                raise IntegError(f"ismeretlen mező: {k}")
            v = " ".join(str(v or "").split())[:300]
            if k == "url" and v and adapter == "homeassistant":      # D4: helyi hálózaton http is (a token nem megy ki)
                from .homeassist import check_url, HAError
                try:
                    v = check_url(v)
                except HAError as e:
                    raise IntegError(str(e))
            elif k == "url" and v:
                v = _safe_url(v)
            if k == "entities" and v:
                from .homeassist import parse_entities
                v = ", ".join(parse_entities(v))
            if k == "provider" and v and v not in MAIL_PRESETS:
                raise IntegError("szolgáltató: gmail, icloud vagy egyéb")
            if k in ("imap", "smtp") and v and not re.fullmatch(r"[A-Za-z0-9.-]+:\d{2,5}", v):
                raise IntegError(f"{k}: kiszolgáló:port alakban (pl. imap.gmail.com:993)")
            if k == "address" and v and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[A-Za-z]{2,}", v):
                raise IntegError("érvénytelen e-mail-cím")
            cfg[k] = v
        for name, val in (secrets or {}).items():
            if name not in meta["secrets"]:
                raise IntegError("ismeretlen titok")
            val = str(val or "").strip()
            if not val:
                continue
            if name == "ical.urls":
                urls = [_safe_url(u) for u in re.split(r"[\s,;]+", val) if u.strip()]
                val = "\n".join(urls[:10])
            if self.secrets is None:
                raise IntegError("a titoktár nem érhető el")
            self.secrets.set(name, val)
        if adapter == "mail" and cfg.get("provider") in MAIL_PRESETS:
            pre = MAIL_PRESETS[cfg["provider"]]
            if not cfg.get("imap"):
                cfg["imap"] = pre["imap"]
            if not cfg.get("smtp"):
                cfg["smtp"] = pre["smtp"]
        en = self._row(adapter)["enabled"] if enabled is None else int(bool(enabled))
        self.db.execute("INSERT INTO integ_config(adapter, config, enabled) VALUES(?,?,?) ON CONFLICT(adapter) DO UPDATE SET "
                        "config=excluded.config, enabled=excluded.enabled", (adapter, json.dumps(cfg, ensure_ascii=False), en))
        self.db.commit()
        self.store.audit("integ_save", {"adapter": adapter, "fields": sorted(cfg), "secrets": sorted((secrets or {}).keys()),
                                        "enabled": bool(en)}, "user")
        if adapter == "mail":
            self.apply_mail()
        return next(s for s in self.status() if s["adapter"] == adapter)

    def remove(self, adapter: str) -> bool:
        """Kikapcsolás + titkok törlése + a szinkronizált adatok törlése (a forrásban semmi nem változik)."""
        if adapter not in ADAPTERS:
            raise IntegError("ismeretlen integráció")
        for s in ADAPTERS[adapter]["secrets"]:
            try:
                self.secrets.delete(s)
            except Exception:
                pass
        self.db.execute("DELETE FROM integ_config WHERE adapter=?", (adapter,))
        self.db.execute("DELETE FROM ext_events WHERE source=?", (adapter,))
        self.db.execute("DELETE FROM ext_tasks WHERE source=?", (adapter,))
        self.db.commit()
        self.store.audit("integ_remove", {"adapter": adapter}, "user")
        if adapter == "mail":
            self.apply_mail()
        return True

    def _mark(self, adapter, ok, text):
        self.db.execute("INSERT INTO integ_config(adapter, last_sync, last_status, last_ok) VALUES(?,?,?,?) ON CONFLICT(adapter) "
                        "DO UPDATE SET last_sync=excluded.last_sync, last_status=excluded.last_status, last_ok=excluded.last_ok",
                        (adapter, self._now(), str(text)[:200], int(ok)))
        self.db.commit()

    # ---- levél: a meglévő Mail kliens beállítása a felületről (a mail.env-et felülírja)
    def apply_mail(self):
        m = self.mail
        if m is None:
            return
        cfg = self.config("mail")
        r = self._row("mail")
        pw = self._secret("mail.password")
        if r["enabled"] and cfg.get("address") and pw:
            ih, _, ip = (cfg.get("imap") or ":").partition(":")
            sh, _, sp = (cfg.get("smtp") or ":").partition(":")
            m.env.update({"MAIL_ADDRESS": cfg["address"], "MAIL_APP_PASSWORD": pw, "MAIL_IMAP_HOST": ih, "MAIL_IMAP_PORT": ip,
                          "MAIL_SMTP_HOST": sh, "MAIL_SMTP_PORT": sp})
            m.problems = []

    # ---- HTTP
    def _http(self, url, method="GET", headers=None, data=None, timeout=25):
        req = urllib.request.Request(url, data=data, method=method, headers=dict({"User-Agent": "alfred-local"}, **(headers or {})))
        try:
            with self.opener(req, timeout=timeout) as r:
                return r.status, r.read(5_000_000)
        except urllib.error.HTTPError as e:
            return e.code, e.read(200_000) if hasattr(e, "read") else b""
        except (urllib.error.URLError, OSError) as e:
            raise IntegError(f"nem érem el ({type(e).__name__}) – van internet?")

    # ---- teszt / szinkron
    def test(self, adapter: str) -> dict:
        try:
            if adapter == "mail":
                if self.mail is None:
                    raise IntegError("a levelező modul nincs bekötve")
                self.apply_mail()
                im = self.mail._imap()
                try:
                    im.noop()
                finally:
                    try:
                        im.logout()
                    except Exception:
                        pass
                text = "Bejelentkezés rendben (IMAP)."
            elif adapter == "homeassistant":               # D4: GET /api/ – csak olvas
                from .homeassist import HomeAssistant
                text = "Home Assistant: " + HomeAssistant(self).ping(force=True)
            elif adapter == "brave":                       # 6.0 (G4): egy semleges próbakeresés
                from .research60 import BraveClient
                n = len(BraveClient(lambda: self._secret("brave.key")).search("Budapest", 1))
                text = f"Brave-kulcs rendben ({n} találat a próbakeresésre)."
            else:
                text = self.sync(adapter, dry=True)
            self._mark(adapter, True, text)
            return {"ok": True, "text": text}
        except Exception as e:
            msg = str(e) if isinstance(e, IntegError) else (getattr(e, "args", [""])[0] if isinstance(getattr(e, "args", None), tuple) and e.args else type(e).__name__)
            self._mark(adapter, False, msg)
            return {"ok": False, "text": str(msg)}

    def sync_all(self) -> dict:
        out = {}
        for a in ("ical", "caldav", "todoist", "trello"):
            if self._row(a)["enabled"]:
                try:
                    out[a] = self.sync(a)
                    self._mark(a, True, out[a])
                except Exception as e:
                    out[a] = "hiba: " + str(e)
                    self._mark(a, False, str(e))
        self.flush_queue()
        return out

    def sync(self, adapter: str, dry=False) -> str:
        now = self.clock()
        w0, w1 = now - timedelta(days=WINDOW_BACK), now + timedelta(days=WINDOW_FWD)
        if adapter == "ical":
            urls = [u for u in (self._secret("ical.urls") or "").split("\n") if u.strip()]
            if not urls:
                raise IntegError("nincs megadva iCal-link")
            evs = []
            for u in urls:
                code, body = self._http(_safe_url(u))
                if code != 200 or b"BEGIN:VCALENDAR" not in body[:2000]:
                    raise IntegError(f"az iCal-link nem naptárat adott (HTTP {code})")
                evs += parse_ics(body.decode("utf-8", "replace"), w0, w1)
            return self._store_events("ical", evs, dry)
        if adapter == "caldav":
            cfg = self.config("caldav")
            url, user, pw = cfg.get("url"), cfg.get("user"), self._secret("caldav.password")
            if not (url and user and pw):
                raise IntegError("CalDAV: cím, felhasználó és jelszó kell")
            f = "%Y%m%dT%H%M%SZ"
            body = ('<?xml version="1.0" encoding="utf-8"?><c:calendar-query xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">'
                    '<d:prop><c:calendar-data/></d:prop><c:filter><c:comp-filter name="VCALENDAR"><c:comp-filter name="VEVENT">'
                    f'<c:time-range start="{w0.astimezone(timezone.utc).strftime(f)}" end="{w1.astimezone(timezone.utc).strftime(f)}"/>'
                    '</c:comp-filter></c:comp-filter></c:filter></c:calendar-query>').encode()
            if urllib.parse.urlparse(url).path.strip("/").count("/") < 2:        # kiszolgáló-gyökér: felderítés
                found = self.discover(url, user, pw)
                if found != url and not dry:
                    cfg["url"] = found
                    self.db.execute("UPDATE integ_config SET config=? WHERE adapter='caldav'", (json.dumps(cfg, ensure_ascii=False),))
                    self.db.commit()
                url = found
            code, resp = self._http(_safe_url(url), "REPORT", {"Depth": "1", "Content-Type": "application/xml; charset=utf-8",
                                                               "Authorization": self._basic(user, pw)}, body)
            if code == 401:
                raise IntegError("CalDAV: hibás felhasználó vagy alkalmazásjelszó")
            if code not in (200, 207):
                raise IntegError(f"CalDAV: a kiszolgáló hibát adott (HTTP {code}) – a naptár pontos címe kell")
            evs = []
            try:
                root = ET.fromstring(resp)
                for cd in root.iter("{urn:ietf:params:xml:ns:caldav}calendar-data"):
                    evs += parse_ics(cd.text or "", w0, w1)
            except ET.ParseError:
                raise IntegError("CalDAV: érthetetlen válasz")
            return self._store_events("caldav", evs, dry)
        if adapter == "todoist":
            tok = self._secret("todoist.token")
            if not tok:
                raise IntegError("Todoist: API-token kell (Beállítások → Integrációk → Fejlesztő)")
            code, body = self._http("https://api.todoist.com/rest/v2/tasks", headers={"Authorization": "Bearer " + tok})
            if code in (401, 403):
                raise IntegError("Todoist: érvénytelen token")
            if code != 200:
                raise IntegError(f"Todoist: HTTP {code}")
            items = [{"ext_id": str(t["id"]), "title": str(t.get("content", ""))[:200],
                      "due": str((t.get("due") or {}).get("date", ""))[:10], "list": str(t.get("project_id", "")),
                      "url": str(t.get("url", ""))} for t in json.loads(body or b"[]")]
            return self._store_tasks("todoist", items, dry)
        if adapter == "trello":
            key, tok, board = self._secret("trello.key"), self._secret("trello.token"), self.config("trello").get("board")
            if not (key and tok and board):
                raise IntegError("Trello: API-kulcs, token és tábla-azonosító kell")
            q = urllib.parse.urlencode({"key": key, "token": tok, "fields": "name,due,idList,shortUrl,closed"})
            code, body = self._http(f"https://api.trello.com/1/boards/{urllib.parse.quote(board)}/cards?{q}")
            if code in (401, 403):
                raise IntegError("Trello: érvénytelen kulcs vagy token")
            if code != 200:
                raise IntegError(f"Trello: HTTP {code} – a tábla azonosítója a tábla címében van (trello.com/b/AZONOSÍTÓ)")
            items = [{"ext_id": c["id"], "title": str(c.get("name", ""))[:200], "due": str(c.get("due") or "")[:10],
                      "list": c.get("idList", ""), "url": c.get("shortUrl", "")} for c in json.loads(body or b"[]") if not c.get("closed")]
            return self._store_tasks("trello", items, dry)
        raise IntegError("ez az integráció nem szinkronizál")

    def discover(self, url, user, pw) -> str:
        """CalDAV-felderítés: kiszolgáló-gyökérből (pl. https://caldav.icloud.com/) az első eseményeket tároló naptárig."""
        auth = {"Authorization": self._basic(user, pw), "Depth": "0", "Content-Type": "application/xml; charset=utf-8"}
        base = _safe_url(url)

        def prop(u, body, depth="0"):
            code, resp = self._http(u, "PROPFIND", dict(auth, Depth=depth), body.encode())
            if code == 401:
                raise IntegError("CalDAV: hibás felhasználó vagy alkalmazásjelszó")
            if code not in (200, 207):
                raise IntegError(f"CalDAV: a felderítés nem sikerült (HTTP {code})")
            return ET.fromstring(resp)

        def href(root, tag):
            for el in root.iter(tag):
                h = el.find("{DAV:}href")
                if h is not None and h.text:
                    return urllib.parse.urljoin(base, h.text.strip())
            return None
        try:
            r = prop(base, '<d:propfind xmlns:d="DAV:"><d:prop><d:current-user-principal/></d:prop></d:propfind>')
            principal = href(r, "{DAV:}current-user-principal") or base
            r = prop(principal, '<d:propfind xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"><d:prop><c:calendar-home-set/></d:prop></d:propfind>')
            home = href(r, "{urn:ietf:params:xml:ns:caldav}calendar-home-set")
            if not home:
                return base
            r = prop(home, '<d:propfind xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"><d:prop><d:resourcetype/>'
                           '<c:supported-calendar-component-set/></d:prop></d:propfind>', "1")
        except ET.ParseError:
            raise IntegError("CalDAV: érthetetlen válasz a felderítésnél")
        for resp in r.iter("{DAV:}response"):
            h = resp.find("{DAV:}href")
            rt = resp.find(".//{DAV:}resourcetype")
            if h is None or rt is None or rt.find("{urn:ietf:params:xml:ns:caldav}calendar") is None:
                continue
            comps = [c.get("name") for c in resp.iter("{urn:ietf:params:xml:ns:caldav}comp")]
            if not comps or "VEVENT" in comps:
                return urllib.parse.urljoin(base, h.text.strip())
        raise IntegError("CalDAV: nem találtam eseményeket tároló naptárat")

    @staticmethod
    def _basic(user, pw):
        return "Basic " + base64.b64encode(f"{user}:{pw}".encode()).decode()

    def _store_events(self, src, evs, dry) -> str:
        if dry:
            return f"Kapcsolat rendben: {len(evs)} esemény az ablakban."
        self.db.execute("DELETE FROM ext_events WHERE source=?", (src,))
        n = 0
        for e in evs:
            d = e["start"].date().isoformat()
            st, en = ("00:00", "23:59") if e["allday"] else (e["start"].strftime("%H:%M"),
                                                             (e["end"] if e["end"].date() == e["start"].date() else e["start"].replace(hour=23, minute=59)).strftime("%H:%M"))
            try:
                self.db.execute("INSERT OR IGNORE INTO ext_events(source, uid, title, day, start, end, allday, location, updated) "
                                "VALUES(?,?,?,?,?,?,?,?,?)", (src, e["uid"], e["title"], d, st, en, int(e["allday"]), e["loc"], self._now()))
                n += 1
            except Exception:
                pass
        self.db.commit()
        return f"{n} esemény szinkronizálva."

    def _store_tasks(self, src, items, dry) -> str:
        if dry:
            return f"Kapcsolat rendben: {len(items)} feladat."
        self.db.execute("DELETE FROM ext_tasks WHERE source=?", (src,))
        for t in items:
            self.db.execute("INSERT OR REPLACE INTO ext_tasks(source, ext_id, title, due, list, url, updated) VALUES(?,?,?,?,?,?,?)",
                            (src, t["ext_id"], t["title"], t["due"], t["list"], t["url"], self._now()))
        self.db.commit()
        return f"{len(items)} feladat szinkronizálva."

    # ---- olvasás a többi modulnak
    def events(self, d0: date, days: int) -> list:
        d1 = d0 + timedelta(days=days)
        return [dict(r) for r in self.db.execute("SELECT * FROM ext_events WHERE day>=? AND day<? ORDER BY day, start",
                                                 (d0.isoformat(), d1.isoformat()))]

    def tasks(self) -> list:
        return [dict(r) for r in self.db.execute("SELECT * FROM ext_tasks ORDER BY due='' , due, id")]

    # ---- írás (külső művelet: a hívó a jóváhagyási kapun át jön) – idempotens sorral
    def enqueue(self, adapter, op, payload: dict, idem: str = None) -> dict:
        idem = idem or hashlib.sha256(json.dumps([adapter, op, payload], sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:32]
        cur = self.db.execute("INSERT OR IGNORE INTO integ_queue(adapter, op, payload, idem, created) VALUES(?,?,?,?,?)",
                              (adapter, op, json.dumps(payload, ensure_ascii=False), idem, self._now()))
        self.db.commit()
        dup = cur.rowcount == 0
        res = self.flush_queue(only=idem)
        row = dict(self.db.execute("SELECT * FROM integ_queue WHERE idem=?", (idem,)).fetchone())
        return {"status": row["status"], "duplicate": dup, "error": row["last_err"], "flushed": res}

    def flush_queue(self, only: str = None) -> int:
        q = "SELECT * FROM integ_queue WHERE status='pending'" + (" AND idem=?" if only else "") + " ORDER BY id"
        sent = 0
        for r in self.db.execute(q, (only,) if only else ()).fetchall():
            try:
                self._send(r["adapter"], r["op"], json.loads(r["payload"]), r["idem"])
                self.db.execute("UPDATE integ_queue SET status='done', done=?, attempts=attempts+1 WHERE id=?", (self._now(), r["id"]))
                sent += 1
            except IntegError as e:
                att = r["attempts"] + 1
                st = "failed" if att >= 5 or "érvénytelen" in str(e) or "hibás" in str(e) else "pending"
                self.db.execute("UPDATE integ_queue SET attempts=?, last_err=?, status=? WHERE id=?", (att, str(e)[:200], st, r["id"]))
            self.db.commit()
        return sent

    def _send(self, adapter, op, p, idem):
        if adapter == "todoist" and op == "add":
            tok = self._secret("todoist.token")
            if not tok:
                raise IntegError("Todoist: nincs token")
            body = {"content": p["title"]}
            if p.get("due"):
                body["due_date"] = p["due"]
            if self.config("todoist").get("project"):
                body["project_id"] = self.config("todoist")["project"]
            code, _ = self._http("https://api.todoist.com/rest/v2/tasks", "POST",
                                 {"Authorization": "Bearer " + tok, "Content-Type": "application/json", "X-Request-Id": idem},
                                 json.dumps(body).encode())
            if code in (401, 403):
                raise IntegError("Todoist: érvénytelen token")
            if code not in (200, 201):
                raise IntegError(f"Todoist: HTTP {code}")
            return
        if adapter == "trello" and op == "add":
            key, tok = self._secret("trello.key"), self._secret("trello.token")
            lst = p.get("list")
            if not (key and tok and lst):
                raise IntegError("Trello: kulcs, token és lista kell")
            q = urllib.parse.urlencode({"key": key, "token": tok, "idList": lst, "name": p["title"], **({"due": p["due"]} if p.get("due") else {})})
            code, _ = self._http("https://api.trello.com/1/cards?" + q, "POST")
            if code in (401, 403):
                raise IntegError("Trello: érvénytelen kulcs vagy token")
            if code != 200:
                raise IntegError(f"Trello: HTTP {code}")
            return
        if adapter == "caldav" and op == "add":
            cfg = self.config("caldav")
            pw = self._secret("caldav.password")
            if not (cfg.get("url") and cfg.get("user") and pw):
                raise IntegError("CalDAV: nincs beállítva")
            uid = p.get("uid") or idem
            ics = make_ics(uid, p["title"], datetime.fromisoformat(p["start"]), datetime.fromisoformat(p["end"]))
            url = _safe_url(cfg["url"]).rstrip("/") + "/" + uid + ".ics"
            code, _ = self._http(url, "PUT", {"Authorization": self._basic(cfg["user"], pw), "Content-Type": "text/calendar; charset=utf-8",
                                              "If-None-Match": "*"}, ics.encode())
            if code == 412:
                return                                                     # már ott van (idempotens)
            if code == 401:
                raise IntegError("CalDAV: hibás felhasználó vagy jelszó")
            if code not in (200, 201, 204):
                raise IntegError(f"CalDAV: HTTP {code}")
            return
        raise IntegError("ismeretlen művelet")

    def queue(self, n=20) -> list:
        return [dict(r) for r in self.db.execute("SELECT id, adapter, op, status, attempts, last_err, created, done FROM integ_queue "
                                                 "ORDER BY id DESC LIMIT ?", (n,))]


def add_tools(tb, ig: "Integrations"):
    from .tools import Tool, ToolError

    def guard(fn):
        def w(**kw):
            try:
                return fn(**kw)
            except IntegError as e:
                raise ToolError(str(e))
        return w

    def st():
        lines = []
        for s in ig.status():
            on = "BE" if s["enabled"] else "ki"
            extra = f" · {s['count']} elem" if s["count"] else ""
            lines.append(f"• {s['label']}: {on}{extra}" + (f" – {s['last_status']}" if s["last_status"] else ""))
        return {"text": "\n".join(lines) + "\nBeállítás: Gépház → Integrációk."}

    def ext_cal(days=7):
        today = ig.clock().date()
        ev = ig.events(today, max(1, min(60, int(days))))
        return {"text": "\n".join(f"{e['day']} {'' if e['allday'] else e['start'] + ' '}{e['title']} ({e['source']})" for e in ev)
                or "Nincs külső naptári esemény (vagy nincs bekötve: Gépház → Integrációk)."}

    def ext_tasks():
        ts = ig.tasks()
        return {"text": "\n".join(f"• {t['title']}" + (f" – {t['due']}" if t["due"] else "") + f" ({t['source']})" for t in ts[:40])
                or "Nincs külső feladat (vagy nincs bekötve)."}

    def add_task(title, service="todoist", due="", list=""):
        if service not in ("todoist", "trello"):
            raise ToolError("szolgáltatás: todoist vagy trello")
        if not ig._row(service)["enabled"]:
            raise ToolError(f"a(z) {service} nincs bekötve (Gépház → Integrációk)")
        r = ig.enqueue(service, "add", {"title": title[:200], "due": due[:10], "list": list or ig.config("trello").get("list", "")})
        if r["duplicate"]:
            return {"text": "Ezt a feladatot már elküldtem korábban – nem küldöm kétszer."}
        if r["status"] == "done":
            return {"text": f"Felvéve a(z) {service} szolgáltatásba: {title}"}
        return {"text": f"Most nem érem el a(z) {service} szolgáltatást ({r['error']}); sorba tettem, a következő szinkronnál megy ki."}

    def add_ev(title, day, start, end):
        if not ig._row("caldav")["enabled"]:
            raise ToolError("a CalDAV-naptár nincs bekötve (Gépház → Integrációk)")
        r = ig.enqueue("caldav", "add", {"title": title[:160], "start": f"{day}T{start}", "end": f"{day}T{end}", "uid": str(uuid.uuid4())})
        return {"text": "Felvéve a külső naptárba." if r["status"] == "done" else f"Sorba téve ({r['error']}); a következő szinkronnál megy ki."}

    tb.add(Tool("integ.status", "az integrációk állapota (levél, naptár, Todoist, Trello)", "read", {}, guard(st)))
    tb.add(Tool("ext.calendar", "a külső naptárak eseményei (days? alap 7)", "read", {"days": (int, False)}, guard(ext_cal),
                untrusted_output=True, sensitive=True))
    tb.add(Tool("ext.tasks", "a Todoist/Trello feladatok", "read", {}, guard(ext_tasks), untrusted_output=True, sensitive=True))
    tb.add(Tool("ext.task_add", "feladat felvétele Todoistba vagy Trellóba (title, service?, due?, list?) – jóváhagyással",
                "external", {"title": (str, True), "service": (str, False), "due": (str, False), "list": (str, False)},
                guard(add_task)))
    tb.add(Tool("ext.event_add", "esemény felvétele a CalDAV-naptárba (title, day, start, end) – jóváhagyással", "external",
                {"title": (str, True), "day": (str, True), "start": (str, True), "end": (str, True)}, guard(add_ev)))
    tb.integrations = ig
