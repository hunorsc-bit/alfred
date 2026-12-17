"""W12 „megjött apu”: alvó indulás és ébresztés élő töltőképernyővel.

- startup.mode = light (alap): bejelentkezéskor csak a mag fut (felület, emlékeztetők, értesítések). NEM indul: modell,
  Kiwix, szinkron, hírek, Telegram, telefonos elérés.
- Ébresztés („megjött apu” a chatben, a tálcán, az AirPods gombjával vagy ébresztőszóval): fázisonként elindul minden,
  és a fázisok állapota élőben látszik (/api/wake/status → Töltőképernyő). Egy fázis hibája nem állítja meg a többit.
- A hangos köszöntés + napi beszámoló a végén: a felületen (böngésző) vagy hangmódban a fülhallgatóban.
"""
import os
import re
import shutil
import subprocess
from . import spawn
import threading
import time
from datetime import date, datetime

PHASES = [("rendszer", "Rendszer"), ("ugynokok", "Ügynökök"), ("eszkozok", "Képességek / eszközök"), ("memoria", "Memória"),
          ("modell", "Helyi modell"), ("tudas", "Tudásbázisok"), ("szinkron", "Szinkron és hírek"),
          ("kapcsolat", "Telegram és telefon"), ("koszontes", "Köszöntés és napi beszámoló")]


LOCKED = {"rendszer", "eszkozok", "memoria", "modell", "koszontes"}


def _fold(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", str(s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def _lev(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def is_wake_phrase(text: str) -> bool:
    """„Megjött apu.”, „megjottapu”, „megjöttem” – a whisper elírásaira is tűrő (≤ 2 betű eltérés)."""
    f = re.sub(r"[^a-z]", "", _fold(text))
    if not f or len(f) > 40:
        return False
    if "megjottapu" in f or f in ("megjottem", "megjottapa", "megjottem apu"):
        return True
    return len(f) <= 14 and _lev(f, "megjottapu") <= 2


_GREET = ("he", "hey", "hej", "hello", "hallo", "szia", "figyelj", "figyu", "ok", "oke")


def call_command(text: str, word: str = "Alfréd"):
    """Ébresztőszó a mondat elején: „Alfréd, mi van a naptáramban?” -> (True, "mi van a naptáramban?").
    Elírástűrő (whisper: „Alfred”, „Alfrédi”; ≤1 betű eltérés), előtte legfeljebb 2 köszönőszó („Hé, Alfréd”).
    Ha nem ezzel kezdődik a mondat: (False, "") – a többi beszédet eldobjuk."""
    text = str(text or "")
    w = re.sub(r"[^a-z]", "", _fold(word)) or "alfred"
    toks = list(re.finditer(r"[^\W\d_]+", text))
    for i, m in enumerate(toks[:3]):
        tok = re.sub(r"[^a-z]", "", _fold(m.group(0)))
        if tok == w or (len(w) >= 5 and (_lev(tok, w) <= 1 or (tok.startswith(w) and len(tok) - len(w) <= 2))):
            return True, text[m.end():].lstrip(" ,.!?:;–-").strip()
        if tok not in _GREET or i == 2:
            break
    return False, ""


def zim_age(name: str, today: date) -> tuple:
    """„wikipedia_hu_all_nopic_2026-10.zim” -> (\"2026-10\", hónapok, címke)"""
    m = re.search(r"_(\d{4})-(\d{2})\.zim$", name)
    if not m:
        return "", None, "ismeretlen dátum"
    y, mo = int(m.group(1)), int(m.group(2))
    months = (today.year - y) * 12 + today.month - mo
    lab = "friss" if months <= 3 else ("rendben" if months <= 9 else "régi – frissítés javasolt (Tudásbázisok)")
    return f"{y}-{mo:02d}", months, lab


class Wake:
    def __init__(self, app, run=spawn.run, sleep=time.sleep):
        self.app, self.runp, self.sleep = app, run, sleep
        self.state = "asleep"
        self.phases = [{"id": i, "title": t, "status": "wait", "detail": "", "lines": [], "ms": 0} for i, t in PHASES]
        self.source, self.started, self.finished, self.speech = "", None, None, ""
        self.lock = threading.Lock()
        self.thread = None

    @property
    def a(self):
        return self.app.alfred

    def light(self) -> bool:
        st = getattr(self.a, "settings", None)
        try:
            return st is not None and st.get("startup.mode") == "light"
        except Exception:
            return False

    def _opt(self, key, default=""):
        st = getattr(self.a, "settings", None)
        try:
            return st.get(key) if st is not None else default
        except Exception:
            return default

    def _flag(self, key, default=True):
        st = getattr(self.a, "settings", None)
        try:
            return st.flag(key) if st is not None else default
        except Exception:
            return default

    def awake(self) -> bool:
        return self.state == "awake" or not self.light()

    def status(self) -> dict:
        return {"state": self.state, "source": self.source, "phases": self.phases, "speech": self.speech if self.state == "awake" else "",
                "started": self.started, "finished": self.finished, "light": self.light(),
                "open": self._opt("wake.open", "kiosk"), "greet": self._flag("wake.greet")}

    def start(self, source="chat", block=False) -> str:
        with self.lock:
            if self.state == "waking":
                return "Már indul – nézd a töltőképernyőt."
            self.state, self.source = "waking", source
            self.started, self.finished = datetime.now().strftime("%H:%M:%S"), None
            self.phases = [{"id": i, "title": t, "status": "wait", "detail": "", "lines": [], "ms": 0} for i, t in PHASES]
        self.a.store.audit("wake_start", {"source": source}, "user")
        if source in ("voice", "tálca") and self._opt("wake.open", "kiosk") != "none":
            self.app.open_request = "boot"          # a tálca megnyitja az ablakot a töltőképernyőn
        self.thread = threading.Thread(target=self._run, daemon=True, name="alfred-wake")
        self.thread.start()
        if block:
            self.thread.join(timeout=300)
        return "Megjöttél! Indítom a teljes rendszert – a töltőképernyőn követheted."

    def _run(self):
        lk = getattr(self.app, "lock", None)
        for ph in self.phases:
            ph["status"] = "run"
            t0 = time.monotonic()
            held = False
            try:
                if lk is not None and ph["id"] in LOCKED:      # modell/adatbázis: a chattel és a hanggal soha nem egyszerre
                    held = lk.acquire(timeout=120)
                    if not held:
                        raise TimeoutError("az Alfréd 2 percig foglalt volt")
                st, detail, lines = getattr(self, "_p_" + ph["id"])()
            except Exception as e:
                st, detail, lines = "fail", f"hiba: {type(e).__name__}: {str(e)[:120]}", []
            finally:
                if held:
                    lk.release()
            ph.update(status=st, detail=detail, lines=lines[:40], ms=int((time.monotonic() - t0) * 1000))
            self._push(ph)
        self.state, self.finished = "awake", datetime.now().strftime("%H:%M:%S")
        self._push({"id": "kesz", "status": "ok"})
        vm = getattr(self.app, "voicemode", None)
        if vm is not None and self.source == "voice" and self.speech and self._flag("wake.greet"):
            vm.say(self.speech)

    def _push(self, ph):
        try:
            self.app.push({"topic": "wake.phase", "ts": "", "data": {"id": ph["id"], "status": ph["status"]}})
        except Exception:
            pass

    # ---------------------------------------------------------------- fázisok: (állapot, részlet, sorok)
    def _p_rendszer(self):
        from . import __build__, __version__
        st = self.a.store
        lines = [f"Alfréd {__version__} ({__build__})"]
        try:
            lines.append(f"adatbázis: séma {st.db.execute('PRAGMA user_version').fetchone()[0]}, "
                         f"{st.db.execute('PRAGMA page_count').fetchone()[0] * st.db.execute('PRAGMA page_size').fetchone()[0] // 1024 // 1024} MB")
        except Exception:
            pass
        sm = getattr(self.a, "sysmon", None)
        if sm is not None:
            try:
                snap = sm.snapshot()
                if snap.get("mem"):
                    lines.append(f"RAM: {snap['mem']['available'] / 1024 ** 3:.1f} GB szabad / {snap['mem']['total'] / 1024 ** 3:.1f} GB")
                if snap.get("temp"):
                    lines.append(f"hőmérséklet: {snap['temp']} °C")
            except Exception:
                pass
        try:
            from .terminal import data_dir
            du = shutil.disk_usage(data_dir())
            lines.append(f"lemez: {du.free / 1024 ** 3:.0f} GB szabad")
        except Exception:
            pass
        pm = getattr(self.a, "power", None)
        if pm is not None:
            try:
                p = pm.policy()
                lines.append(f"energia: {p['reason']}")
            except Exception:
                pass
        return "ok", lines[0], lines

    def _p_ugynokok(self):
        from .roster import ROSTER
        act = [a for a in ROSTER if a.active]
        return "ok", f"{len(act)} aktív, {len(ROSTER) - len(act)} alvó", [f"{a.team} – {a.func}: {len(a.tools)} eszköz" for a in act]

    def _p_eszkozok(self):
        tb = self.a.toolbox
        risks = {}
        conf = 0
        for t in tb.tools.values():
            risks[t.risk] = risks.get(t.risk, 0) + 1
            conf += bool(getattr(t, "confirm", False))
        from .templates import TEMPLATES
        from .commands import CATALOG
        lines = [f"olvasó: {risks.get('read', 0)}, író: {risks.get('write', 0)}, külső: {risks.get('external', 0)}, pusztító: {risks.get('destructive', 0)}",
                 f"előnézettel + jóváhagyással: {conf}", f"Parancstár: {len(CATALOG)} mondat, {len(TEMPLATES)} feladatminta"]
        return "ok", f"{len(tb.tools)} eszköz", lines

    def _p_memoria(self):
        tb, st = self.a.toolbox, self.a.store
        lines = []
        mem = getattr(tb, "memory", None)
        if mem is not None:
            c = mem.counts()
            lines.append(f"Rólam: {c.get('rolam', 0)} · ügynökök: {c.get('agent', 0)} · döntések: {c.get('decision', 0)} · jóváhagyásra vár: {c.get('pending', 0)}")
        try:
            lines.append(f"jegyzetek: {len(st.list_notes(10000))} · nyitott teendő: {len(st.list_tasks(active_only=True))}")
        except Exception:
            pass
        pr = getattr(tb, "procurement", None)
        if pr is not None:
            try:
                lines.append(f"beszerzés: {len(pr.suppliers())} beszállító, {len(pr.orders('nyitott'))} nyitott rendelés")
            except Exception:
                pass
        return "ok", lines[0] if lines else "", lines

    def _p_modell(self):
        llm = self.a.llm
        if llm is None:
            return "warn", "nincs modell beállítva", []
        try:
            up = llm.available()
        except Exception:
            up = False
        if not up:
            # alvó indulásnál az Ollama nem indul a Windows-szal: az ébresztés indítja el
            exe = shutil.which("ollama") or next((p for p in (os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Ollama", "ollama.exe"),)
                                                  if os.path.exists(p)), None)
            if not exe:
                return "fail", "az Ollama nincs telepítve (menu 1)", []
            try:
                subprocess.Popen([exe, "serve"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "DETACHED_PROCESS", 0))
            except OSError as e:
                return "fail", f"az Ollama nem indult ({type(e).__name__})", []
            for _ in range(30):
                self.sleep(1)
                try:
                    if llm.available():
                        up = True
                        break
                except Exception:
                    pass
            if not up:
                return "fail", "az Ollama 30 mp alatt sem indult el", []
        t0 = time.monotonic()
        try:
            llm.chat([{"role": "user", "content": "Válaszolj egy szóval: kész"}], max_tokens=4)
        except Exception as e:
            return "warn", f"betöltés sikertelen ({type(e).__name__})", []
        ms = int((time.monotonic() - t0) * 1000)
        return "ok", f"{getattr(llm, 'model', '?')} betöltve ({ms / 1000:.1f} mp)", [f"modell: {getattr(llm, 'model', '?')}", f"első válasz: {ms} ms"]

    def _p_tudas(self):
        tb = self.a.toolbox
        kn = getattr(tb, "knowledge", None)
        lines = []
        st = "ok"
        if kn is None:
            return "warn", "nincs tudásbázis-kezelő", []
        r = kn.start() if not getattr(self.a, "safe_mode", False) else "biztonságos mód"
        lines.append(f"Kiwix: {r}")
        items = kn.list()
        today = date.today()
        old = 0
        for z in items:
            ym, months, lab = zim_age(z["name"], today)
            old += bool(months is not None and months > 9)
            lines.append(f"{z['name']} – {z['mb']:,.0f} MB".replace(",", " ") + (f" – {ym}, {months} hónapos: {lab}" if ym else ""))
        if not items:
            st = "warn"
            lines.append("még nincs tudásbázis (Tudásbázisok → Kijelöltek letöltése)")
        if "nincs telepítve" in r:
            st = "warn"
        nb = getattr(tb, "notebooks", None)
        if nb is not None:
            try:
                lines.append(f"forrásfüzetek: {len(nb.list())}")
            except Exception:
                pass
        return st if not old else "warn", f"{len(items)} tudásbázis" + (f", {old} régi" if old else ""), lines

    def _p_szinkron(self):
        tb, lines, st = self.a.toolbox, [], "ok"
        ig = getattr(tb, "integrations", None)
        if ig is not None:
            self.app._last_integ = time.monotonic()            # a 15 perces szinkron ne induljon el mellette még egyszer
            res = {}
            th = threading.Thread(target=lambda: res.setdefault("r", ig.sync_all()), daemon=True)
            th.start()
            th.join(timeout=45)
            on = [s for s in ig.status() if s["enabled"]]
            if not on:
                lines.append("nincs bekötött levél/naptár/feladatkezelő (Gépház → Integrációk)")
            for s in on:
                lines.append(f"{s['label']}: {s['last_status'] or ('kész' if s['last_ok'] else '?')}")
                if not s["last_ok"]:
                    st = "warn"
            if th.is_alive():
                lines.append("a szinkron még fut a háttérben")
        news = getattr(tb, "news", None)
        if news is not None:
            try:
                if hasattr(news, "refresh"):
                    threading.Thread(target=news.refresh, daemon=True).start()
                    lines.append("hírek frissítése elindult")
            except Exception:
                pass
        w = getattr(self.a, "world", None)
        if w is not None and hasattr(w, "refresh"):
            threading.Thread(target=w.refresh, daemon=True).start()
        return st, lines[0] if lines else "", lines

    def _p_kapcsolat(self):
        lines, st = [], "ok"
        tg = self.app.telegram() if hasattr(self.app, "telegram") else None
        if tg is not None:
            try:
                tg.start()
                lines.append(f"Telegram: {'fut' if tg.active() else 'nincs bekapcsolva (Gépház → Telegram)'}")
            except Exception as e:
                lines.append(f"Telegram: hiba ({type(e).__name__})")
                st = "warn"
        else:
            lines.append("Telegram: nincs beállítva")
        exe = shutil.which("tailscale") or next((p for p in (r"C:\Program Files\Tailscale\tailscale.exe",) if os.path.exists(p)), None)
        if not exe:
            lines.append("telefon: a Tailscale nincs telepítve (menu 1)")
            st = "warn"
        else:
            port = getattr(self.app, "port", None) or 8787
            try:
                r = self.runp([exe, "serve", "--bg", str(port)], capture_output=True, timeout=25,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                out = (r.stdout or b"").decode("utf-8", "replace") + (r.stderr or b"").decode("utf-8", "replace")
                if r.returncode == 0:
                    m = re.search(r"https://([\w.-]+\.ts\.net)\S*", out)
                    names = [m.group(1)] if m else []
                    try:
                        from .phone import tailscale_info
                        info, _ = tailscale_info(run=lambda a, **k: self.runp(a, **dict(k, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))), exe=exe)
                        names += (info or {}).get("names") or []
                    except Exception:
                        pass
                    ok = hasattr(self.app, "enable_phone") and self.app.enable_phone(names)
                    lines.append("telefon: " + (m.group(0) if m else "Tailscale Serve fut"))
                    lines.append("telefon PIN: a gépen látszik (tálca → Telefon: cím és PIN, vagy itt lent)" if ok
                                 else "telefon: a gép Tailscale-neve nem derült ki (menu 5 kézzel)")
                    if not ok:
                        st = "warn"
                else:
                    lines.append("telefon: a Tailscale Serve nem indult (menu 5 kézzel)")
                    st = "warn"
            except Exception as e:
                lines.append(f"telefon: hiba ({type(e).__name__})")
                st = "warn"
        return st, lines[0] if lines else "", lines

    def _p_koszontes(self):
        ins = getattr(self.a.toolbox, "insights", None)
        st = getattr(self.a, "settings", None)
        addr = ""
        if st is not None:
            try:
                addr = st.get("user.address") or st.get("user.name")
            except Exception:
                pass
        bad = [p["title"] for p in self.phases if p["id"] != "koszontes" and p["status"] in ("warn", "fail")]
        greet = f"Szia{(' ' + addr) if addr else ''}, itthon vagy! " + (
            "Minden rendszer fut." if not bad else f"A rendszer elindult; figyelmet kér: {', '.join(bad)}.")
        if ins is None:
            self.speech = greet
            return "ok", greet, [greet]
        r = ins.daily(addr)
        body = r["speech"].split("!", 1)[-1].strip() if "!" in r["speech"][:40] else r["speech"]
        self.speech = (greet + " " + body)[:1400]
        return "ok", greet, [l for t, ls in r["sections"] for l in [t + ":"] + ["  " + x for x in ls]][:30]
