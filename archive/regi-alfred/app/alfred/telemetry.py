"""2.6: élő mérőszámok a HUD-nézethez.

Csak olvas: /proc, /sys, a lemez használata. Nem ír, nem hív hálózatot, nem indít folyamatot.
A mintákat kis gyűrűpufferben őrzi, így a HUD görbéi újratöltés után is megvannak.
"""

import os
import shutil
import threading
import time
from collections import deque

GIB = 1024 ** 3


class Telemetry:
    def __init__(self, sysmon=None, root: str = "/", disk_path: str = None, maxlen: int = 90,
                 clock=time.time, interval: float = 3.0):
        self.sysmon, self.root, self.clock = sysmon, root, clock
        self.disk_path = disk_path or os.path.expanduser("~")
        self.interval = interval
        self.hist = deque(maxlen=maxlen)
        self._prev = None
        self._stop = threading.Event()
        self._thread = None
        self._lock = threading.Lock()
        self.started = clock()

    # ---- nyers olvasók (mind hibatűrő: ha nincs /proc vagy /sys, None)
    def _read(self, rel: str):
        try:
            with open(os.path.join(self.root, rel)) as f:
                return f.read()
        except OSError:
            return None

    def _cpu_times(self):
        txt = self._read("proc/stat")
        if not txt:
            return None
        for line in txt.splitlines():
            if line.startswith("cpu "):
                try:
                    v = [int(x) for x in line.split()[1:]]
                except ValueError:
                    return None
                idle = v[3] + (v[4] if len(v) > 4 else 0)        # idle + iowait
                return idle, sum(v[:8]) if len(v) >= 8 else sum(v)
        return None

    def _cpu_percent(self):
        cur = self._cpu_times()
        prev, self._prev = self._prev, cur
        if not cur or not prev:
            return None
        di, dt = cur[0] - prev[0], cur[1] - prev[1]
        if dt <= 0:
            return None
        return round(max(0.0, min(100.0, (1 - di / dt) * 100)), 1)

    def _mem(self):
        txt = self._read("proc/meminfo")
        if not txt:
            return None
        try:
            kv = {l.split(":")[0]: int(l.split()[1]) * 1024 for l in txt.splitlines() if ":" in l}
            total = kv["MemTotal"]
            avail = kv.get("MemAvailable", kv.get("MemFree", 0))
        except (KeyError, ValueError, IndexError):
            return None
        return {"total_gb": round(total / GIB, 1), "used_gb": round((total - avail) / GIB, 1),
                "pct": round((total - avail) / total * 100, 1) if total else None}

    def _temp(self):
        sm = self.sysmon
        if sm is None:
            return None
        try:
            t = sm.cpu_temp()
        except Exception:
            return None
        return None if t is None else round(t, 1)

    def _load(self):
        txt = self._read("proc/loadavg")
        try:
            return float(txt.split()[0]) if txt else os.getloadavg()[0]
        except (OSError, ValueError, IndexError):
            return None

    def _uptime(self):
        txt = self._read("proc/uptime")
        try:
            return int(float(txt.split()[0])) if txt else None
        except (ValueError, IndexError):
            return None

    def _disk(self):
        try:
            u = shutil.disk_usage(self.disk_path)
        except OSError:
            return None
        return {"pct": round(u.used / u.total * 100, 1) if u.total else None,
                "free_gb": round(u.free / GIB, 1), "total_gb": round(u.total / GIB, 1)}

    # ---- mintavétel
    def sample(self) -> dict:
        mem = self._mem()
        s = {"t": round(self.clock(), 1), "cpu": self._cpu_percent(), "temp": self._temp(),
             "ram": mem["pct"] if mem else None, "load": self._load()}
        with self._lock:
            self.hist.append(s)
        return s

    def snapshot(self) -> dict:
        """Aktuális értékek + görbék. A „most” mindig friss (a mintavétel szála nélkül is működik)."""
        mem = self._mem()
        with self._lock:
            hist = list(self.hist)
        last = hist[-1] if hist else {}
        cores = os.cpu_count() or 1
        load = self._load()
        now = {"cpu": last.get("cpu"), "temp": self._temp(), "mem": mem, "load": load, "cores": cores,
               "load_pct": round(min(100.0, load / cores * 100), 1) if load is not None else None,
               "uptime_s": self._uptime(), "disk": self._disk(),
               "server_s": int(self.clock() - self.started)}
        series = {k: [h.get(k) for h in hist] for k in ("cpu", "temp", "ram", "load")}
        return {"now": now, "series": series, "interval": self.interval, "n": len(hist)}

    # ---- háttérszál
    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self.sample()                                  # az első mintával a CPU-különbség alapja is megvan

        def loop():
            while not self._stop.wait(self.interval):
                try:
                    self.sample()
                except Exception:
                    pass

        self._thread = threading.Thread(target=loop, daemon=True, name="telemetry")
        self._thread.start()

    def stop(self):
        self._stop.set()
