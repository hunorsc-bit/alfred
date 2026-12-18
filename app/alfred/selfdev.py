"""M4 – ellenőrzött önfejlesztés: javaslat → folt elkülönített másolatban → teljes tesztcsomag → diff + kockázat →
jóváhagyás (csak a Gépházból) → alkalmazás visszaállítási ponttal → egy kattintással visszavonás.

M4.1  Védett fájlok: biztonság, jóváhagyó kapu, frissítő, jogosultságok, titokkeresés – ezekhez a folt soha nem nyúl.
      A meglévő teszteket a folt nem módosíthatja (új tesztfájlt adhat hozzá) – a tesztek gyengítése így kizárt.
M4.2  A folt a program másolatában készül (`<adat>/onfejlesztes/<id>/app`), a teljes tesztcsomag ott fut.
      Piros teszt → „elutasítva”, jóváhagyási kérés nem keletkezik.
M4.3  Jóváhagyás: csak a webes Gépházból, a folt sha256-ával; nincs hozzá eszköz, így hangból és Telegramról nem érhető el.
M4.4  Alkalmazás: előtte visszaállítási pont (az érintett fájlok eredeti bájtjai + sha256), a változott alapfájl esetén
      elutasítás; visszavonás után minden fájl bitre egyezik az eredetivel (ellenőrizve).
"""

import difflib
import hashlib
import json
import os
import re
import shutil
import sys
import threading
from datetime import datetime

from . import spawn

PROTECTED = (
    # biztonság és jóváhagyó kapu
    "alfred/core.py", "alfred/permissions.py", "alfred/sentinel.py", "alfred/oracle.py", "alfred/store.py", "alfred/terminal.py",
    # titkok és titkosítás
    "alfred/settings.py", "alfred/cryptobox.py", "alfred/passport.py", "alfred/secretscan.py",
    # frissítő és önfejlesztés
    "alfred/updater.py", "alfred/selfdev.py", "alfred/spawn.py", "alfred/coder.py", "alfred/modules.py",
    # webes kapu (token, olvasás mód) és Telegram zárt parancskészlet
    "alfred/web.py", "alfred/telegram.py",
)
PROTECTED_DIRS = ("_vendor/", "../", "frissito/")
ALLOWED_EXT = (".py", ".md", ".txt", ".json", ".toml", ".sql", ".css")
MAX_FILES, MAX_BYTES = 8, 200_000
RISKY_IMPORT = re.compile(r"^\s*(?:import|from)\s+(subprocess|socket|ctypes|urllib|http|ssl|shutil|winreg|multiprocessing)\b", re.M)
RISKY_CALL = re.compile(r"\b(eval|exec|os\.system|os\.remove|os\.unlink|rmtree|__import__)\s*\(")
FILE_RE = re.compile(r"^=== FÁJL: (\S+)\s*$\n(.*?)^=== VÉGE\s*$", re.M | re.S)
TEST_TIMEOUT = 30 * 60

PROMPT = """Te Steve vagy, az Alfréd saját fejlesztője. A feladathoz módosítsd a megadott fájl(oka)t.
Szabályok: csak Python stdlib; a meglévő viselkedést ne rontsd el; adj hozzá tesztet a tests/ mappába ÚJ fájlként
(test_onfejl_<rövid>.py); magyar üzenetek. A válaszod KIZÁRÓLAG fájlblokkokból áll, mindegyik a TELJES új tartalommal:
=== FÁJL: alfred/<név>.py
<teljes tartalom>
=== VÉGE
"""


class SelfDevError(Exception):
    pass


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def norm_rel(rel: str) -> str:
    r = str(rel or "").replace("\\", "/").strip()
    while r.startswith("./"):
        r = r[2:]
    return r


def check_path(rel: str, app_dir: str, allow_new_tests=True) -> str:
    """Hibaüzenet, ha a fájl nem módosítható; üres, ha igen."""
    r = norm_rel(rel)
    if not r or r.startswith("/") or ":" in r or ".." in r.split("/"):
        return f"{rel}: érvénytelen útvonal"
    if r in PROTECTED or any(r.startswith(d) for d in PROTECTED_DIRS):
        return f"{r}: védett fájl – az önfejlesztés soha nem módosítja"
    if not r.endswith(ALLOWED_EXT):
        return f"{r}: ilyen fájltípust nem módosíthat"
    if not (r.startswith("alfred/") or r.startswith("tests/")):
        return f"{r}: csak az alfred/ és a tests/ mappa módosítható"
    if r.startswith("tests/") and os.path.exists(os.path.join(app_dir, r)):
        return f"{r}: meglévő teszt nem módosítható (csak új tesztfájl adható hozzá)"
    if r.startswith("tests/") and not allow_new_tests:
        return f"{r}: tesztfájl itt nem adható hozzá"
    return ""


def parse_files(text: str) -> dict:
    out = {}
    for m in FILE_RE.finditer(str(text or "")):
        body = m.group(2)
        body = re.sub(r"^```\w*\n", "", body)
        body = re.sub(r"\n```\s*$", "\n", body)
        out[norm_rel(m.group(1))] = body if body.endswith("\n") else body + "\n"
    return out


def risk(files: dict, olds: dict) -> dict:
    reasons, score = [], 0
    added = removed = 0
    for rel, new in files.items():
        old = olds.get(rel)
        if old is None:
            reasons.append(f"új fájl: {rel}")
            score += 0 if rel.startswith("tests/") else 1
        dl = list(difflib.unified_diff((old or "").splitlines(), new.splitlines(), lineterm="", n=0))
        added += sum(1 for l in dl if l.startswith("+") and not l.startswith("+++"))
        removed += sum(1 for l in dl if l.startswith("-") and not l.startswith("---"))
        new_imp = set(RISKY_IMPORT.findall(new)) - set(RISKY_IMPORT.findall(old or ""))
        if new_imp:
            reasons.append(f"{rel}: új kockázatos import ({', '.join(sorted(new_imp))})")
            score += 3
        new_calls = set(RISKY_CALL.findall(new)) - set(RISKY_CALL.findall(old or ""))
        if new_calls:
            reasons.append(f"{rel}: új veszélyes hívás ({', '.join(sorted(new_calls))})")
            score += 3
        if rel in ("alfred/router.py", "alfred/tools.py", "alfred/roster.py", "alfred/router_w11.py"):
            reasons.append(f"{rel}: központi fájl")
            score += 2
    if removed > 40:
        reasons.append(f"sok törölt sor ({removed})")
        score += 2
    if added + removed > 300:
        reasons.append(f"nagy változás ({added}+ / {removed}−)")
        score += 1
    level = "magas" if score >= 4 else ("közepes" if score >= 2 else "alacsony")
    return {"level": level, "score": score, "reasons": reasons or ["kis, helyi változás"], "added": added, "removed": removed}


def _eol_of(b) -> str:
    return "\r\n" if b is not None and b"\r\n" in b else "\n"


def _with_eol(text: str, eol: str) -> bytes:
    t = text.replace("\r\n", "\n")
    return (t.replace("\n", "\r\n") if eol == "\r\n" else t).encode("utf-8")


class SelfDev:
    def __init__(self, store, work_dir: str, app_dir: str = None, llm_factory=None, clock=datetime.now, run=spawn.run,
                 python=None, background=True):
        self.store, self.work, self.llm_factory, self.clock, self.runp = store, work_dir, llm_factory, clock, run
        self.app_dir = os.path.abspath(app_dir or os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        exe = python or sys.executable
        cand = os.path.join(os.path.dirname(exe), "python.exe")
        self.python = cand if exe.lower().endswith("pythonw.exe") and os.path.exists(cand) else exe
        self.background = background
        self.lock = threading.Lock()
        store.db.executescript("""CREATE TABLE IF NOT EXISTS selfdev(id INTEGER PRIMARY KEY, task TEXT NOT NULL,
            status TEXT NOT NULL, files TEXT NOT NULL DEFAULT '[]', base TEXT NOT NULL DEFAULT '{}', patch_sha TEXT NOT NULL DEFAULT '',
            diff TEXT NOT NULL DEFAULT '', risk TEXT NOT NULL DEFAULT '{}', tests TEXT NOT NULL DEFAULT '', error TEXT NOT NULL DEFAULT '',
            created TEXT NOT NULL, updated TEXT NOT NULL);""")
        store.db.commit()

    # ------------------------------------------------------------ segédek
    def _now(self):
        return self.clock().isoformat(timespec="seconds")

    def _dir(self, pid: int) -> str:
        return os.path.join(self.work, "onfejlesztes", str(int(pid)))

    def _set(self, pid, **kw):
        kw["updated"] = self._now()
        cols = ", ".join(f"{k}=?" for k in kw)
        with self.store.db.lock:
            self.store.db.execute(f"UPDATE selfdev SET {cols} WHERE id=?", list(kw.values()) + [int(pid)])
            self.store.db.commit()

    def _audit(self, kind, detail):
        try:
            self.store.audit("selfdev." + kind, detail, "selfdev")
        except Exception:
            pass

    def get(self, pid: int) -> dict:
        r = self.store.db.execute("SELECT * FROM selfdev WHERE id=?", (int(pid),)).fetchone()
        if not r:
            raise SelfDevError("nincs ilyen folt")
        d = dict(r)
        for k in ("files", "base", "risk"):
            d[k] = json.loads(d[k] or ("[]" if k == "files" else "{}"))
        return d

    def list(self, n=20) -> list:
        out = []
        for r in self.store.db.execute("SELECT id FROM selfdev ORDER BY id DESC LIMIT ?", (int(n),)).fetchall():
            d = self.get(r["id"])
            d.pop("base", None)
            out.append(d)
        return out

    def _read(self, rel):
        p = os.path.join(self.app_dir, rel)
        if not os.path.exists(p):
            return None
        with open(p, "rb") as f:
            return f.read()

    # ------------------------------------------------------------ M4.1 + M4.2: folt készítése
    def propose(self, task: str, files: dict = None, context_files=()) -> dict:
        """files: {rel: új teljes tartalom}. Ha nincs megadva, Steve (helyi kódmodell) írja meg."""
        task = " ".join(str(task or "").split())[:1000]
        if len(task) < 5:
            raise SelfDevError("írd le, mit javítson Steve (legalább egy mondat)")
        if files is None:
            files = self._ask_steve(task, context_files)
        files = {norm_rel(k): v for k, v in (files or {}).items()}
        if not files:
            raise SelfDevError("a folt üres – Steve nem adott fájlt")
        if len(files) > MAX_FILES or sum(len(v.encode("utf-8")) for v in files.values()) > MAX_BYTES:
            raise SelfDevError(f"túl nagy folt (legfeljebb {MAX_FILES} fájl, {MAX_BYTES // 1000} kB)")
        errs = [e for e in (check_path(r, self.app_dir) for r in files) if e]
        now = self._now()
        with self.store.db.lock:
            cur = self.store.db.execute("INSERT INTO selfdev(task, status, files, created, updated) VALUES(?,?,?,?,?)",
                                        (task, "készül", json.dumps(sorted(files)), now, now))
            self.store.db.commit()
        pid = cur.lastrowid
        if errs:
            self._set(pid, status="elutasítva", error="; ".join(errs))
            self._audit("rejected", {"id": pid, "why": errs[:3]})
            return self.get(pid)
        olds, base, diff = {}, {}, []
        for rel, new in sorted(files.items()):
            ob = self._read(rel)
            olds[rel] = ob.decode("utf-8").replace("\r\n", "\n") if ob is not None else None
            base[rel] = _sha(ob) if ob is not None else None
            diff += difflib.unified_diff((olds[rel] or "").splitlines(True), new.splitlines(True),
                                         "a/" + rel if ob is not None else "/dev/null", "b/" + rel)
        payload = json.dumps(files, ensure_ascii=False, sort_keys=True).encode("utf-8")
        d = self._dir(pid)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "folt.json"), "wb") as f:
            f.write(payload)
        self._set(pid, base=json.dumps(base), patch_sha=_sha(payload), diff="".join(diff)[:200_000],
                  risk=json.dumps(risk(files, olds), ensure_ascii=False), status="tesztelés")
        self._audit("proposed", {"id": pid, "files": sorted(files), "sha": _sha(payload)[:16]})
        if self.background:
            threading.Thread(target=self._test, args=(pid,), daemon=True, name=f"selfdev-{pid}").start()
        else:
            self._test(pid)
        return self.get(pid)

    def _ask_steve(self, task, context_files) -> dict:
        llm = self.llm_factory() if self.llm_factory else None
        if llm is None:
            raise SelfDevError("a folthoz helyi kódmodell kell (menu.cmd → C: qwen2.5-coder)")
        ctx = []
        for rel in list(context_files)[:3]:
            if check_path(rel, self.app_dir):
                continue
            b = self._read(norm_rel(rel))
            if b is not None:
                ctx.append(f"=== FÁJL: {norm_rel(rel)}\n{b.decode('utf-8')[:12000]}\n=== VÉGE")
        try:
            ans = llm.chat([{"role": "system", "content": PROMPT},
                            {"role": "user", "content": task + ("\n\nA jelenlegi fájlok:\n" + "\n".join(ctx) if ctx else "")}],
                           max_tokens=4000)
        except Exception as e:
            raise SelfDevError(f"a kódmodell nem válaszolt ({type(e).__name__})")
        return parse_files(ans)

    def _copy_app(self, dst):
        def ign(d, names):
            return [n for n in names if n in ("__pycache__", "_vendor", ".git") or n.endswith((".pyc", ".db"))]
        shutil.copytree(self.app_dir, dst, ignore=ign)

    def _test(self, pid):
        """A teljes tesztcsomag a folttal ellátott másolatban. Piros → elutasítva (nincs jóváhagyási kérés)."""
        d = self._dir(pid)
        dst = os.path.join(d, "app")
        try:
            if os.path.exists(dst):
                shutil.rmtree(dst)
            self._copy_app(dst)
            with open(os.path.join(d, "folt.json"), "rb") as f:
                files = json.loads(f.read().decode("utf-8"))
            for rel, body in files.items():
                p = os.path.join(dst, rel)
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, "wb") as f:
                    f.write(_with_eol(body, _eol_of(self._read(rel))))   # az eredeti sorvég marad
            env = {k: v for k, v in os.environ.items() if not k.startswith(("ALFRED_", "OLLAMA"))}
            vend = os.path.join(self.app_dir, "_vendor")
            env["PYTHONPATH"] = vend if os.path.isdir(vend) else ""
            env["ALFRED_DATA"] = os.path.join(d, "adat")
            env["ALFRED_HOME"] = os.path.join(d, "home")
            r = self.runp([self.python, "-m", "unittest", "discover", "-s", "tests", "-t", "."], cwd=dst, env=env,
                          capture_output=True, text=True, timeout=TEST_TIMEOUT)
            out = ((r.stdout or "") + (r.stderr or ""))
            tail = "\n".join(out.strip().splitlines()[-40:])
            green = r.returncode == 0 and re.search(r"^OK\b", out, re.M) is not None
            self._set(pid, tests=tail[-8000:], status="jóváhagyásra vár" if green else "elutasítva",
                      error="" if green else "piros teszt – a folt nem kerül jóváhagyásra")
            self._audit("tested", {"id": pid, "green": bool(green)})
        except Exception as e:
            self._set(pid, status="elutasítva", error=f"a tesztfuttatás nem sikerült: {type(e).__name__}: {str(e)[:200]}")
        finally:
            shutil.rmtree(dst, ignore_errors=True)

    # ------------------------------------------------------------ M4.3 jóváhagyás + M4.4 alkalmazás
    def apply(self, pid: int, patch_sha: str, channel: str = "web") -> dict:
        """Csak a Gépházból (web): a jóváhagyás maga az alkalmazás, a folt sha256-ával megerősítve."""
        if channel != "web":
            raise SelfDevError("önfejlesztés csak a Gépházból hagyható jóvá – hangból és Telegramról soha")
        with self.lock:
            p = self.get(pid)
            if p["status"] != "jóváhagyásra vár":
                raise SelfDevError(f"ez a folt nem hagyható jóvá (állapot: {p['status']})")
            if not patch_sha or patch_sha != p["patch_sha"]:
                raise SelfDevError("a folt azonosítója (sha256) nem egyezik – töltsd újra az oldalt")
            d = self._dir(pid)
            with open(os.path.join(d, "folt.json"), "rb") as f:
                raw = f.read()
            if _sha(raw) != p["patch_sha"]:
                raise SelfDevError("a folt fájlja megváltozott a tesztelés óta – nem alkalmazom")
            files = json.loads(raw.decode("utf-8"))
            for rel in files:                                   # a védett lista az alkalmazáskor is él
                e = check_path(rel, self.app_dir)
                if e:
                    raise SelfDevError(e)
            for rel, want in p["base"].items():                 # az alap azóta nem változhatott
                cur = self._read(rel)
                if (cur is None) != (want is None) or (cur is not None and _sha(cur) != want):
                    raise SelfDevError(f"{rel} megváltozott a folt készítése óta – készíts új foltot")
            rp = os.path.join(d, "visszaallitas")
            os.makedirs(rp, exist_ok=True)
            manifest = {}
            for rel in files:
                cur = self._read(rel)
                manifest[rel] = _sha(cur) if cur is not None else None
                if cur is not None:
                    dst = os.path.join(rp, rel)
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    with open(dst, "wb") as f:
                        f.write(cur)
            with open(os.path.join(rp, "manifest.json"), "w", encoding="utf-8") as f:
                json.dump(manifest, f, indent=1)
            done = []
            try:
                for rel, body in files.items():
                    tgt = os.path.join(self.app_dir, rel)
                    os.makedirs(os.path.dirname(tgt), exist_ok=True)
                    tmp = tgt + ".onfejl.tmp"
                    with open(tmp, "wb") as f:
                        f.write(_with_eol(body, _eol_of(self._read(rel))))
                    os.replace(tmp, tgt)
                    done.append(rel)
            except Exception as e:
                self._restore(rp, manifest)
                raise SelfDevError(f"az alkalmazás megszakadt, visszaállítva: {e}")
            self._set(pid, status="alkalmazva")
            self._audit("applied", {"id": pid, "files": done, "sha": p["patch_sha"][:16]})
            return {"id": pid, "applied": done, "restart": True,
                    "text": "Alkalmazva. Újraindítás után él; a Gépházból egy kattintással visszavonható."}

    def _restore(self, rp, manifest) -> list:
        bad = []
        for rel, sha in manifest.items():
            tgt = os.path.join(self.app_dir, rel)
            if sha is None:
                if os.path.exists(tgt):
                    os.remove(tgt)
                continue
            with open(os.path.join(rp, rel), "rb") as f:
                b = f.read()
            tmp = tgt + ".vissza.tmp"
            with open(tmp, "wb") as f:
                f.write(b)
            os.replace(tmp, tgt)
            cur = self._read(rel)
            if cur is None or _sha(cur) != sha:
                bad.append(rel)
        return bad

    def undo(self, pid: int, channel: str = "web") -> dict:
        if channel != "web":
            raise SelfDevError("a visszavonás a Gépházból indul")
        with self.lock:
            p = self.get(pid)
            if p["status"] != "alkalmazva":
                raise SelfDevError(f"csak alkalmazott folt vonható vissza (állapot: {p['status']})")
            rp = os.path.join(self._dir(pid), "visszaallitas")
            with open(os.path.join(rp, "manifest.json"), encoding="utf-8") as f:
                manifest = json.load(f)
            bad = self._restore(rp, manifest)
            if bad:
                self._audit("undo_failed", {"id": pid, "files": bad})
                raise SelfDevError("a visszaállítás után nem egyezik: " + ", ".join(bad))
            self._set(pid, status="visszavonva")
            self._audit("undone", {"id": pid, "files": sorted(manifest)})
            return {"id": pid, "restored": sorted(manifest), "bit_exact": True,
                    "text": "Visszavonva – a fájlok bitre egyeznek az eredetivel. Újraindítás után él."}

    def reject(self, pid: int) -> dict:
        p = self.get(pid)
        if p["status"] not in ("jóváhagyásra vár", "tesztelés"):
            raise SelfDevError(f"ez a folt már le van zárva ({p['status']})")
        self._set(pid, status="elvetve")
        self._audit("dismissed", {"id": pid})
        return {"id": pid, "status": "elvetve"}
