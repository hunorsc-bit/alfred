"""Jerome – zene (5.0): helyi zenefájlok és internetes rádió. Nincs fiók, nincs felhő-API.

- Helyi zene: a beállított mappa (jerome.music_dir; üres = a Windows Zene mappa) fájljai. Lejátszás: lejátszási lista (.m3u)
  a saját munkamappában, a Windows alapértelmezett lejátszójával megnyitva. Szünet/következő/előző: Windows-médiabillentyű.
- Hangulat: a mappa- és fájlnevekben keres (pl. „nyugodt”, „chill”, „edzés”, „fókusz”), vagy a saját, elnevezett listáidból.
- Rádió: a SAJÁT listád (név + https stream-cím); gyári, ellenőrizetlen címet nem adunk. Csak https.
- Játék közben nincs külön szabály (a felhasználó döntése). Nem pusztító művelet: hangból is indítható.
"""
import os
import re
import sys
import unicodedata
from datetime import datetime

from .tools import Tool, ToolError

AUDIO = (".mp3", ".flac", ".m4a", ".aac", ".wav", ".ogg", ".opus", ".wma")
MOODS = {
    "nyugodt": ("nyugodt", "nyugi", "chill", "relax", "lounge", "ambient", "akusztik", "acoustic", "lassu", "calm", "piano", "zongora"),
    "vidam": ("vidam", "party", "buli", "happy", "dance", "pop", "summer", "nyar"),
    "fokusz": ("fokusz", "focus", "study", "tanul", "lofi", "lo-fi", "instrumental", "klasszikus", "classical"),
    "edzes": ("edzes", "workout", "gym", "run", "futas", "rock", "metal", "edm", "energy"),
    "romantikus": ("romantikus", "love", "szerelem", "ballad", "jazz", "soul"),
}
MOOD_NAMES = {"nyugodt": "nyugodt", "vidam": "vidám", "fokusz": "fókusz", "edzes": "edzés", "romantikus": "romantikus"}
SCHEMA = """
CREATE TABLE IF NOT EXISTS jerome_radio(id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE COLLATE NOCASE, url TEXT NOT NULL,
  added TEXT NOT NULL);
"""
MAX_SCAN = 20000
MAX_LIST = 300
VK = {"pause": 0xB3, "next": 0xB0, "prev": 0xB1, "stop": 0xB2}


class JeromeError(Exception):
    pass


def _fold(s):
    s = unicodedata.normalize("NFKD", str(s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def mood_of(text: str) -> str:
    """A szöveg (kérés) melyik hangulatra utal – '' ha egyikre sem."""
    f = _fold(text)
    for m, words in MOODS.items():
        if m in f or MOOD_NAMES[m] in str(text).lower() or any(re.search(r"\b" + re.escape(w), f) for w in words[:1]):
            return m
    for m, words in MOODS.items():
        if any(w in f for w in words):
            return m
    return ""


class Jerome:
    def __init__(self, store, sget=None, clock=datetime.now, work_dir: str = "", startfile=None, keypress=None):
        self.store, self.clock = store, clock
        self.sget = sget or (lambda k: "")
        self.work_dir = work_dir
        self._startfile = startfile
        self._keypress = keypress
        store.db.executescript(SCHEMA)
        self.last = ""

    # ---------- könyvtár ----------
    def music_dir(self) -> str:
        d = str(self.sget("jerome.music_dir") or "").strip()
        return os.path.expandvars(os.path.expanduser(d)) if d else os.path.join(os.path.expanduser("~"), "Music")

    def scan(self) -> list:
        root = self.music_dir()
        if not os.path.isdir(root):
            raise JeromeError(f"nincs zenemappa: {root} (Gépház → jerome.music_dir)")
        out = []
        for dp, dns, fns in os.walk(root):
            dns[:] = sorted(d for d in dns if not d.startswith("."))
            for fn in sorted(fns):
                if fn.lower().endswith(AUDIO):
                    out.append(os.path.join(dp, fn))
                    if len(out) >= MAX_SCAN:
                        return out
        return out

    def select(self, query: str = "", mood: str = "") -> list:
        files = self.scan()
        if not files:
            raise JeromeError("a zenemappában nincs zenefájl")
        root = self.music_dir()
        if mood:
            words = MOODS.get(mood, ())
            hit = [p for p in files if any(w in _fold(os.path.relpath(p, root)) for w in words)]
            if not hit:
                raise JeromeError(f"nem találtam „{MOOD_NAMES.get(mood, mood)}” hangulatú mappát vagy fájlt "
                                  f"(a mappák vagy fájlok nevében keresek, pl. „{words[1] if len(words) > 1 else mood}”)")
            return hit[:MAX_LIST]
        q = _fold(query).strip()
        if q:
            terms = [t for t in re.split(r"\s+", q) if len(t) > 1]
            hit = [p for p in files if all(t in _fold(os.path.relpath(p, root)) for t in terms)]
            if not hit:
                raise JeromeError(f"nem találok ilyet a zenék között: „{query}”")
            return hit[:MAX_LIST]
        return files[:MAX_LIST]

    # ---------- lejátszás ----------
    def _open(self, path: str):
        if self._startfile:
            return self._startfile(path)
        if not sys.platform.startswith("win"):
            raise JeromeError("a lejátszás csak Windowson indítható")
        try:
            os.startfile(path)                       # a Windows alapértelmezett lejátszója
        except OSError as e:
            raise JeromeError(f"nem sikerült elindítani a lejátszót ({type(e).__name__})")

    def _playlist(self, entries: list, name: str) -> str:
        if not self.work_dir:
            raise JeromeError("nincs munkamappa")
        os.makedirs(self.work_dir, exist_ok=True)
        p = os.path.join(self.work_dir, name + ".m3u")
        with open(p, "w", encoding="utf-8") as f:
            f.write("#EXTM3U\n" + "\n".join(entries) + "\n")
        return p

    def play(self, query: str = "", mood: str = "") -> dict:
        files = self.select(query, mood)
        p = self._playlist(files, "jerome")
        self._open(p)
        what = f"„{MOOD_NAMES.get(mood, mood)}” hangulat" if mood else (f"„{query}”" if query else "a zenemappa")
        self.last = what
        return {"text": f"Szól: {what} – {len(files)} szám a lejátszási listán.", "count": len(files)}

    def key(self, action: str) -> dict:
        if action not in VK:
            raise JeromeError("ismeretlen művelet")
        try:
            if self._keypress:
                self._keypress(VK[action])
            elif sys.platform.startswith("win"):
                import ctypes
                ctypes.windll.user32.keybd_event(VK[action], 0, 0, 0)
                ctypes.windll.user32.keybd_event(VK[action], 0, 2, 0)
            else:
                raise JeromeError("a médiabillentyű csak Windowson működik")
        except OSError as e:
            raise JeromeError(f"a médiabillentyű nem ment át ({type(e).__name__})")
        return {"text": {"pause": "Szünet / folytatás.", "next": "Következő szám.", "prev": "Előző szám.", "stop": "Leállítva."}[action]}

    def moods(self) -> dict:
        files = self.scan()
        root = self.music_dir()
        out = {}
        for m, words in MOODS.items():
            out[m] = sum(1 for p in files if any(w in _fold(os.path.relpath(p, root)) for w in words))
        return {"total": len(files), "moods": out, "dir": root}

    # ---------- rádió ----------
    @staticmethod
    def check_url(url: str) -> str:
        u = str(url or "").strip()
        if not re.match(r"^https://[A-Za-z0-9.-]+(:\d+)?(/[^\s]*)?$", u):
            raise JeromeError("a rádió címe csak https:// kezdetű, szóköz nélküli cím lehet")
        return u[:500]

    def radio_add(self, name: str, url: str) -> dict:
        name = " ".join(str(name or "").split())[:60]
        if not name:
            raise JeromeError("név kell")
        u = self.check_url(url)
        if self.store.db.execute("SELECT COUNT(*) FROM jerome_radio").fetchone()[0] >= 100:
            raise JeromeError("legfeljebb 100 rádió lehet a listán")
        self.store.db.execute("INSERT INTO jerome_radio(name,url,added) VALUES(?,?,?) ON CONFLICT(name) DO UPDATE SET url=excluded.url",
                              (name, u, self.clock().isoformat(timespec="seconds")))
        self.store.db.commit()
        return {"name": name, "url": u}

    def radios(self) -> list:
        return [dict(r) for r in self.store.db.execute("SELECT name,url,added FROM jerome_radio ORDER BY name COLLATE NOCASE")]

    def radio_remove(self, name: str) -> bool:
        cur = self.store.db.execute("DELETE FROM jerome_radio WHERE name=? COLLATE NOCASE", (str(name or "").strip(),))
        self.store.db.commit()
        return cur.rowcount > 0

    def radio_play(self, name: str) -> dict:
        rs = self.radios()
        n = _fold(name).strip()
        r = next((x for x in rs if _fold(x["name"]) == n), None) or next((x for x in rs if n and n in _fold(x["name"])), None)
        if r is None:
            raise JeromeError("nincs ilyen rádió a listádon – add hozzá: „add hozzá a rádiót: Név – https://…”" if rs
                              else "még nincs rádió a listádon – add hozzá: „add hozzá a rádiót: Név – https://…”")
        p = self._playlist(["#EXTINF:-1," + r["name"], self.check_url(r["url"])], "jerome-radio")
        self._open(p)
        self.last = r["name"]
        return {"text": f"Szól: {r['name']} (rádió)."}


def add_tools(tb, j: Jerome):
    tb.jerome = j

    def guard(fn):
        def w(*a, **k):
            try:
                return fn(*a, **k)
            except JeromeError as e:
                return f"nem végezhető el: {e}"
        return w

    def t_play(query="", mood=""):
        m = mood_of(mood) if mood else ""
        if mood and not m:
            raise JeromeError("ismert hangulatok: " + ", ".join(MOOD_NAMES.values()))
        return j.play(query, m)

    def prep_radio(args):                     # jóváhagyás ELŐTT: http vagy hibás cím ne kérjen jóváhagyást
        try:
            j.check_url(args.get("url"))
        except JeromeError as e:
            raise ToolError(str(e))
        return args

    def t_moods():
        d = j.moods()
        return {"text": f"Zenemappa: {d['dir']} – {d['total']} szám.\nHangulatok (mappa-/fájlnév alapján): " + ", ".join(
            f"{MOOD_NAMES[m]} {n}" for m, n in d["moods"].items()) + ".\nPélda: „játssz valami nyugodtat”, „játszd: Queen”."}

    def t_radios():
        rs = j.radios()
        if not rs:
            return {"text": "Még nincs rádió a listádon. Add hozzá: „add hozzá a rádiót: Név – https://…” (csak https)."}
        return {"text": "Rádióid:\n" + "\n".join(f"• {r['name']}" for r in rs)}

    tb.add(Tool("music.play", "helyi zene lejátszása (query?: előadó/cím/mappa, mood?: nyugodt/vidám/fókusz/edzés/romantikus)", "write",
                {"query": (str, False), "mood": (str, False)}, guard(t_play)))
    tb.add(Tool("music.pause", "zene szüneteltetése / folytatása", "write", {}, guard(lambda: j.key("pause"))))
    tb.add(Tool("music.next", "következő szám", "write", {}, guard(lambda: j.key("next"))))
    tb.add(Tool("music.prev", "előző szám a lejátszásban", "write", {}, guard(lambda: j.key("prev"))))
    tb.add(Tool("music.stop", "zene leállítása", "write", {}, guard(lambda: j.key("stop"))))
    tb.add(Tool("music.moods", "a zenemappa áttekintése hangulatok szerint", "read", {}, guard(t_moods)))
    tb.add(Tool("radio.list", "a saját rádiólistád", "read", {}, guard(t_radios)))
    tb.add(Tool("radio.play", "rádió indítása a listádról (name)", "write", {"name": (str, True)}, guard(lambda name: j.radio_play(name))))
    tb.add(Tool("radio.add", "rádió felvétele a listára (name, url: https)", "write", {"name": (str, True), "url": (str, True)},
                guard(lambda name, url: (lambda r: {"text": f"Felvettem: {r['name']}."})(j.radio_add(name, url))),
                prepare=prep_radio))
    tb.add(Tool("radio.remove", "rádió levétele a listáról (name)", "destructive", {"name": (str, True)},
                guard(lambda name: {"text": "Levettem." if j.radio_remove(name) else "Nincs ilyen a listán."})))
