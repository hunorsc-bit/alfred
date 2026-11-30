"""Platform-réteg (W1.1): a Windows-specifikus hívások egy interfész mögött.

PosixPort: Linux (itt fut a teszt), WinPort: Windows (ctypes; a Legion Go-n a `--winport-teszt` ellenőrzi).
A mag csak ezt az interfészt használja, így Linuxon helyettesítővel tesztelhető.
"""
import os
import sys
import time



# QUERY_USER_NOTIFICATION_STATE (shellapi.h) – win-2.04: a korábbi leképezés eggyel el volt csúszva, és a normál asztali
# állapotot (5 = QUNS_ACCEPTS_NOTIFICATIONS) „prezentációnak” vette: a Power Manager ezért kiürítette és letiltotta a modellt.
QUNS = {
    1: "normal",        # QUNS_NOT_PRESENT – a felhasználó nincs jelen / zárolt képernyő
    2: "fullscreen",    # QUNS_BUSY – teljes képernyős alkalmazás
    3: "game",          # QUNS_RUNNING_D3D_FULL_SCREEN – teljes képernyős Direct3D (játék)
    4: "presentation",  # QUNS_PRESENTATION_MODE
    5: "normal",        # QUNS_ACCEPTS_NOTIFICATIONS – normál asztal
    6: "normal",        # QUNS_QUIET_TIME – az első bejelentkezés utáni csendes idő
    7: "normal",        # QUNS_APP – áruházas (UWP) alkalmazás fut
}


def quns_state(value: int) -> str:
    return QUNS.get(value, "unknown")

class Port:
    name = "?"

    def protect(self, data: bytes) -> bytes:
        raise NotImplementedError

    def unprotect(self, blob: bytes) -> bytes:
        raise NotImplementedError

    def power(self) -> dict:
        """{"ac": True|False|None, "battery_pct": int|None}"""
        return {"ac": None, "battery_pct": None}

    def memory(self):
        """{"total": bájt, "available": bájt} vagy None"""
        return None

    def user_state(self) -> str:
        """normal | busy | fullscreen | game | presentation | unknown  (a „ne zavarj” és a játék-mód alapja)"""
        return "unknown"

    def retry(self, fn, tries: int = 6, delay: float = 0.15):
        """Fájlművelet újrapróbálása (Windowson a víruskereső/indexelő rövid időre zárolhatja a fájlt)."""
        last = None
        for i in range(tries):
            try:
                return fn()
            except PermissionError as e:
                last = e
                time.sleep(delay * (i + 1))
        raise last

    def selftest(self) -> list:
        out = []
        blob = self.protect(b"alfred-teszt")
        out.append(("titokvédelem (" + self.name + ")", self.unprotect(blob) == b"alfred-teszt" and (self.name == "posix" or blob != b"alfred-teszt")))
        p = self.power()
        out.append(("energiaállapot", isinstance(p, dict) and "ac" in p))
        mem = self.memory()
        out.append(("memória-lekérdezés", mem is None or (mem["total"] > 0 and 0 <= mem["available"] <= mem["total"])))
        out.append(("felhasználói állapot", self.user_state() in ("normal", "busy", "fullscreen", "game", "presentation", "unknown")))
        return out


class PosixPort(Port):
    name = "posix"

    def protect(self, data: bytes) -> bytes:
        return bytes(data)            # Linuxon a védelem a 0600 fájl-jogosultság (lásd settings.Secrets)

    def unprotect(self, blob: bytes) -> bytes:
        return bytes(blob)

    def memory(self):
        try:
            with open("/proc/meminfo") as f:
                kv = {l.split(":")[0]: int(l.split()[1]) * 1024 for l in f if ":" in l}
            return {"total": kv["MemTotal"], "available": kv.get("MemAvailable", kv.get("MemFree", 0))}
        except (OSError, KeyError, ValueError):
            return None

    def power(self) -> dict:
        base = "/sys/class/power_supply"
        try:
            ac, pct = None, None
            for d in sorted(os.listdir(base)):
                t = open(os.path.join(base, d, "type")).read().strip()
                if t == "Mains":
                    ac = open(os.path.join(base, d, "online")).read().strip() == "1"
                elif t == "Battery":
                    pct = int(open(os.path.join(base, d, "capacity")).read().strip())
            return {"ac": ac, "battery_pct": pct}
        except (OSError, ValueError):
            return {"ac": None, "battery_pct": None}


class WinPort(Port):
    name = "windows"

    def __init__(self):
        import ctypes
        from ctypes import wintypes
        self.ct, self.wt = ctypes, wintypes

    # ---- DPAPI (felhasználói szintű, rendszergazda nélkül)
    def _blob(self, data: bytes):
        ct = self.ct

        class DATA_BLOB(ct.Structure):
            _fields_ = [("cbData", self.wt.DWORD), ("pbData", ct.POINTER(ct.c_char))]
        buf = ct.create_string_buffer(data, len(data))
        b = DATA_BLOB(len(data), ct.cast(buf, ct.POINTER(ct.c_char)))
        return DATA_BLOB, b, buf

    def _crypt(self, data: bytes, protect: bool) -> bytes:
        ct = self.ct
        cls, inb, keep = self._blob(data)
        out = cls()
        fn = ct.windll.crypt32.CryptProtectData if protect else ct.windll.crypt32.CryptUnprotectData
        if protect:
            ok = fn(ct.byref(inb), None, None, None, None, 0, ct.byref(out))
        else:
            ok = fn(ct.byref(inb), None, None, None, None, 0, ct.byref(out))
        if not ok:
            raise OSError("DPAPI hiba")
        try:
            return ct.string_at(out.pbData, out.cbData)
        finally:
            ct.windll.kernel32.LocalFree(out.pbData)

    def protect(self, data: bytes) -> bytes:
        return self._crypt(data, True)

    def unprotect(self, blob: bytes) -> bytes:
        return self._crypt(blob, False)

    def power(self) -> dict:
        ct = self.ct

        class SPS(ct.Structure):
            _fields_ = [("ACLineStatus", ct.c_ubyte), ("BatteryFlag", ct.c_ubyte), ("BatteryLifePercent", ct.c_ubyte),
                        ("SystemStatusFlag", ct.c_ubyte), ("BatteryLifeTime", ct.c_ulong), ("BatteryFullLifeTime", ct.c_ulong)]
        s = SPS()
        if not ct.windll.kernel32.GetSystemPowerStatus(ct.byref(s)):
            return {"ac": None, "battery_pct": None}
        ac = {0: False, 1: True}.get(s.ACLineStatus)
        pct = s.BatteryLifePercent if s.BatteryLifePercent <= 100 else None
        return {"ac": ac, "battery_pct": pct}

    def memory(self):
        ct = self.ct

        class MEMSTATUS(ct.Structure):
            _fields_ = [("dwLength", ct.c_ulong), ("dwMemoryLoad", ct.c_ulong), ("ullTotalPhys", ct.c_ulonglong),
                        ("ullAvailPhys", ct.c_ulonglong), ("ullTotalPageFile", ct.c_ulonglong),
                        ("ullAvailPageFile", ct.c_ulonglong), ("ullTotalVirtual", ct.c_ulonglong),
                        ("ullAvailVirtual", ct.c_ulonglong), ("ullAvailExtendedVirtual", ct.c_ulonglong)]
        m = MEMSTATUS()
        m.dwLength = ct.sizeof(MEMSTATUS)
        if not ct.windll.kernel32.GlobalMemoryStatusEx(ct.byref(m)):
            return None
        return {"total": m.ullTotalPhys, "available": m.ullAvailPhys}

    def user_state(self) -> str:
        try:
            st = self.ct.c_int(0)
            if self.ct.windll.shell32.SHQueryUserNotificationState(self.ct.byref(st)) != 0:
                return "unknown"
            return quns_state(st.value)
        except Exception:
            return "unknown"


_PORT = None


def get_port() -> Port:
    global _PORT
    if _PORT is None:
        _PORT = WinPort() if sys.platform == "win32" else PosixPort()
    return _PORT


def set_port(p: Port) -> None:       # teszteléshez
    global _PORT
    _PORT = p


def selftest_report() -> str:
    p = get_port()
    lines = [f"winport önteszt ({p.name})"]
    bad = 0
    try:
        for name, ok in p.selftest():
            lines.append(("  ✓ " if ok else "  ✗ ") + name)
            bad += 0 if ok else 1
    except Exception as e:
        lines.append(f"  ✗ kivétel: {e}")
        bad += 1
    info = p.power()
    lines.append(f"  energia: hálózaton={info['ac']} akku={info['battery_pct']}% | felhasználói állapot: {p.user_state()}")
    lines.append("  eredmény: " + ("rendben" if not bad else f"{bad} hiba"))
    return "\n".join(lines)
