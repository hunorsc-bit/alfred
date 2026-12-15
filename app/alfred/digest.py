"""Reggeli összefoglaló (2.9): sablon, LLM nélkül – gyors, determinisztikus, és nem küld ki semmit.

Tartalom: napi lista (hétfőn heti terv), olvasatlan levelek (ha a Gmail be van állítva), top 5 hír, rendszerállapot.
Ütemezés: naponta egyszer, a beállított időponttól (alapból 07:00) – ha az Alfréd akkor nem futott, délig pótolja.
Fontos: csak akkor szól, amikor az Alfréd fut; ez nem rendszerszolgáltatás. A beállítás a store `settings` táblájában él.
"""

import re
import threading
from datetime import datetime

DEFAULT_TIME = "07:00"
CATCHUP_UNTIL = 12          # ennyi óráig pótolja a lemaradt összefoglalót
_TIME_RE = re.compile(r"^([01]?\d|2[0-3]):([0-5]\d)$")


def parse_time(s) -> str:
    """„7”, „7:00”, „07:30”, „7 óra” -> „HH:MM”; hibára ValueError."""
    t = str(s or "").strip().lower().replace("órakor", "").replace("óra", "").replace("h", "").strip()
    if re.fullmatch(r"\d{1,2}", t):
        t += ":00"
    t = t.replace(".", ":")
    m = _TIME_RE.match(t)
    if not m:
        raise ValueError("az időpont „ÓÓ:PP” alakú legyen, pl. 7:00")
    return f"{int(m.group(1)):02d}:{m.group(2)}"


class Digest:
    def __init__(self, store, clock, sections):
        """sections: {"today": fn()->str, "week": fn()->str, "mail": fn()->str, "news": fn()->str, "status": fn()->str};
        bármelyik hiányozhat vagy hibázhat – a hiba csak az adott blokkot érinti."""
        self.store, self.clock, self.sections = store, clock, sections
        self.lock = threading.Lock()
        self.scheduler = False      # csak az éles indítás (terminal.build) kapcsolja be; a tesztek csendben maradnak

    # ---- beállítás
    def enabled(self) -> bool:
        return self.store.get_setting("digest.enabled", "1") == "1"

    def time(self) -> str:
        return self.store.get_setting("digest.time", DEFAULT_TIME)

    def last(self) -> str:
        return self.store.get_setting("digest.last", "")

    def set(self, enabled=None, at=None) -> str:
        if at not in (None, ""):
            self.store.set_setting("digest.time", parse_time(at))
        if enabled is not None:
            self.store.set_setting("digest.enabled", "1" if enabled else "0")
        return self.status_text()

    def status_text(self) -> str:
        if not self.enabled():
            return "A reggeli összefoglaló ki van kapcsolva. Bekapcsolás: „kapcsold be a reggeli összefoglalót”."
        last = self.last()
        return (f"Reggeli összefoglaló: be van kapcsolva, minden nap {self.time()}-kor jön (hétfőn heti tervvel). "
                + (f"Utoljára: {last}. " if last else "Még nem futott. ")
                + "Csak akkor szól, amikor az Alfréd fut; ha később indul, délig pótolja. "
                  "Most kéred: „reggeli összefoglaló”.")

    # ---- összeállítás
    def _block(self, key, title) -> str:
        fn = self.sections.get(key)
        if not fn:
            return ""
        try:
            txt = (fn() or "").strip()
        except Exception as e:
            txt = f"(nem sikerült: {str(e)[:120]})"
        return f"— {title} —\n{txt}" if txt else ""

    def build(self, now=None) -> str:
        now = now or self.clock()
        monday = now.weekday() == 0
        head = f"☀ Jó reggelt! {now:%Y. %m. %d.}, {['hétfő', 'kedd', 'szerda', 'csütörtök', 'péntek', 'szombat', 'vasárnap'][now.weekday()]}"
        parts = [head, self._block("weather", "Időjárás"), self._block("today", "Mai nap"), self._block("people", "Emberek")]
        if monday:
            parts.append(self._block("week", "Heti terv"))
        parts += [self._block("mail", "Olvasatlan levelek"), self._block("news", "Top 5 hír"),
                  self._block("status", "Rendszer")]
        return "\n\n".join(p for p in parts if p)

    # ---- ütemezés
    def due(self, now=None) -> bool:
        now = now or self.clock()
        if not self.enabled():
            return False
        if self.last() == now.strftime("%Y-%m-%d"):
            return False
        h, m = (int(x) for x in self.time().split(":"))
        start = now.replace(hour=h, minute=m, second=0, microsecond=0)
        return now >= start and now.hour < max(CATCHUP_UNTIL, h + 1)

    def tick(self):
        """Esedékes összefoglaló szövege (és a nap lezárása), különben None. Hibára sem dob."""
        try:
            with self.lock:
                now = self.clock()
                if not self.scheduler or not self.due(now):
                    return None
                self.store.set_setting("digest.last", now.strftime("%Y-%m-%d"))
            return self.build(now)
        except Exception:
            return None
