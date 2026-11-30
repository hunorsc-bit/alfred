"""Event Bus: az ügynökök közötti (és a felület felé menő) események. Nem ügynök, infrastruktúra."""

import threading
from collections import deque
from datetime import datetime


class EventBus:
    def __init__(self, keep: int = 500, clock=datetime.now):
        self._seq = 0                      # W1.4: növekvő azonosító (Last-Event-ID pótláshoz)
        self._subs = []
        self._log = deque(maxlen=keep)
        self._lock = threading.Lock()
        self.clock = clock

    def subscribe(self, fn, prefix: str = ""):
        """fn(event) hívódik minden olyan eseményre, aminek a témája prefix-szel kezdődik."""
        with self._lock:
            self._subs.append((prefix, fn))

    def publish(self, topic: str, **data) -> dict:
        with self._lock:
            self._seq += 1
            ev = {"id": self._seq, "topic": topic, "ts": self.clock().strftime("%H:%M:%S"), "data": data}
            self._log.append(ev)
            subs = list(self._subs)
        for prefix, fn in subs:
            if topic.startswith(prefix):
                try:
                    fn(ev)
                except Exception:      # egy hibás feliratkozó ne vigye el a rendszert
                    pass
        return ev

    def recent(self, n: int = 20, prefix: str = "") -> list:
        with self._lock:
            return [e for e in self._log if e["topic"].startswith(prefix)][-n:]

    @property
    def last_id(self) -> int:
        return self._seq

    def since(self, last_id: int, prefix: str = "") -> tuple:
        """-> (események, teljes) – a last_id utáni események; teljes=False, ha a gyűrűpufferből már kicsúsztak
        (a kliensnek ilyenkor teljes állapotot kell kérnie)."""
        with self._lock:
            items = list(self._log)
            oldest = items[0]["id"] if items else self._seq + 1
        complete = last_id + 1 >= oldest
        return [e for e in items if e["id"] > last_id and e["topic"].startswith(prefix)], complete
