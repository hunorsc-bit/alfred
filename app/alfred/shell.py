"""Windows-héj (W4.1): a tálca (alfred-tray.ps1) és a mag kapcsolata.

- A tálca a helyi API-t kérdezi (GET /api/shell/poll, tokennel, csak 127.0.0.1-ről): állapot + az új Windows-értesítések.
- A Postaláda „windows” csatornájának meghajtója ez a sor: a Notifier ide tesz, a tálca innen viszi el.
  Ha a tálca 90 mp-e nem jelentkezett, a meghajtó hibát ad, így a kimenő sor újrapróbál, majd elévül (nem vész el:
  a Postaládában minden megvan).
- Külső csatornára (így Windows-értesítésre) sem megy teljes tartalom: a Notifier.external_text már rövidít,
  érzékeny értesítésnél csak „Új értesítés az Alfrédban.” (A13/A20).
"""
import threading
import time

ABSENT_AFTER = 90          # mp: ennyi csend után a tálcát nem futónak tekintjük
MAX_QUEUE = 20


class ShellAbsent(Exception):
    pass


class ShellQueue:
    def __init__(self, monotonic=time.monotonic):
        self.mono = monotonic
        self.q = []
        self.last_poll = None
        self.lock = threading.Lock()

    def connected(self) -> bool:
        return self.last_poll is not None and self.mono() - self.last_poll < ABSENT_AFTER

    def push(self, text: str):
        """A Notifier „windows” meghajtója."""
        if not self.connected():
            raise ShellAbsent("a tálca nem fut")
        with self.lock:
            self.q.append(" ".join(str(text).split())[:200])
            del self.q[:-MAX_QUEUE]

    def pop(self) -> list:
        with self.lock:
            self.last_poll = self.mono()
            out, self.q = self.q, []
        return out


def state_for_tray(alfred) -> dict:
    """Rövid állapot a tálcaikonhoz (tartalom nélkül)."""
    st = "kész"
    if getattr(alfred, "closed", False):
        st = "leállt"
    elif getattr(alfred, "pending", None):
        st = "jóváhagyásra vár"
    elif getattr(alfred, "busy", False):
        st = "dolgozik"
    unread = 0
    nt = getattr(alfred, "notifier", None)
    if nt is not None:
        try:
            unread = nt.unread_count()
        except Exception:
            unread = 0
    level = "ok"
    sm = getattr(alfred, "sysmon", None)
    if sm is not None:
        try:
            level = sm.level(sm.snapshot())[0]
        except Exception:
            level = "ok"
    return {"state": st, "unread": unread, "level": level}
