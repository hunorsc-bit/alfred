"""BANNER: rendszer- és modellfelügyelet + elszabadult generálás (végtelen ciklus) detektálása."""

import os
import time

GIB = 1024 ** 3
TEMP_WARN, TEMP_CRIT = 85.0, 95.0
MEM_WARN, MEM_CRIT = 1.0 * GIB, 0.4 * GIB


class LoopGuard:
    """Generálás közbeni őr: időkorlát, hosszkorlát, ismétlődő minta, üres kimenet-áradat."""

    def __init__(self, max_seconds=240.0, max_chars=16000, rep_times=5, min_unit=6,
                 max_unit=80, clock=time.monotonic):
        self.max_seconds, self.max_chars = max_seconds, max_chars
        self.rep_times, self.min_unit, self.max_unit = rep_times, min_unit, max_unit
        self.clock = clock
        self.t0 = clock()
        self.buf = ""
        self.total = 0

    def feed(self, tok: str):
        """None, ha minden rendben; különben a leállítás oka."""
        self.total += len(tok)
        self.buf = (self.buf + tok)[-1200:]
        if self.clock() - self.t0 > self.max_seconds:
            return f"időkorlát ({int(self.max_seconds)} mp) túllépve"
        if self.total > self.max_chars:
            return f"túl hosszú kimenet ({self.max_chars} karakter)"
        tail = self.buf[-40:]
        if len(tail) >= 40 and not tail.strip():
            return "üres (szóköz/sortörés) kimenet áradata"
        for unit in range(self.min_unit, self.max_unit + 1):
            need = unit * self.rep_times
            if len(self.buf) < need:
                break
            seg = self.buf[-need:]
            if seg == seg[:unit] * self.rep_times and seg[:unit].strip():
                return f"ismétlődő minta (végtelen ciklus): „{seg[:unit].strip()[:30]}”"
        return None


class SysMon:
    def __init__(self, llm=None, root: str = "/", load=None):
        self.llm, self.root = llm, root
        self._load = load or (lambda: os.getloadavg())

    def cpu_temp(self):
        base = os.path.join(self.root, "sys/class/thermal")
        best = None
        try:
            zones = sorted(d for d in os.listdir(base) if d.startswith("thermal_zone"))
        except OSError:
            return None
        for z in zones:
            try:
                with open(os.path.join(base, z, "temp")) as f:
                    t = int(f.read().strip()) / 1000.0
                with open(os.path.join(base, z, "type")) as f:
                    typ = f.read().strip()
            except (OSError, ValueError):
                continue
            if "pkg" in typ or "cpu" in typ.lower() or "core" in typ.lower():
                return t
            best = t if best is None else max(best, t)
        return best

    def mem(self):
        # win-2.02: ha megadott (teszt-)gyökérben van meminfo, azt használja Windowson is
        if not os.path.exists(os.path.join(self.root, "proc/meminfo")) or (os.name == "nt" and self.root in ("/", "\\")):
            try:
                from . import winport
                return winport.get_port().memory()
            except Exception:
                return None
        try:
            with open(os.path.join(self.root, "proc/meminfo")) as f:
                kv = {l.split(":")[0]: int(l.split()[1]) * 1024 for l in f if ":" in l}
            return {"total": kv["MemTotal"], "available": kv.get("MemAvailable", kv.get("MemFree", 0))}
        except (OSError, KeyError, ValueError):
            return None

    def models(self):
        fn = getattr(self.llm, "running_models", None)
        try:
            return fn() if fn else None
        except Exception:
            return None

    def snapshot(self) -> dict:
        try:
            load = self._load()[0]
        except OSError:
            load = None
        return {"temp": self.cpu_temp(), "mem": self.mem(), "load": load, "models": self.models()}

    @staticmethod
    def level(snap: dict) -> tuple:
        """-> (ok|warn|critical, [okok])"""
        lvl, why = "ok", []
        t = snap.get("temp")
        if t is not None:
            if t >= TEMP_CRIT:
                lvl = "critical"; why.append(f"CPU {t:.0f} °C (kritikus)")
            elif t >= TEMP_WARN:
                lvl = "warn"; why.append(f"CPU {t:.0f} °C (magas)")
        m = snap.get("mem")
        if m:
            if m["available"] < MEM_CRIT:
                lvl = "critical"; why.append(f"szabad memória {m['available'] / GIB:.1f} GB (kritikus)")
            elif m["available"] < MEM_WARN and lvl != "critical":
                lvl = "warn"; why.append(f"szabad memória {m['available'] / GIB:.1f} GB (kevés)")
        return lvl, why

    def text(self, snap: dict = None) -> str:
        s = snap or self.snapshot()
        lines = []
        lines.append("CPU-hőmérséklet: " + (f"{s['temp']:.0f} °C" if s["temp"] is not None else "nem olvasható"))
        m = s["mem"]
        if m:
            lines.append(f"Memória: {(m['total'] - m['available']) / GIB:.1f} / {m['total'] / GIB:.1f} GB használt")
        if s["load"] is not None:
            lines.append(f"Terhelés (1 perc): {s['load']:.2f}")
        ms = s["models"]
        if ms is None:
            lines.append("Modell: az Ollama nem érhető el")
        elif not ms:
            lines.append("Modell: nincs betöltve (üresjáratban nem foglal memóriát)")
        else:
            for x in ms:
                size = x.get("size", 0) / GIB
                vram = x.get("size_vram", 0) / GIB
                where = f"VRAM {vram:.1f} GB" if vram > 0 else "CPU/RAM (nincs VRAM-foglalás)"
                lines.append(f"Modell: {x.get('name', '?')} – {size:.1f} GB, {where}")
        lvl, why = self.level(s)
        lines.append({"ok": "Állapot: rendben", "warn": "Állapot: ⚠ " + "; ".join(why),
                      "critical": "Állapot: ✗ " + "; ".join(why)}[lvl])
        return "\n".join(lines)
