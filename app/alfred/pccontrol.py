"""Jarvis – PC-vezérlés 1. szint (W11, A44 első lépcső): csak alacsony kockázatú, visszafordítható műveletek.

- program megnyitása ismert névvel VAGY a Start menü parancsikonjai közül (tetszőleges parancs NEM futtatható);
- fájlkeresés a felhasználói mappákban (Asztal, Dokumentumok, Letöltések, OneDrive), a mappa megnyitása;
- fájl megnyitása CSAK dokumentum-kiterjesztéssel (futtatható/parancsfájl soha);
- hangerő, fényerő, képernyőkép a Letöltésekbe.
Telepítés, törlés, beállítás-módosítás NINCS (az a 2. szint, W10). Linuxon a Windows-műveletek „csak Windowson”.
A futó programok neve (előtérben lévő ablak) a fókuszőrhöz kell – tartalmat nem olvas.
"""
import glob
import os
import re
import subprocess
from . import spawn
import sys
import time
from datetime import datetime

APPS = {"excel": "excel", "word": "winword", "outlook": "outlook", "powerpoint": "powerpnt", "edge": "msedge", "chrome": "chrome",
        "firefox": "firefox", "jegyzettomb": "notepad", "notepad": "notepad", "szamologep": "calc", "calc": "calc",
        "fajlkezelo": "explorer", "intezo": "explorer", "explorer": "explorer", "beallitasok": "ms-settings:", "teams": "msteams:",
        "paint": "mspaint", "terminal": "wt", "feladatkezelo": "taskmgr", "naptar": "outlookcal:", "spotify": "spotify:",
        "steam": "steam://open/main", "legion space": "LegionSpace"}
DOC_EXT = (".pdf", ".docx", ".doc", ".xlsx", ".xls", ".csv", ".pptx", ".ppt", ".txt", ".md", ".odt", ".ods", ".png", ".jpg", ".jpeg",
           ".gif", ".webp", ".mp3", ".mp4", ".zip")
SKIP_DIRS = {"node_modules", ".git", "appdata", "$recycle.bin", "__pycache__", ".cache"}


def _fold(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", str(s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


class PCError(Exception):
    pass


class PC:
    def __init__(self, popen=spawn.popen, run=spawn.run, startfile=None, home=None, is_windows=None):
        self.popen, self.run = popen, run
        self.startfile = startfile or getattr(os, "startfile", None)
        self.home = home or os.path.expanduser("~")
        self.win = (sys.platform == "win32") if is_windows is None else is_windows

    def _need_win(self):
        if not self.win:
            raise PCError("ez csak Windowson érhető el")

    def roots(self) -> list:
        h = self.home
        cands = [os.path.join(h, d) for d in ("Desktop", "Asztal", "Documents", "Dokumentumok", "Downloads", "Letöltések", "OneDrive")]
        cands += glob.glob(os.path.join(h, "OneDrive*"))
        out, seen = [], set()
        for c in cands:
            if os.path.isdir(c) and os.path.realpath(c) not in seen:
                seen.add(os.path.realpath(c))
                out.append(c)
        return out or [h]

    def find(self, query: str, limit=10) -> list:
        words = [w for w in _fold(query).split() if len(w) > 1]
        if not words:
            raise PCError("mit keressek? (fájlnév-részlet)")
        hits, seen, t0 = [], 0, time.monotonic()
        for root in self.roots():
            for dp, dns, fns in os.walk(root):
                dns[:] = [d for d in dns if _fold(d) not in SKIP_DIRS and not d.startswith(".")]
                if dp[len(root):].count(os.sep) > 7:
                    dns[:] = []
                for fn in fns:
                    seen += 1
                    f = _fold(fn)
                    if all(w in f for w in words):
                        p = os.path.join(dp, fn)
                        try:
                            mt = os.path.getmtime(p)
                        except OSError:
                            mt = 0
                        hits.append((mt, p))
                if seen > 60000 or time.monotonic() - t0 > 8:
                    break
        hits.sort(reverse=True)
        return [p for _, p in hits[:limit]]

    def open_folder(self, path: str):
        self._need_win()
        path = os.path.realpath(path)
        if os.path.isfile(path):
            self.popen(["explorer", "/select,", path])
        elif os.path.isdir(path):
            self.popen(["explorer", path])
        else:
            raise PCError("nincs ilyen fájl vagy mappa")

    def open_file(self, path: str):
        self._need_win()
        path = os.path.realpath(os.path.expanduser(path))
        if not os.path.isfile(path):
            raise PCError("nincs ilyen fájl")
        if not path.lower().endswith(DOC_EXT):
            raise PCError("csak dokumentumot nyitok meg (futtatható vagy parancsfájlt nem)")
        self.startfile(path)

    def shortcuts(self) -> list:
        pd = os.environ.get("PROGRAMDATA", r"C:\ProgramData")
        ad = os.environ.get("APPDATA", os.path.join(self.home, "AppData", "Roaming"))
        out = []
        for base in (os.path.join(pd, "Microsoft", "Windows", "Start Menu", "Programs"), os.path.join(ad, "Microsoft", "Windows", "Start Menu", "Programs")):
            out += glob.glob(os.path.join(base, "**", "*.lnk"), recursive=True)
        return out

    def open_app(self, name: str) -> str:
        self._need_win()
        f = _fold(name).strip().removesuffix(" programot").removesuffix(" alkalmazast").strip()
        for suf in ("-t", "-ot", "-et", "ot", "et", "at", "t"):        # magyar tárgyrag: „Excelt”, „Spotify-t”
            if f not in APPS and f.endswith(suf) and f[:-len(suf)] in APPS:
                f = f[:-len(suf)]
        f = f.rstrip("-")
        if f in APPS:
            target = APPS[f]
            self.popen(["cmd", "/c", "start", "", target], creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            return name
        cands = [(p, _fold(os.path.splitext(os.path.basename(p))[0])) for p in self.shortcuts()]
        best = [p for p, n in cands if n == f] or [p for p, n in cands if f in n] or \
            [p for p, n in cands if all(w in n for w in f.split())]
        best = [p for p in best if "uninstall" not in _fold(p) and "eltavolit" not in _fold(p)]
        if not best:
            raise PCError(f"nem találok ilyen programot a Start menüben: {name}")
        self.startfile(sorted(best, key=len)[0])
        return os.path.splitext(os.path.basename(sorted(best, key=len)[0]))[0]

    def volume(self, action: str, level=None) -> str:
        self._need_win()
        import ctypes
        VK_UP, VK_DOWN, VK_MUTE = 0xAF, 0xAE, 0xAD
        press = lambda vk, n=1: [ (ctypes.windll.user32.keybd_event(vk, 0, 0, 0), ctypes.windll.user32.keybd_event(vk, 0, 2, 0)) for _ in range(n)]
        if action == "mute":
            press(VK_MUTE)
            return "némítás be/ki"
        if level is not None:
            lv = max(0, min(100, int(level)))
            press(VK_DOWN, 50)
            press(VK_UP, round(lv / 2))
            return f"hangerő ≈ {lv}%"
        press(VK_UP if action == "up" else VK_DOWN, 5)
        return "hangosabb" if action == "up" else "halkabb"

    def brightness(self, level: int) -> str:
        self._need_win()
        lv = max(5, min(100, int(level)))
        self.run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                  f"(Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightnessMethods).WmiSetBrightness(1,{lv})"],
                 capture_output=True, timeout=15, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return f"fényerő {lv}%"

    def screenshot(self, dst: str = "") -> str:
        """Képernyőkép a Letöltésekbe (vagy a megadott helyre – a képernyő-kérdés ideiglenes fájlja)."""
        self._need_win()
        if not dst:
            dl = os.path.join(self.home, "Downloads")
            os.makedirs(dl, exist_ok=True)
            dst = os.path.join(dl, f"Képernyőkép {datetime.now():%Y-%m-%d %H%M%S}.png")
        ps = ("Add-Type -AssemblyName System.Windows.Forms,System.Drawing;$b=[System.Windows.Forms.SystemInformation]::VirtualScreen;"
              "$bmp=New-Object System.Drawing.Bitmap $b.Width,$b.Height;$g=[System.Drawing.Graphics]::FromImage($bmp);"
              "$g.CopyFromScreen($b.Left,$b.Top,0,0,$bmp.Size);$bmp.Save($env:ALFRED_SHOT,[System.Drawing.Imaging.ImageFormat]::Png)")
        env = dict(os.environ, ALFRED_SHOT=dst)
        self.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], capture_output=True, timeout=20, env=env,
                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if not os.path.exists(dst):
            raise PCError("a képernyőkép nem készült el")
        return dst

    def foreground_title(self) -> str:
        """Az előtérben lévő ablak címe (pl. „TikTok – Google Chrome”) – csak a fókuszőr összevetéséhez, nem tároljuk."""
        if not self.win:
            return ""
        try:
            import ctypes
            u = ctypes.windll.user32
            hwnd = u.GetForegroundWindow()
            n = u.GetWindowTextLengthW(hwnd)
            buf = ctypes.create_unicode_buffer(n + 1)
            u.GetWindowTextW(hwnd, buf, n + 1)
            return buf.value[:300]
        except Exception:
            return ""

    def foreground_app(self) -> str:
        """Az előtérben lévő ablak programjának neve (pl. „chrome”) – a fókuszőrhöz; tartalmat nem olvas."""
        if not self.win:
            return ""
        try:
            import ctypes
            from ctypes import wintypes
            u, k = ctypes.windll.user32, ctypes.windll.kernel32
            hwnd = u.GetForegroundWindow()
            pid = wintypes.DWORD()
            u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            h = k.OpenProcess(0x1000, False, pid.value)          # PROCESS_QUERY_LIMITED_INFORMATION
            if not h:
                return ""
            buf = ctypes.create_unicode_buffer(520)
            size = wintypes.DWORD(520)
            ok = k.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size))
            k.CloseHandle(h)
            return os.path.splitext(os.path.basename(buf.value))[0].lower() if ok else ""
        except Exception:
            return ""


def add_tools(tb, pc: PC):
    from .tools import Tool, ToolError
    tb.pc = pc

    def guard(fn):
        def w(**kw):
            try:
                return fn(**kw)
            except PCError as e:
                raise ToolError(str(e))
            except (OSError, subprocess.SubprocessError) as e:
                raise ToolError(f"nem sikerült ({type(e).__name__})")
        return w

    def t_open(what):
        if re.search(r"[\\/]", what) or re.search(r"\.\w{2,4}$", what.strip()):
            pc.open_file(what)
            return {"text": f"Megnyitottam: {os.path.basename(what)}"}
        n = pc.open_app(what)
        return {"text": f"Elindítottam: {n}"}

    def t_find(name, open_folder=0):
        hits = pc.find(name)
        if not hits:
            return {"text": f"Nem találtam „{name}” nevű fájlt az Asztalon, a Dokumentumokban, a Letöltésekben és a OneDrive-on."}
        txt = f"{len(hits)} találat (legújabb elöl):\n" + "\n".join(f"{i}. {p}" for i, p in enumerate(hits, 1))
        if open_folder:
            try:
                pc.open_folder(hits[0])
                txt += f"\nMegnyitottam az 1. mappáját."
            except PCError as e:
                txt += f"\n(A mappát nem nyitottam meg: {e}.)"
        return {"text": txt, "files": hits}

    def t_volume(action="", level=None):
        a = _fold(action)
        act = "mute" if a.startswith(("nemit", "mute", "lenemit")) else ("up" if a.startswith(("fel", "hangos", "nov", "up")) else "down")
        return {"text": "Hang: " + pc.volume(act, level)}

    tb.add(Tool("app.open", "program megnyitása (Excel, Word, Outlook, Edge … vagy a Start menüből) vagy dokumentum megnyitása (what)",
                "write", {"what": (str, True)}, guard(t_open)))
    tb.add(Tool("file.find", "fájl keresése a felhasználói mappákban (name), open_folder=1: az első találat mappájának megnyitása",
                "read", {"name": (str, True), "open_folder": (int, False)}, guard(t_find), sensitive=True))
    tb.add(Tool("sys.volume", "hangerő: action fel/le/némít, vagy level 0–100", "write",
                {"action": (str, False), "level": (int, False)}, guard(t_volume)))
    tb.add(Tool("sys.brightness", "képernyő-fényerő (level 5–100)", "write", {"level": (int, True)},
                guard(lambda level: {"text": pc.brightness(level)})))
    tb.add(Tool("screen.shot", "képernyőkép a Letöltések mappába", "write", {},
                guard(lambda: {"text": f"Képernyőkép: {pc.screenshot()}"}), sensitive=True))
