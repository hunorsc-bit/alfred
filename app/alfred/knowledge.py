"""Tudásbázisok (W3.4, K14): offline ZIM-fájlok (Kiwix) kezelése a felületről.

- Helyük: <ALFRED_DATA>/zim. Hozzáadás: helyi fájlból vagy pendrive-ról MÁSOLÁSSAL (csak valódi ZIM: fájlfej-ellenőrzés),
  eltávolítás megerősítéssel. A kiwix-serve (GPL) KÜLÖN FOLYAMAT: ha a <ALFRED_HOME>/kiwix mappában ott van, az Alfréd
  elindítja a ZIM-mappára, csak 127.0.0.1-en.
- A tudásbázis tartalma idegen tartalom (a Rose karantén-hívással dolgozza fel).
"""
import glob
import os
import shutil
import subprocess
from . import spawn

ZIM_MAGIC = b"ZIM\x04"            # 0x044D495A kis-endian
SUGGESTED = [
    {"name": "Magyar Wikipédia (képek nélkül)", "file": "wikipedia_hu_all_nopic", "size": "≈ 2–3 GB",
     "url": "https://download.kiwix.org/zim/wikipedia/", "note": "a „wikipedia_hu_all_nopic_…zim” legújabb változata"},
    {"name": "Magyar Wikipédia – válogatás (mini)", "file": "wikipedia_hu_all_mini", "size": "≈ 0,5–1 GB",
     "url": "https://download.kiwix.org/zim/wikipedia/", "note": "kisebb, cikkek eleje"},
    {"name": "Wikiszótár (magyar)", "file": "wiktionary_hu_all", "size": "≈ 100–300 MB",
     "url": "https://download.kiwix.org/zim/wiktionary/", "note": "szótár"},
]


class KnowledgeError(Exception):
    pass


class Knowledge:
    def __init__(self, zim_dir: str, kiwix=None, kiwix_dir: str = None, popen=spawn.popen):
        self.dir, self.kiwix, self.kiwix_dir, self.popen = zim_dir, kiwix, kiwix_dir, popen
        self.proc = None
        self.dl = None                    # W3.4b: letöltő (kbdownload.Downloader), a tools köti be

    def list(self) -> list:
        out = []
        if os.path.isdir(self.dir):
            for n in sorted(os.listdir(self.dir)):
                p = os.path.join(self.dir, n)
                if n.lower().endswith(".zim") and os.path.isfile(p):
                    st = os.stat(p)
                    out.append({"name": n, "size": st.st_size, "mb": round(st.st_size / 1024 / 1024, 1)})
        return out

    @staticmethod
    def is_zim(path: str) -> bool:
        try:
            with open(path, "rb") as f:
                return f.read(4) == ZIM_MAGIC
        except OSError:
            return False

    def add(self, src: str) -> dict:
        src = os.path.expanduser(str(src or "").strip().strip("„”\"'"))
        if not os.path.isfile(src):
            raise KnowledgeError("nincs ilyen fájl (teljes útvonal kell, pl. E:\\zim\\wikipedia_hu.zim)")
        if not src.lower().endswith(".zim") or not self.is_zim(src):
            raise KnowledgeError("ez nem ZIM-fájl (Kiwix-tudásbázis)")
        os.makedirs(self.dir, exist_ok=True)
        dst = os.path.join(self.dir, os.path.basename(src))
        if os.path.exists(dst):
            raise KnowledgeError("ez a tudásbázis már megvan")
        free = shutil.disk_usage(self.dir).free
        if os.path.getsize(src) > free - 1024 ** 3:
            raise KnowledgeError("nincs elég hely a lemezen (legalább 1 GB tartalék kell)")
        tmp = dst + ".masolas"
        shutil.copyfile(src, tmp)
        os.replace(tmp, dst)
        self.restart()
        return {"name": os.path.basename(dst), "mb": round(os.path.getsize(dst) / 1024 / 1024, 1)}

    def remove(self, name: str) -> bool:
        name = os.path.basename(str(name or ""))
        p = os.path.join(self.dir, name)
        if not name.lower().endswith(".zim") or not os.path.isfile(p):
            raise KnowledgeError("nincs ilyen tudásbázis")
        self.stop()
        os.remove(p)
        self.restart()
        return True

    # ---- kiwix-serve (külön folyamat, csak 127.0.0.1)
    def server_exe(self):
        if not self.kiwix_dir:
            return None
        hits = glob.glob(os.path.join(self.kiwix_dir, "**", "kiwix-serve.exe"), recursive=True) + \
            glob.glob(os.path.join(self.kiwix_dir, "**", "kiwix-serve"), recursive=True)
        return hits[0] if hits else None

    def running(self) -> bool:
        try:
            return bool(self.kiwix and self.kiwix.available())
        except Exception:
            return False

    def start(self) -> str:
        if self.running():
            return "fut"
        exe, zims = self.server_exe(), [os.path.join(self.dir, z["name"]) for z in self.list()]
        if not exe:
            return "nincs telepítve (menu.cmd → K)"
        if not zims:
            return "nincs ZIM-fájl"
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        self.proc = self.popen([exe, "--address=127.0.0.1", "--port=8080"] + zims, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, creationflags=flags)
        if self.kiwix is not None:
            self.kiwix.books = []                     # újra felderíti a könyveket
        return "elindítva"

    def stop(self):
        if self.proc is not None:
            try:
                self.proc.terminate()
                self.proc.wait(timeout=10)
            except Exception:
                pass
            self.proc = None

    def restart(self):
        if self.proc is not None:
            self.stop()
            self.start()

    def status(self) -> dict:
        out = {"dir": self.dir, "items": self.list(), "running": self.running(), "installed": bool(self.server_exe()),
               "suggested": SUGGESTED}
        if self.dl is not None:
            out["download"] = self.dl.status()
        return out
