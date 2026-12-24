"""Napi jelentés (rep80) – a telefonos főoldal „Rögzítés” lapjához (a felhasználó képernyővideója alapján).

Egy nap = egy jelentés: mai számok (zárt mezőkészlet, kézzel számlálva), elvégzett munka (szöveg; a nyomva tartott
hangjegyzet ide fűződik időbélyeggel), késések (kapcsoló + szöveg), állapot: vázlat → lezárva.
- Helyben marad: a lezárás NEM küld sehova, csak a Jegyzetek közé ment egy szöveges összefoglalót és naplóz (audit).
- Kitalált adat nincs: minden mezőt a felhasználó tölt ki (szóban vagy kézzel); üres mező üres marad.
- A webes írás olvasás módban tiltott (409) – azt a web.py ellenőrzi.
"""
import json
from datetime import datetime

SCHEMA = """
CREATE TABLE IF NOT EXISTS daily_reports(day TEXT PRIMARY KEY, data TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'draft',
  created TEXT NOT NULL, updated TEXT NOT NULL, closed TEXT, note_id INTEGER);
"""
COUNTS = (("rendeles", "Rendelés leadva"), ("visszaigazolas", "Visszaigazolás érkezett"),
          ("ajanlat", "Árajánlat bekérve"), ("szallitas", "Szállítás megérkezett"))
MAX_WORK = 8000
MAX_DELAY = 1000
MAX_NOTES = 60
MAX_COUNT = 9999


class ReportError(Exception):
    pass


def _empty() -> dict:
    return {"counts": {k: 0 for k, _ in COUNTS}, "work": "", "notes": [], "delays": {"on": False, "text": ""}}


class DailyReports:
    def __init__(self, store, clock=datetime.now):
        self.store, self.db, self.clock = store, store.db, clock
        self.db.executescript(SCHEMA)
        self.db.commit()

    def _now(self):
        return self.clock().strftime("%Y-%m-%dT%H:%M:%S")

    def _day(self):
        return self.clock().date().isoformat()

    def _load(self, day):
        r = self.db.execute("SELECT * FROM daily_reports WHERE day=?", (day,)).fetchone()
        return dict(r) if r else None

    def today(self) -> dict:
        """A mai jelentés (ha még nincs, üres vázlat – nem írja ki), a sorszámmal együtt."""
        day = self._day()
        r = self._load(day)
        n = self.db.execute("SELECT COUNT(*) AS c FROM daily_reports WHERE day<?", (day,)).fetchone()["c"]
        data = _empty()
        if r:
            try:
                data.update(json.loads(r["data"]))
            except ValueError:
                pass
        return {"day": day, "seq": n + 1, "exists": bool(r), "status": r["status"] if r else "draft",
                "updated": r["updated"] if r else None, "closed": r["closed"] if r else None,
                "fields": [{"id": k, "label": lbl} for k, lbl in COUNTS], **data}

    def _write(self, data: dict, status: str = "draft", closed=None, note_id=None):
        day, now = self._day(), self._now()
        cur = self._load(day)
        js = json.dumps(data, ensure_ascii=False)
        if cur:
            self.db.execute("UPDATE daily_reports SET data=?,status=?,updated=?,closed=?,note_id=COALESCE(?,note_id) WHERE day=?",
                            (js, status, now, closed, note_id, day))
        else:
            self.db.execute("INSERT INTO daily_reports(day,data,status,created,updated,closed,note_id) VALUES(?,?,?,?,?,?,?)",
                            (day, js, status, now, now, closed, note_id))
        self.db.commit()

    def _data(self) -> dict:
        t = self.today()
        return {k: t[k] for k in ("counts", "work", "notes", "delays")}, t

    def _check_open(self, t):
        if t["status"] == "closed":
            raise ReportError("a mai jelentés már le van zárva – előbb nyisd újra")

    def save(self, body: dict) -> dict:
        data, t = self._data()
        self._check_open(t)
        if "counts" in body:
            c = body.get("counts")
            if not isinstance(c, dict):
                raise ReportError("számok: érvénytelen formátum")
            for k, _ in COUNTS:
                if k in c:
                    try:
                        v = int(c[k])
                    except (TypeError, ValueError):
                        raise ReportError("számok: egész szám kell")
                    if not 0 <= v <= MAX_COUNT:
                        raise ReportError("számok: 0 és %d között" % MAX_COUNT)
                    data["counts"][k] = v
        if "work" in body:
            w = str(body.get("work") or "")
            if len(w) > MAX_WORK:
                raise ReportError("az elvégzett munka legfeljebb %d karakter" % MAX_WORK)
            data["work"] = w
        if "delays" in body:
            d = body.get("delays") or {}
            if not isinstance(d, dict):
                raise ReportError("késések: érvénytelen formátum")
            txt = str(d.get("text") or "")
            if len(txt) > MAX_DELAY:
                raise ReportError("a késések leírása legfeljebb %d karakter" % MAX_DELAY)
            data["delays"] = {"on": d.get("on") is True, "text": txt}
        self._write(data)
        return self.today()

    def add_voice(self, text: str) -> dict:
        """Nyomva tartott hangjegyzet → az „Elvégzett munka” végére, időbélyeggel."""
        text = " ".join(str(text or "").split())
        if not text:
            raise ReportError("üres hangjegyzet")
        data, t = self._data()
        self._check_open(t)
        if len(data["notes"]) >= MAX_NOTES:
            raise ReportError("ma már %d hangjegyzet van a jelentésben" % MAX_NOTES)
        w = (data["work"].rstrip() + "\n" + text).strip() if data["work"].strip() else text
        if len(w) > MAX_WORK:
            raise ReportError("az elvégzett munka megtelt (%d karakter)" % MAX_WORK)
        at = self.clock().strftime("%H:%M")
        data["work"] = w
        data["notes"].append({"t": at, "len": len(text)})
        self._write(data)
        out = self.today()
        out["filed"] = {"section": "Elvégzett munka", "t": at}
        return out

    def summary(self, t: dict) -> str:
        lines = ["Napi jelentés – %s (%d.)" % (t["day"], t["seq"])]
        lab = dict(COUNTS)
        nums = ", ".join("%s: %d" % (lab[k], t["counts"].get(k, 0)) for k, _ in COUNTS)
        lines.append("Mai számok: " + nums)
        if t["work"].strip():
            lines.append("Elvégzett munka:\n" + t["work"].strip())
        d = t["delays"]
        lines.append("Késés: " + ((d["text"].strip() or "igen, leírás nélkül") if d.get("on") else "nem volt"))
        return "\n".join(lines)

    def close(self) -> dict:
        data, t = self._data()
        self._check_open(t)
        nid = self.store.add_note(self.summary(t))
        self._write(data, "closed", self._now(), nid)
        self.store.audit("report_close", {"day": t["day"], "note": nid}, "user")
        return self.today()

    def reopen(self) -> dict:
        data, t = self._data()
        if t["status"] != "closed":
            return t
        self._write(data, "draft", None)
        self.store.audit("report_reopen", {"day": t["day"]}, "user")
        return self.today()
