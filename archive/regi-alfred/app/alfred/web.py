"""Böngészős felület (PWA): chat, jóváhagyó gombok, HUD-események, állapotsor, vészleállító.

Csak standard könyvtár. Alapból csak a gépről (127.0.0.1) érhető el; telefonról a Tailscale-en át
(`tailscale serve`, vagy --host <tailscale-ip>). Védelem: titkos token (süti), Host-fejléc ellenőrzés
(DNS-rebinding ellen), Origin-ellenőrzés a POST-oknál. A jóváhagyás itt is csak felhasználói bemenet.
"""

import hmac
import http.server
import json
import os
import queue
import re
import secrets
import socket
import threading
import time
import urllib.parse

from . import __version__
from .dashboard import Dashboard
from .webui import INDEX_HTML, MANIFEST, SERVICE_WORKER, ICON_SVG, OFFLINE_HTML

COOKIE = "alfred_t"
MAX_BODY = 20_000


def load_token(directory: str) -> str:
    os.makedirs(directory, exist_ok=True)
    path = os.path.join(directory, "web.token")
    if not os.path.exists(path):
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(secrets.token_urlsafe(24))
    with open(path) as f:
        return f.read().strip()


class WebApp:
    """Az Alfred köré épített, szálbiztos kiszolgáló-állapot."""

    def __init__(self, alfred, token: str, allowed_hosts=()):
        self.alfred, self.token = alfred, token
        self.pin_lock = threading.Lock()
        self.pin, self.pin_fails = None, 0      # rövid belépő PIN (csak --telefon módban); 5 hiba után zárol
        self.allowed_hosts = {"127.0.0.1", "localhost", "[::1]"} | set(allowed_hosts)
        self.lock = threading.RLock()          # az Alfred hívásai egyszerre csak egy szálról
        self.clients = []                      # SSE-kliensek sorai
        self.clients_lock = threading.Lock()
        self.stop = threading.Event()
        self.on_exit = None
        from .shell import ShellQueue
        self.shell = ShellQueue()                  # W4.1: tálca – Windows-értesítések sora (csak háttér módban bekötve)
        self.dash = Dashboard(alfred)
        from .tiles import TileHub
        self.tilehub = TileHub(self, settings=lambda: getattr(alfred, "settings", None))   # 7.0-A: csempe-keret
        from .telemetry import Telemetry
        self.tele = Telemetry(getattr(alfred, "sysmon", None), disk_path=getattr(alfred, "data", None) or os.path.expanduser("~"))
        from .wake import Wake
        from .headset import Headset, VoiceMode
        self.wake = Wake(self)                     # W12: alvó indulás + „megjött apu”
        self.voicemode = VoiceMode(self, Headset(getattr(getattr(alfred, "toolbox", None), "voice", None)))
        self.open_request = ""                     # W12: a tálca nyissa meg ezt a nézetet (ébresztés után)
        self.port = None
        alfred.web_lock = self.lock                # a Telegram-hangjegyzet átírása is ezt a zárat használja
        if alfred.bus:
            alfred.bus.subscribe(self._on_event)

    # ---- események a böngésző felé
    def _on_event(self, ev: dict):
        self.push(ev)

    def push(self, ev: dict):
        with self.clients_lock:
            for q in list(self.clients):
                try:
                    q.put_nowait(ev)
                except queue.Full:
                    pass

    def add_client(self):
        q = queue.Queue(maxsize=200)
        with self.clients_lock:
            self.clients.append(q)
        return q

    def remove_client(self, q):
        with self.clients_lock:
            if q in self.clients:
                self.clients.remove(q)

    def tick(self, banner: bool):
        """Banner (30 mp-enként, zár nélkül – generálás közben is tudjon leállítani) + emlékeztetők."""
        if banner:
            self.alfred.banner_tick()
        self._sort_tick()
        self._flow_tick()
        if self.wake.awake():                      # W12: alvó módban nincs szinkron (a „megjött apu” indítja)
            self._integ_tick()
            self._w13_tick()
        try:
            self.voicemode.tick()
        except Exception:
            pass
        self._maint_tick()
        self._report_tick()
        self._focus_tick()
        if self.lock.acquire(blocking=False):          # foglalt Alfrédnél a következő körben jön
            try:
                msgs = self.alfred.poll_reminders()
            finally:
                self.lock.release()
            for m in msgs:
                self.push({"topic": "reminder.fired", "ts": "", "data": {"text": m}})
                nt = getattr(self.alfred, "notifier", None)
                if nt:
                    try:
                        nt.notify("important", "chronos", m[:200], dedupe_key="rem:" + m[:60], ttl_min=720)
                    except Exception:
                        pass
        st = getattr(self.alfred, "settings", None)
        if st and getattr(self.alfred, "world", None) is not None and self.wake.awake():
            try:
                if st.flag("world.auto") and time.time() - getattr(self, "world_last", 0) > 1800:
                    pm = getattr(self.alfred, "power", None)
                    if not pm or pm.policy()["background_ok"]:        # játék/alacsony akku alatt nincs háttér-lekérdezés
                        self.world_last = time.time()
                        threading.Thread(target=self.alfred.world.refresh, daemon=True).start()
            except Exception:
                pass
        nt = getattr(self.alfred, "notifier", None)
        if nt:
            try:
                nt.flush()
            except Exception:
                pass
        pm = getattr(self.alfred, "power", None)
        if pm:
            try:
                pm.apply()
            except Exception:
                pass

    def _sort_tick(self):
        """W3B.7 (A18): önműködő fájlrendezés 10 percenként, csak jóváhagyott szabályokkal, csak ha az Alfréd szabad."""
        import time as _t
        fs = getattr(getattr(self.alfred, "toolbox", None), "filesort", None)
        if fs is None or _t.monotonic() - getattr(self, "_last_sort", 0) < 600:
            return
        self._last_sort = _t.monotonic()
        if self.alfred.read_only() or not self.lock.acquire(blocking=False):
            return
        try:
            fs.auto_run()
        except Exception:
            pass
        finally:
            self.lock.release()

    def _focus_tick(self):
        """W11: fókuszőr – percenként egyszer, csak ha be van kapcsolva és fókuszblokk fut."""
        import time as _t
        if _t.monotonic() - getattr(self, "_last_focus", 0) < 60:
            return
        self._last_focus = _t.monotonic()
        st = getattr(self.alfred, "settings", None)
        if st is None:
            return
        try:
            from .focus import check
            if not hasattr(self, "_focus_seen"):
                self._focus_seen = set()
            check(self.alfred.toolbox, st.get, getattr(self.alfred, "notifier", None), self.alfred.clock(), self._focus_seen)
        except Exception:
            pass

    def _report_tick(self):
        """W11: napi beszámoló a beállított időpontban (report.daily_at) – a Postaládába; magától nem szólal meg."""
        st = getattr(self.alfred, "settings", None)
        ins = getattr(getattr(self.alfred, "toolbox", None), "insights", None)
        if st is None or ins is None:
            return
        try:
            at = st.get("report.daily_at")
        except Exception:
            return
        now = self.alfred.clock()
        if not at or now.strftime("%H:%M") < at or self.alfred.store.get_setting("report.daily_last", "") == now.date().isoformat():
            return
        self.alfred.store.set_setting("report.daily_last", now.date().isoformat())
        try:
            r = ins.daily(st.get("user.address") or st.get("user.name"))
            nt = getattr(self.alfred, "notifier", None)
            if nt is not None:
                nt.notify("normal", "alfred", "A napi beszámoló kész – Főoldal: Felolvasás", r["text"][:4000], dedupe_key="daily:" + now.date().isoformat())
        except Exception:
            pass

    def _maint_tick(self):
        """W8: napi karbantartás (megtartás + PRAGMA optimize; vasárnap VACUUM), csak ha az Alfréd szabad."""
        import time as _t
        if _t.monotonic() - getattr(self, "_last_maint", _t.monotonic() - 86400 + 600) < 86400:
            return                                             # az első futás az indulás után ~10 perccel
        if self.alfred.read_only() or not self.lock.acquire(blocking=False):
            return
        try:
            self._last_maint = _t.monotonic()
            from . import maintenance
            now = self.alfred.clock()
            maintenance.run(self.alfred.store, now, vacuum=now.weekday() == 6)
        except Exception:
            pass
        finally:
            self.lock.release()

    def _integ_tick(self):
        """W5.9: a bekötött naptárak/feladatkezelők szinkronja 15 percenként, külön szálon (a felületet nem fogja)."""
        import time as _t
        ig = getattr(getattr(self.alfred, "toolbox", None), "integrations", None)
        if ig is None or _t.monotonic() - getattr(self, "_last_integ", -10_000) < 900 or self.alfred.read_only():
            return
        self._last_integ = _t.monotonic()
        if getattr(self, "_integ_busy", False):
            return

        def run():
            self._integ_busy = True
            try:
                ig.sync_all()
            except Exception:
                pass
            finally:
                self._integ_busy = False
        threading.Thread(target=run, daemon=True).start()

    def w13_info(self) -> dict:
        from .roster import ROSTER
        tb = self.alfred.toolbox
        kb, fg, sc = getattr(tb, "kbase", None), getattr(tb, "forge", None), getattr(tb, "scout", None)
        emb = getattr(kb, "embedder", None) if kb else None
        sget = getattr(self.alfred, "_sget", lambda k: "")
        with self.lock:
            cols = kb.collections() if kb else []
            jobs = fg.jobs() if fg else []
            watches = sc.watches() if sc else []
        keep = ("name", "agent", "folder", "docs", "chunks", "embedded")
        return {"collections": [{k: c.get(k) for k in keep} for c in cols],
                "agents": [{"id": a.id, "team": a.team, "func": a.func} for a in ROSTER if a.active and a.tools],
                "jobs": [{k: j.get(k) for k in ("name", "tool", "sched_text", "enabled", "next_run", "last_run", "last_ok")} for j in jobs],
                "watches": [{k: w.get(k) for k in ("url", "label", "checked", "changed", "errors")} for w in watches],
                "status": {"ocr": bool(getattr(getattr(tb, "ocr", None), "available", lambda: False)()),
                           "embed": False if emb is None else (None if emb._ok is None else bool(emb._ok)),
                           "embed_model": getattr(emb, "model", "") or (sget("kb.embed_model") or "bge-m3"),
                           "edge": bool(sc.edge()) if sc else False, "forge": sget("forge.enabled") != "0"}}

    def w13_action(self, what: str, body: dict):
        """-> (http-kód, válasz). A felhasználó kattintása; minden lépés naplózva. Törlés innen nincs (csak a beszélgetésben, jóváhagyással)."""
        from .kbase import KBError
        from .forge import ForgeError
        from .scout import ScoutError
        tb, st = self.alfred.toolbox, self.alfred.store
        try:
            if what == "assign":
                with self.lock:
                    r = tb.kbase.assign(str(body.get("collection") or ""), str(body.get("agent") or ""))
                from .roster import BY_ID
                return 200, {"text": f"„{r['name']}” felelőse: {BY_ID[r['agent']].team}."}
            if what == "forge":
                act, name = str(body.get("action") or ""), str(body.get("name") or "")
                with self.lock:
                    if act == "pause":
                        tb.forge.set_enabled(name, False)
                        return 200, {"text": f"Szünetel: {name}"}
                    if act == "resume":
                        j = tb.forge.set_enabled(name, True)
                        return 200, {"text": f"Folytatva: {name}, következő futás: {j['next_run'][:16].replace('T', ' ')}"}
                    if act == "run":
                        r = tb.forge.run(name)
                        return 200, {"text": f"„{name}” lefutott{'' if r['ok'] else ' – HIBÁVAL'}. Az eredmény: „ütemezett futások”."}
                return 400, {"error": "ismeretlen művelet"}
            if what == "scout/stop":
                if body.get("confirm") is not True:
                    return 400, {"error": "megerősítés kell"}
                with self.lock:
                    ok = tb.scout.unwatch(str(body.get("url") or ""))
                st.audit("scout.unwatch", {"url": str(body.get("url") or "")[:200]}, "user")
                return 200, {"text": "Leállítva a figyelés." if ok else "Ezt az oldalt nem figyeltem."}
        except (KBError, ForgeError, ScoutError, KeyError) as e:
            return 400, {"error": str(e)}
        return 404, {"error": "ismeretlen"}

    # ---- 5.0: távfrissítés (Gépház → Frissítés és mentés)
    def invoices_info(self, status: str = "vár") -> dict:
        """6.0 (G2): számlasor a felülethez (helyben; a felület csak a saját gépről / párosított eszközről érhető el)."""
        dk = getattr(self.alfred.toolbox, "invoices", None)
        if dk is None:
            return {"available": False}
        from .invoice60 import LABELS, REVIEW_BELOW, STATUS
        sg = getattr(self.alfred, "_sget", lambda k: "")
        st = status if status in STATUS else "vár"
        return {"available": True, "status": st, "items": dk.queue(st, 60), "counts": dk.counts(), "labels": LABELS,
                "review_below": REVIEW_BELOW, "watch_dir": sg("invoice.watch_dir") or "", "mail_folder": sg("invoice.mail_folder") or ""}

    def invoices_action(self, what: str, body: dict):
        dk = getattr(self.alfred.toolbox, "invoices", None)
        if dk is None:
            return 404, {"error": "a számlasor nem érhető el"}
        from .invoice60 import InvoiceError
        from .finance import FinanceError
        try:
            if what == "field":
                return 200, {"item": dk.set_field(int(body.get("id") or 0), str(body.get("field") or ""), str(body.get("value") or ""))}
            if what == "approve":
                if body.get("confirm") is not True:
                    return 400, {"error": "a jóváhagyáshoz megerősítés kell"}
                r = dk.approve(int(body.get("id") or 0))
                return 200, {"ok": True, "invoice_id": r["invoice_id"], "text": f"Jóváhagyva, nyilvántartásban: #{r['invoice_id']}."}
            if what == "reject":
                dk.reject(int(body.get("id") or 0), str(body.get("note") or ""))
                return 200, {"ok": True, "text": "Elutasítva."}
            if what == "scan":
                a, b = dk.scan_folder(), dk.scan_mail()
                return 200, {"ok": True, "new": a["new"] + b["new"], "errors": (a["errors"] + b["errors"])[:5],
                             "text": f"Új számla: {a['new'] + b['new']}."}
        except (InvoiceError, FinanceError, ValueError) as e:
            return 400, {"error": str(e)}
        return 404, {"error": "ismeretlen"}

    def research_info(self, job: int = 0) -> dict:
        """6.0 (G4): kutatások – lista, vagy egy kutatás teljes állapota (források, lépések, jelentés)."""
        rs = getattr(self.alfred.toolbox, "research", None)
        if rs is None:
            return {"available": False}
        from .research60 import ResearchError, MAX_ROUNDS, MAX_SOURCES

        def pub(j, full=False):
            d = {"id": j["id"], "query": j["query"], "status": j["status"], "round": j["round"], "created": j["created"],
                 "sources": len(j["pool"]), "waiting": sum(1 for s in j["steps"] if s["status"] == "vár")}
            if full:
                d.update(opts={k: j["opts"].get(k) for k in ("web", "oracle", "urls", "blocked")}, steps=j["steps"],
                         pool=[{"title": s["title"], "url": s.get("url", ""), "origin": s.get("origin", ""),
                                "injection": s.get("injection", ""), "snippet": " ".join(str(s.get("text", "")).split())[:240]}
                               for s in j["pool"]],
                         report={k: v for k, v in (j["report"] or {}).items() if k != "markdown"} or None)
            return d
        try:
            if job:
                return {"available": True, "job": pub(rs.job(job), True), "max_rounds": MAX_ROUNDS, "max_sources": MAX_SOURCES}
        except ResearchError as e:
            return {"available": True, "error": str(e)}
        svc = rs._oracle_service()
        return {"available": True, "brave": bool(rs.brave and rs.brave.ready()), "oracle": svc or "",
                "items": [pub(j) for j in rs.jobs(8)]}

    def research_action(self, what: str, body: dict):
        rs = getattr(self.alfred.toolbox, "research", None)
        if rs is None:
            return 404, {"error": "a kutatás nem érhető el"}
        from .research60 import ResearchError
        try:
            job = int(body.get("job") or 0)
            if what == "start":
                urls = [u for u in re.split(r"[\s,;]+", str(body.get("urls") or "")) if u]
                j = rs.start(str(body.get("query") or ""), urls=urls, web=bool(body.get("web", True)),
                             oracle=bool(body.get("oracle")))
                return 200, {"ok": True, "job": j["id"]}
            if what == "step":
                if body.get("confirm") is not True:
                    return 400, {"error": "a kimenő lépéshez megerősítés kell"}
                self.alfred.store.audit("research_step", {"job": job, "step": int(body.get("step") or 0)}, "user")
                r = rs.run_step(job, int(body.get("step") or 0))
                return 200, {"ok": r["step"]["status"] == "kész", "text": f"{r['step']['status']}: {r['step']['note']}"}
            if what == "skip":
                rs.skip(job, int(body.get("step") or 0))
                return 200, {"ok": True}
            if what == "more":
                rs.more(job)
                return 200, {"ok": True}
            if what == "report":
                rep = rs.report(job)
                return 200, {"ok": True, "files": [os.path.basename(p) for p in rep["files"]]}
        except (ResearchError, ValueError) as e:
            return 400, {"error": str(e)}
        return 404, {"error": "ismeretlen"}

    def merleg_info(self) -> dict:
        """6.0 (G1): Alfréd-mérleg – legutóbbi eredmény, mutatók, verziónkénti előzmény, visszaesés, napi működés."""
        mg = getattr(self.alfred.toolbox, "merleg", None)
        if mg is None:
            return {"available": False}
        from .eval60 import GROUP_NAMES
        cur = mg.latest()
        if not cur and mg.versions():                       # ennek a verziónak még nincs eredménye: a legutóbbi
            cur = mg.latest(mg.versions()[-1])
        res = {g: {k: d[k] for k in ("total", "passed", "pct") if k in d} for g, d in cur.items()}
        return {"available": True, "version": mg.version, "groups": res, "names": GROUP_NAMES,
                "metrics": mg.metrics(res) if res else {}, "history": mg.history()[-12:], "regression": mg.regression(),
                "observe": mg.observe(7), "running": bool(getattr(self, "_merleg_run", False)),
                "last_error": getattr(self, "_merleg_err", ""),
                "has_model": getattr(self.alfred, "llm", None) is not None}

    def merleg_action(self, what: str, body: dict):
        mg = getattr(self.alfred.toolbox, "merleg", None)
        if mg is None:
            return 404, {"error": "a mérleg nem érhető el"}
        if what != "run":
            return 404, {"error": "ismeretlen"}
        if getattr(self, "_merleg_run", False):
            return 409, {"error": "a mérleg már fut"}
        full = str(body.get("full") or "0") == "1"
        llm = getattr(self.alfred, "llm", None)
        if full and llm is None:
            return 400, {"error": "a modelles csoportokhoz a helyi modell kell"}
        self._merleg_run, self._merleg_err = True, ""

        def run():
            try:
                mg.run(model_groups=full, llm=llm if full else None)
            except Exception as e:
                self._merleg_err = str(e)[:200]
            finally:
                self._merleg_run = False
        threading.Thread(target=run, daemon=True).start()
        return 202, {"ok": True, "started": True, "full": full}

    def update_info(self) -> dict:
        ul = getattr(self.alfred.toolbox, "ultron", None)
        up = getattr(ul, "updater", None) if ul else None
        sec = getattr(self.alfred, "secrets", None)
        if up is None:
            return {"available": False}
        s = up.status()
        return {"available": True, "current": s["current"], "repo": s["repo"], "has_token": s["has_token"], "root": s["root"],
                "pending": s["pending"], "message": up.message(s["pending"]) if s["pending"] else "", "last_check": s["last_check"],
                "error": s["error"], "last_result": s["last_result"], "token_expires": s.get("token_expires", ""),
                "has_backup_password": bool(sec and sec.has("backup.password")), "usb": [d[:2] for d in ul.usb_targets()],
                "auto_download": getattr(self.alfred, "_sget", lambda k: "1")("update.auto_download") != "0"}

    def update_action(self, what: str, body: dict):
        """-> (http-kód, válasz). Csak a felhasználó kattintása; a telepítés megerősítéssel és jóváhagyás-fájllal indul."""
        from .settings import SettingError
        from .ultron import UltronError
        from .updater import UpdateError
        a = self.alfred
        ul = getattr(a.toolbox, "ultron", None)
        up = getattr(ul, "updater", None) if ul else None
        if up is None:
            return 404, {"error": "a távfrissítés nincs bekötve"}
        try:
            if what == "repo":
                v = a.settings.set("update.repo", str(body.get("repo") or "").strip())
                a.store.audit("update.repo", {"repo": v}, "user")
                return 200, {"text": "Repó mentve." if v else "Repó törölve."}
            if what == "token":
                tok = str(body.get("token") or "").strip()
                if not tok or len(tok) > 400 or any(c.isspace() for c in tok):
                    return 400, {"error": "érvénytelen token"}
                a.secrets.set("github.token", tok)
                a.store.audit("update.token", {"set": True}, "user")
                return 200, {"text": "Token elmentve (titkosítva, a felület többé nem mutatja)."}
            if what == "password":
                pw = str(body.get("password") or "")
                if len(pw) < 8 or len(pw) > 200:
                    return 400, {"error": "a mentési jelszó 8–200 karakter"}
                a.secrets.set("backup.password", pw)
                a.store.audit("backup.password", {"set": True}, "user")
                return 200, {"text": "Mentési jelszó elmentve. Írd fel valahova: a pendrive-mentés csak ezzel nyitható!"}
            if what == "check":
                r = ul.update_check(download=True)
                return 200, {"text": r["text"]}
            if what == "install":
                if body.get("confirm") is not True:
                    return 400, {"error": "megerősítés kell"}
                up.approve(str(body.get("version") or ""), str(body.get("sha256") or ""))
                up.launch()
                return 200, {"text": "A frissítő elindult: az Alfréd mentéssel leáll, a frissítő tesztel, cserél és újraindít. "
                                     "Ha az új verzió nem indul el, visszaáll. Pár perc múlva frissítsd az oldalt."}
            if what == "usb":
                if body.get("confirm") is not True:
                    return 400, {"error": "megerősítés kell"}
                with self.lock:
                    r = ul.usb_backup(str(body.get("drive") or ""))
                return 200, {"text": r["text"]}
        except (UpdateError, UltronError, SettingError) as e:
            return 400, {"error": str(e)}
        return 404, {"error": "ismeretlen"}

    def _w13_tick(self):
        """W13: Forge (esedékes, csak olvasó feladatok, percenként), Scout (figyelt oldalak, óránként), tudástár (figyelt mappák,
        óránként). Mind külön szálon; olvasás módban, játék/alacsony akku alatt nem fut."""
        import time as _t
        a = self.alfred
        tb = getattr(a, "toolbox", None)
        if tb is None or a.read_only():
            return
        ms = getattr(tb, "measure", None)                     # 5.0: akkunapló 10 percenként (játék és alacsony akku alatt is)
        if ms is not None:
            try:
                ms.battery_sample()
            except Exception:
                pass
        pm = getattr(a, "power", None)
        try:
            if pm and not pm.policy()["background_ok"]:
                return
        except Exception:
            pass
        sget = getattr(a, "_sget", lambda k: "")
        now = _t.monotonic()

        def bg(flag, fn):
            if getattr(self, flag, False):
                return
            setattr(self, flag, True)

            def run():
                try:
                    fn()
                except Exception:
                    pass
                finally:
                    setattr(self, flag, False)
            threading.Thread(target=run, daemon=True).start()

        wt = getattr(tb, "watch", None)                       # 9.0 (E3): a négy figyelő (Ant-Man vette át a 6.0-s számlaszkennelést)
        if wt is not None and now - getattr(self, "_last_watch", -10_000) >= 60:
            self._last_watch = now

            def _watch_due():
                before = wt.db.execute("SELECT COUNT(*) FROM inv_queue WHERE status='vár'").fetchone()[0] \
                    if getattr(tb, "invoices", None) is not None else 0
                wt.due()
                nt = getattr(a, "notifier", None)
                after = wt.db.execute("SELECT COUNT(*) FROM inv_queue WHERE status='vár'").fetchone()[0] \
                    if getattr(tb, "invoices", None) is not None else 0
                if after > before and nt is not None:           # összeg nincs benne – csak a darabszám (Telegramra sem megy)
                    nt.notify("normal", "kassza", f"{after - before} új számla vár ellenőrzésre", "Beszerzés → Számlák fül.",
                              dedupe_key=None, ttl_min=1440, channels=("windows",))
            bg("_watch_busy", _watch_due)
        mg = getattr(tb, "merleg", None)                      # 6.0 (G1): új verzió első indulásakor egyszer lefut a mérleg
        if mg is not None and not getattr(self, "_merleg_checked", False) and sget("eval.auto") != "0":
            self._merleg_checked = True
            bg("_merleg_busy", mg.auto_check)
        fg = getattr(tb, "forge", None)
        if fg is not None and sget("forge.enabled") != "0" and now - getattr(self, "_last_forge", -10_000) >= 60:
            self._last_forge = now

            def forge_run():
                if self.lock.acquire(timeout=30):             # az eszközök a mag adatbázisát olvassák: a beszélgetéssel ne fusson egyszerre
                    try:
                        fg.due()
                    finally:
                        self.lock.release()
            bg("_forge_busy", forge_run)
        sc = getattr(tb, "scout", None)
        if sc is not None and now - getattr(self, "_last_scout", -10_000) >= 3600:
            self._last_scout = now
            bg("_scout_busy", sc.check_all)
        upt = getattr(tb, "uptime", None)                     # 7.1-C6: elérhetőség-figyelés 5 percenként (offline módban nem)
        if upt is not None and upt.items and now - getattr(self, "_last_uptime", -10_000) >= 300:
            self._last_uptime = now
            bg("_uptime_busy", upt.check_all)
        kb = getattr(tb, "kbase", None)
        if kb is not None and sget("kb.watch") != "0" and now - getattr(self, "_last_kb", -10_000) >= 3600:
            self._last_kb = now
            if any(c.get("folder") for c in kb.collections()):
                bg("_kb_busy", lambda: kb.reindex(None, embed_limit=200))
        if kb is not None and now - getattr(self, "_last_kbmail", -10_000) >= 3600:   # 5.0: figyelt levélmappák (csak olvas)
            self._last_kbmail = now
            mail = getattr(tb, "mail", None)
            try:
                from .know50 import mail_folders, mail_sync
                if mail is not None and mail.configured() and mail_folders(kb):
                    bg("_kbmail_busy", lambda: mail_sync(kb, mail))
            except Exception:
                pass
        ul = getattr(tb, "ultron", None)
        if ul is not None and not hasattr(self, "_last_ultron"):
            self._last_ultron = now                           # induláskor egy percet vár: az első körök a beszélgetésé és az emlékeztetőké
        if ul is not None and now - self._last_ultron >= 60:
            self._last_ultron = now

            def ultron_run():
                if self.lock.acquire(timeout=30):
                    try:
                        ul.tick()
                    finally:
                        self.lock.release()
            bg("_ultron_busy", ultron_run)

    def _flow_tick(self):
        """W3B.12: napi indítójú láncok (csak jóváhagyás nélküliek – ezt a betöltés garantálja), percenként ellenőrizve."""
        import time as _t
        fl = getattr(getattr(self.alfred, "toolbox", None), "flows", None)
        if fl is None or _t.monotonic() - getattr(self, "_last_flow", 0) < 60:
            return
        self._last_flow = _t.monotonic()
        if self.alfred.read_only() or not self.lock.acquire(blocking=False):
            return
        try:
            for name in fl.due_daily():
                try:
                    rep, text = fl.start(self.alfred, name)
                    if rep is not None:                  # egy felhasználói „jóváhagy” szabály miatt megállna: háttérben nem vár
                        rid, self.alfred.flow_waiting, self.alfred.pending = self.alfred.flow_waiting, None, None
                        fl.stop(rid, "napi indításnál jóváhagyás kellett volna – kézzel futtasd")
                    else:
                        nt = getattr(self.alfred, "notifier", None)
                        if nt:
                            nt.notify(2, "athena", f"Lánc lefutott: {name}", text, channels=())
                except Exception:
                    pass
        finally:
            self.lock.release()

    def watcher(self):
        n = 0
        while not self.stop.wait(5):
            if self.alfred.closed:
                return
            n += 5
            try:
                self.tick(n % 30 == 0)
            except Exception:
                pass

    # ---- W2: csapat, közös memória, brief (lusta létrehozás: a tesztek és a régi indítás is működik)
    def team(self):
        a = self.alfred
        if getattr(a, "team", None) is None:
            from .roster import Team
            a.team = Team(a)
        return a.team

    def memory(self):
        a = self.alfred
        if getattr(a, "sharedmem", None) is None:
            tm = getattr(getattr(a, "toolbox", None), "memory", None)          # W11: ugyanaz a példány, mint az eszközöké
            if tm is not None:
                a.sharedmem = tm
            else:
                from .sharedmem import SharedMemory
                a.sharedmem = SharedMemory(a.store, a.clock)
        return a.sharedmem

    def world(self):
        a = self.alfred
        if getattr(a, "world", None) is None:
            from .world import World
            st = getattr(a, "settings", None)
            a.world = World(None, a.clock, allowed=(lambda: not st.flag("world.offline")) if st else None)
        return a.world

    def weather(self):
        """6.3: időjárás az Áttekintéshez (Open-Meteo; csak beállított városnál kér le)."""
        a = self.alfred
        sm = getattr(getattr(a, "toolbox", None), "storm", None)
        if getattr(a, "weather", None) is None and sm is not None:      # 7.0: Storm közös lekérője és engedélylistája
            a.weather = sm.w
            if sm.w.cache_path is None:
                from .terminal import data_dir
                sm.w.cache_path = os.path.join(data_dir(), "weather.json")
                sm.w._load()
        if getattr(a, "weather", None) is None:
            from .weather import Weather
            from .terminal import data_dir
            st = getattr(a, "settings", None)
            a.weather = Weather(city=(lambda: st.get("weather.city")) if st else (lambda: ""),
                                cache_path=os.path.join(data_dir(), "weather.json"), clock=a.clock,
                                allowed=(lambda: not st.flag("world.offline")) if st else None)
        return a.weather

    def telegram(self):
        return getattr(self.alfred, "telegram", None)

    def brief(self):
        return getattr(self.alfred.toolbox, "brief", None)

    def team_info(self) -> dict:
        t = self.team()
        mr = getattr(self.alfred, "modelroute", None)
        return {"tiles": t.tiles(), "summary": t.summary(), "handoffs": t.handoffs(12),
                "memory": self.memory().counts(), "models": mr.table() if mr else []}

    def enable_phone(self, names) -> bool:
        """4.01: a háttérben (tálcáról) futó mag is fogadja a telefont a Tailscale-neveken át – PIN-nel.
        A PIN indításonként egyszer készül, és csak a gépen látszik (tálca, Töltőképernyő)."""
        from .phone import new_pin
        names = {n.strip().lower() for n in (names or ()) if n and n.strip()}
        if not names:
            return False
        self.allowed_hosts = set(self.allowed_hosts) | names      # új halmaz: a futó kérések nem látnak félkész állapotot
        with self.pin_lock:
            if not self.pin:
                self.pin = new_pin()
        fq = sorted((n for n in names if n.endswith(".ts.net")), key=len)
        if fq and not getattr(self, "phone_url", ""):
            self.phone_url = "https://" + fq[0]
        return True

    def rotate_pin(self) -> None:
        """8.07: új PIN a telefonhoz (az Asztal „Alfréd – telefon” ikonja kéri); a rossz próbálkozások száma nullázódik."""
        from .phone import new_pin
        with self.pin_lock:
            self.pin = new_pin()
            self.pin_fails = 0

    def phone_status(self, local: bool) -> dict:
        """A PIN csak a gépről kérve kerül a válaszba (soha nem telefonra, naplóba vagy Telegramra)."""
        on = any(h.endswith(".ts.net") for h in self.allowed_hosts) or bool(self.pin)
        return {"enabled": on, "url": getattr(self, "phone_url", ""), "pin": self.pin if (local and on) else None}

    def attach_shell(self):
        """W4.1: a Postaláda „windows” csatornája a tálcán át (háttér mód, Windows)."""
        nt = getattr(self.alfred, "notifier", None)
        if nt is not None:
            nt.drivers["windows"] = self.shell.push

    def boot_info(self) -> dict:
        a = self.alfred
        ev = list(getattr(a, "boot", []) or [])
        worst = "fail" if any(e["level"] == "fail" for e in ev) else ("warn" if any(e["level"] == "warn" for e in ev) else "ok")
        return {"ready": not a.closed and worst != "fail", "level": worst, "events": ev, "version": __version__}

    def state(self) -> dict:
        a = self.alfred
        st = {"version": __version__, "busy": a.busy, "pending": bool(a.pending), "closed": a.closed,
              "pending_summary": str((a.pending or {}).get("summary") or "")[:400] if a.pending else "",
              "short": bool(getattr(a.toolbox, "style", {}).get("short"))}
        sm = a.sysmon
        if sm:
            snap = sm.snapshot()
            lvl, why = sm.level(snap)
            ms = snap["models"]
            st["banner"] = {"level": lvl, "why": why, "temp": snap["temp"],
                            "ram_free_gb": round(snap["mem"]["available"] / 1024 ** 3, 1) if snap["mem"] else None,
                            "ram_total_gb": round(snap["mem"]["total"] / 1024 ** 3, 1) if snap["mem"] else None,
                            "model": (ms[0].get("name") if ms else None) if ms is not None else "?"}
        o = getattr(a.toolbox, "oracle", None)
        if o:
            st["online"] = a._online if a._online is not None else o.status()["online"]
        return st


_DREP_LOCK = threading.Lock()


def _dreports(app):
    """A napi jelentés tárolója (egyszer jön létre, az Alfréd adatbázisában)."""
    with _DREP_LOCK:
        if getattr(app, "_drep", None) is None:
            from .dailyreport import DailyReports
            app._drep = DailyReports(app.alfred.store, getattr(app.alfred, "clock", None) or __import__("datetime").datetime.now)
        return app._drep


def make_handler(app: WebApp):
    class H(http.server.BaseHTTPRequestHandler):
        server_version = "Alfred"
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):
            pass

        # ---- segédek
        def _send(self, code, body=b"", ctype="application/json; charset=utf-8", headers=None):
            if isinstance(body, (dict, list)):
                body = json.dumps(body, ensure_ascii=False).encode()
            elif isinstance(body, str):
                body = body.encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            if "Cache-Control" not in (headers or {}):
                self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "same-origin")      # win-1.00: az iOS Safari így nem küld Origin: null-t a saját oldalról
            for k, v in (headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def _host_ok(self) -> bool:
            h = self.headers.get("Host") or ""
            host = h[:h.index("]") + 1] if h.startswith("[") else h.rsplit(":", 1)[0]
            return host in app.allowed_hosts

        def _authed(self) -> bool:
            cookie = self.headers.get("Cookie") or ""
            for part in cookie.split(";"):
                k, _, v = part.strip().partition("=")
                if k == COOKIE and hmac.compare_digest(v, app.token):
                    return True
            auth = self.headers.get("Authorization") or ""
            return auth.startswith("Bearer ") and hmac.compare_digest(auth[7:], app.token)

        def _loopback(self) -> bool:
            """Csak a gépről: loopback-kapcsolat ÉS helyi Host ÉS nincs továbbítás (a Tailscale Serve is 127.0.0.1-ről jön)."""
            if self.client_address[0] not in ("127.0.0.1", "::1", "::ffff:127.0.0.1"):
                return False
            if any(self.headers.get(h) for h in ("X-Forwarded-For", "X-Forwarded-Host", "Forwarded", "Tailscale-User-Login")):
                return False
            h = self.headers.get("Host") or ""
            host = h[:h.index("]") + 1] if h.startswith("[") else h.rsplit(":", 1)[0]
            return host in ("127.0.0.1", "localhost", "[::1]")

        def _origin_ok(self) -> bool:
            origin = self.headers.get("Origin")
            if not origin:
                return True              # nem böngészős kliens (a token így is kell)
            if origin == "null":
                return True              # win-1.00: iOS Safari; a SameSite=Strict süti, a token/PIN és a Host-ellenőrzés marad
            return urllib.parse.urlparse(origin).hostname in {h.strip("[]") for h in app.allowed_hosts}

        def _clen(self, limit: int) -> int:
            """A Content-Length ellenőrzése: nem szám, negatív vagy túl nagy -> ValueError (win-2.01).
            Negatív értéknél az rfile.read() a kapcsolat végéig várna, és lekötné a szálat."""
            raw = (self.headers.get("Content-Length") or "0").strip()
            if not raw.isdigit():
                raise ValueError("hibás Content-Length")
            n = int(raw)
            if n > limit:
                raise ValueError("túl nagy kérés")
            return n

        def _reject(self, code, body, limit=MAX_BODY):
            """Elutasítás a kérés törzsének (korlátos) beolvasása UTÁN (win-2.01). Windowson a beolvasatlan törzzsel lezárt
            kapcsolatra a rendszer RST-t küld, és a kliens a 4xx válasz helyett „kapcsolat megszakadt" hibát látna."""
            try:
                n = self._clen(limit)
                if n:
                    self.rfile.read(n)
            except (ValueError, OSError):
                self.close_connection = True
            return self._send(code, body)

        def _json_body(self):
            n = self._clen(MAX_BODY)
            return json.loads(self.rfile.read(n) or b"{}")

        # ---- GET
        def do_GET(self):
            if not self._host_ok():
                return self._send(421, {"error": "ismeretlen Host"})
            u = urllib.parse.urlparse(self.path)
            q = urllib.parse.parse_qs(u.query)
            if u.path == "/" and "t" in q:                   # belépés tokennel -> süti, majd átirányítás
                if hmac.compare_digest(q["t"][0], app.token):
                    return self._send(302, b"", headers={
                        "Location": "/", "Set-Cookie": f"{COOKIE}={app.token}; HttpOnly; SameSite=Strict; Path=/; Max-Age=31536000"})
                return self._send(403, {"error": "rossz token"})
            if u.path == "/favicon.ico" or u.path.startswith("/brand/"):    # 7.0: arculat (nyilvános, csak a brand mappa fájljai)
                from .webui import BRAND_DIR
                name = "favicon.ico" if u.path == "/favicon.ico" else u.path[len("/brand/"):]
                ctype = {"svg": "image/svg+xml", "png": "image/png", "ico": "image/x-icon"}.get(name.rsplit(".", 1)[-1])
                if not ctype or not re.fullmatch(r"[a-z0-9-]{1,60}\.(svg|png|ico)", name) or name not in os.listdir(BRAND_DIR):
                    return self._send(404, {"error": "nincs ilyen fájl"})
                with open(os.path.join(BRAND_DIR, name), "rb") as f:
                    return self._send(200, f.read(), ctype)
            if u.path.startswith("/fonts/"):                 # UI-80 F1: vendorolt OFL-betűk (nyilvános, csak a fonts mappa woff2 fájljai)
                from .ui80_tokens import FONT_DIR
                name = u.path[len("/fonts/"):]
                if not re.fullmatch(r"[a-z0-9-]{1,80}\.woff2", name) or name not in os.listdir(FONT_DIR):
                    return self._send(404, {"error": "nincs ilyen fájl"})
                with open(os.path.join(FONT_DIR, name), "rb") as f:
                    return self._send(200, f.read(), "font/woff2", headers={"Cache-Control": "public, max-age=31536000, immutable"})
            if u.path in ("/manifest.webmanifest", "/sw.js", "/icon.svg", "/offline.html"):
                body, ctype = {"/manifest.webmanifest": (MANIFEST, "application/manifest+json"),
                               "/sw.js": (SERVICE_WORKER, "text/javascript"),
                               "/offline.html": (OFFLINE_HTML, "text/html; charset=utf-8"),
                               "/icon.svg": (ICON_SVG, "image/svg+xml")}[u.path]
                return self._send(200, body, ctype)
            if not self._authed():
                if u.path == "/" and app.pin:
                    from .phone import login_page
                    return self._send(401, login_page(), "text/html; charset=utf-8")
                if u.path == "/":
                    return self._send(401, "<meta charset=utf-8><body style='font-family:sans-serif;background:#111;color:#eee;padding:2em'>"
                                           "<img src=/brand/logo-feher.svg alt='' width=96 height=96><h3>Alfréd</h3><p>Nyisd meg a terminálban kiírt linket (…/?t=…), "
                                           "vagy futtasd: <code>ebredj --web</code></p>", "text/html; charset=utf-8")
                return self._send(401, {"error": "nincs belépve"})
            if u.path == "/":
                return self._send(200, INDEX_HTML, "text/html; charset=utf-8")
            if u.path == "/api/state":
                return self._send(200, app.state())
            if u.path == "/api/events":
                return self._events()
            if u.path == "/api/overview":
                if not self._loopback():                        # W11: a bekapcsolási útvonalhoz – járt-e már telefonról
                    import time as _tm
                    if _tm.monotonic() - getattr(app, "_phone_mark", -1e9) > 3600:
                        app._phone_mark = _tm.monotonic()
                        try:
                            app.alfred.store.set_setting("phone.last_seen", app.alfred.clock().date().isoformat())
                        except Exception:
                            pass
                try:
                    # W8: ETag – a 4 mp-enkénti frissítésnél változatlan adatra 304 (nincs törzs, nincs újrarajzolás)
                    import hashlib
                    raw = json.dumps(app.dash.overview(app.state()), ensure_ascii=False).encode()
                    tag = '"' + hashlib.sha1(raw).hexdigest()[:20] + '"'
                    if self.headers.get("If-None-Match") == tag:
                        return self._send(304, b"", headers={"ETag": tag})
                    return self._send(200, raw, headers={"ETag": tag})
                except Exception as e:
                    return self._send(500, {"error": "az áttekintés nem olvasható: " + str(e)[:120]})
            if u.path == "/api/hud":
                try:
                    return self._send(200, {"t": app.tele.snapshot(), "a": app.dash.hud()})
                except Exception as e:
                    return self._send(500, {"error": "a HUD adatai nem olvashatók: " + str(e)[:120]})
            if u.path == "/api/report":
                text = app.dash.report_text((q.get("name") or [""])[0])
                if text is None:
                    return self._send(404, {"error": "nincs ilyen jelentés"})
                return self._send(200, {"text": text})
            if u.path == "/api/commands":                       # A36: gyorsparancsok ügynökönként (a Parancstárból)
                from .commands import entries
                ag = (q.get("agent") or [""])[0]
                return self._send(200, {"items": entries(ag or None)})
            if u.path == "/api/path":                          # W11: bekapcsolási útvonal (valós állapotból)
                return self._send(200, {"levels": _onboarding_path(app.alfred)})
            if u.path == "/api/agents/cfg":                    # W11: Eszköztár (kiosztás + leírás)
                return self._send(200, {"agents": app.alfred.toolbox.agentcfg.assignment(), "max": 15})
            if u.path == "/api/insights/daily":               # W11: napi beszámoló (kérésre)
                ins = app.alfred.toolbox.insights
                st = getattr(app.alfred, "settings", None)
                addr = (st.get("user.address") or st.get("user.name")) if st else ""
                r = ins.daily(addr)
                return self._send(200, {"text": r["text"], "speech": r["speech"], "sections": r["sections"],
                                        "activity": ins.activity(24)["agents"]})
            if u.path == "/api/flows/suggest":
                ins = app.alfred.toolbox.insights
                ins.scan_suggestions()
                return self._send(200, {"items": ins.suggestions()})
            if u.path == "/api/templates":                     # W11-B: előre megírt feladatminták (mezős űrlap)
                from .templates import available
                return self._send(200, {"items": available(app.alfred.toolbox)})
            if u.path == "/api/procurement":                   # W11: Hawkeye – beszerzési áttekintés (helyben)
                pr = getattr(app.alfred.toolbox, "procurement", None)
                if pr is None:
                    return self._send(404, {"error": "nincs"})
                return self._send(200, _proc_overview(pr))
            if u.path == "/api/knowledge":                       # W3.4 (K14)
                return self._send(200, app.alfred.toolbox.knowledge.status())
            if u.path == "/api/integrations":                  # W5.9: állapot + beállítás (titok SOHA nem jön vissza)
                from .integrations import MAIL_PRESETS, OUTLOOK_NOTE
                ig = app.alfred.toolbox.integrations
                return self._send(200, {"status": ig.status(), "presets": MAIL_PRESETS, "outlook": OUTLOOK_NOTE, "queue": ig.queue(10)})
            if u.path in ("/api/plan/week", "/api/plan/home", "/api/plan/cal"):      # 3.3: Főoldal, Tervező, Naptár
                from .planner import PlanError
                pl = app.alfred.toolbox.planner
                try:
                    with app.lock:
                        if u.path == "/api/plan/week":
                            return self._send(200, pl.week((q.get("day") or [""])[0]))
                        if u.path == "/api/plan/cal":
                            return self._send(200, pl.calendar((q.get("start") or [""])[0], int((q.get("days") or ["7"])[0]),
                                                              (q.get("mode") or [""])[0]))
                        return self._send(200, pl.home(app.alfred))
                except (PlanError, ValueError) as e:
                    return self._send(400, {"error": str(e)})
            if u.path == "/api/universe":                       # Univerzum 3D (ex Agy, A32): csak olvasás, valós adat
                from .universe import Universe
                st = getattr(app.alfred, "settings", None)
                last = ""
                if st is not None:
                    try:
                        last = st.get("ui.last_seen") or ""
                    except Exception:
                        last = ""
                with app.lock:
                    data = Universe(app.alfred).build(last)
                if st is not None and not app.alfred.read_only():
                    try:
                        st.set("ui.last_seen", app.alfred.clock().strftime("%Y-%m-%dT%H:%M:%S"))
                    except Exception:
                        pass
                return self._send(200, data)
            if u.path == "/api/universe/item":
                from .universe import Universe
                ref = (q.get("ref") or [""])[0][:300]
                try:
                    with app.lock:
                        return self._send(200, Universe(app.alfred).item(ref))
                except (KeyError, ValueError, StopIteration, AttributeError):
                    return self._send(404, {"error": "nincs ilyen elem"})
            if u.path == "/api/shell/poll":                     # W4.1: a tálca – csak a gépről
                if not self._loopback():
                    return self._send(403, {"error": "csak a gépről"})
                from .shell import state_for_tray
                orq, app.open_request = app.open_request, ""
                return self._send(200, dict(state_for_tray(app.alfred), toasts=app.shell.pop(), version=__version__,
                                            voice_button=app.voicemode._flag("voice.button", True) and (not app.wake.awake() or app.voicemode.active),
                                            awake=app.wake.awake(),
                                            voice_active=app.voicemode.active, open=orq,
                                            phone=app.phone_status(True)))
            if u.path == "/api/voice":                          # W6: állapot (útvonalak nélkül)
                v = getattr(app.alfred.toolbox, "voice", None)
                st = v.status() if v else {"stt": False, "tts": False}
                return self._send(200, {"stt": st["stt"], "tts": st["tts"], "model": st.get("model"), "voice": st.get("voice"),
                                        "voices": v.voices() if v and hasattr(v, "voices") else []})
            if u.path == "/api/boot":
                return self._send(200, app.boot_info())
            if u.path == "/api/wake/status":                  # W12: töltőképernyő (fázisok) + hangmód
                return self._send(200, dict(app.wake.status(), voice=app.voicemode.status(), phone=app.phone_status(self._loopback())))
            if u.path == "/api/inbox":
                nt = getattr(app.alfred, "notifier", None)
                if not nt:
                    return self._send(404, {"error": "nincs postaláda"})
                return self._send(200, {"unread": nt.unread_count(),
                                        "items": nt.inbox(unread_only=(q.get("unread") or ["0"])[0] == "1")})
            if u.path == "/api/selfdev":                      # M4: foltok (diff, tesztkimenet, kockázat)
                sd = getattr(app.alfred.toolbox, "selfdev", None)
                if sd is None:
                    return self._send(404, {"error": "nincs önfejlesztés"})
                from .selfdev import PROTECTED
                return self._send(200, {"patches": sd.list(), "protected": list(PROTECTED)})
            if u.path == "/api/watch":                        # E3: a négy figyelő állapota + nyitott Rád vár kártyái
                wt = getattr(app.alfred.toolbox, "watch", None)
                if wt is None:
                    return self._send(404, {"error": "nincs figyelő"})
                return self._send(200, {"watchers": wt.status(), "cards": wt.cards()})
            if u.path == "/api/learning":                     # M3: heti mérés + javaslat-rangsor + tanult szabályok
                lr = getattr(app.alfred.toolbox, "learning", None)
                if lr is None:
                    return self._send(404, {"error": "nincs tanulásmérő"})
                sid = (q.get("trail") or [""])[0]
                if sid:
                    return self._send(200, {"trail": lr.trail(int(sid))})
                return self._send(200, dict(lr.summary(), suggestions=lr.ranked()[:40], rule_list=lr.rules()))
            if u.path == "/api/modules":                      # M2.5: modulok (manifest + állapot)
                mm = getattr(app.alfred.toolbox, "modules", None)
                return self._send(200, {"modules": mm.list() if mm else [], "problems": getattr(mm, "problems", []) if mm else []})
            if u.path == "/api/manual":                       # Z2: kézikönyv, telepítés, hibaelhárítás (csak olvas)
                from . import kezikonyv
                return self._send(200, kezikonyv.manual())
            if u.path == "/api/deploy":                       # üzembe helyezési lista (csak olvas; titokból csak: van-e)
                from . import uzembe
                from .terminal import data_dir as _dd
                return self._send(200, uzembe.report(app.alfred, _dd(), phone=app.phone_status(local=False)))
            if u.path == "/api/ready10":                      # Z1: a 10.0 KÉSZ-kritérium valós állapota
                rd = getattr(app.alfred.toolbox, "ready10", None)
                if rd is None:
                    return self._send(404, {"error": "nincs KÉSZ-kritérium mérő"})
                return self._send(200, rd.report())
            if u.path == "/api/install/report":               # M5.3: telepítés utáni ellenőrzés jelentése
                from . import postinstall
                from .terminal import data_dir as _dd
                return self._send(200, {"report": postinstall.load(_dd())})
            if u.path == "/api/security/portable":            # M1.4: hordozható mód – zárolt-e (jelszó soha)
                pp = getattr(app.alfred, "portport", None)
                return self._send(200, pp.status() if pp else {"active": False})
            if u.path == "/api/security":                     # W1.12 (A47): titkosítás állapota (kulcs és kód soha)
                box = getattr(app.alfred.store, "box", None)
                from .cryptobox import counts as _ccounts, available as _cavail
                st = box.status() if box else {"available": _cavail(), "key_file": False, "usable": False}
                return self._send(200, {"status": st, "counts": _ccounts(app.alfred.store)})
            if u.path == "/api/permissions":                  # W1.11 (A40): jogosultság-mátrix
                pm = getattr(app.alfred, "perms", None)
                if not pm:
                    return self._send(404, {"error": "nincs jogosultság-modul"})
                if (q.get("format") or [""])[0] == "md":
                    return self._send(200, pm.markdown(), "text/markdown; charset=utf-8")
                return self._send(200, {"tools": pm.matrix(), "history": pm.history(30)})
            if u.path == "/api/report80":                     # napi jelentés (telefonos főoldal, Rögzítés)
                return self._send(200, _dreports(app).today())
            if u.path == "/api/settings":
                st = getattr(app.alfred, "settings", None)
                sc = getattr(app.alfred, "secrets", None)
                if not st:
                    return self._send(404, {"error": "nincs beállítás"})
                return self._send(200, {"settings": st.all(), "secrets": sc.status() if sc else {}})   # titok értéke soha
            if u.path == "/api/power":
                pm = getattr(app.alfred, "power", None)
                return self._send(200, dict(pm.policy()) if pm else {})
            if u.path == "/api/world":
                return self._send(200, app.world().view((q.get("type") or [""])[0], (q.get("sev") or [""])[0]))
            if u.path in ("/api/news/intel", "/api/news/map"):  # 6.3 hírtérkép: csak olvas, hálózat nélkül
                from .newsintel import NewsIntel, map_view
                if u.path == "/api/news/map":
                    return self._send(200, map_view())
                ns = getattr(app.alfred.toolbox, "news", None)
                if not ns:
                    return self._send(404, {"error": "a hírolvasó nincs bekötve"})
                try:
                    hours = int((q.get("h") or ["24"])[0])
                except ValueError:
                    hours = 24
                return self._send(200, NewsIntel(ns).view(hours))
            if u.path == "/api/tiles":                        # 7.0-A: csempék listája + elrendezés (csak olvas)
                return self._send(200, app.tilehub.list_view())
            if u.path.startswith("/api/tiles/"):              # 7.0-A: egy csempe adata (gyorsítótárral; a hiba csak azt a csempét érinti)
                try:
                    return self._send(200, app.tilehub.one(u.path[len("/api/tiles/"):]))
                except KeyError:
                    return self._send(404, {"error": "ismeretlen csempe"})
            if u.path == "/api/weather":                      # 6.3: csak olvas; elavult adatnál háttérfrissítés
                w = app.weather()
                if not app.alfred.read_only():
                    w.kick()
                return self._send(200, w.view())
            if u.path == "/api/telegram":
                tg = app.telegram()
                return self._send(200, tg.status() if tg else {"mode": "off", "has_token": False, "allow": [], "pairing": {"active": False, "pending": []}})
            if u.path == "/api/route80":                      # UI-80 F6: áttekintő kártya küldés előtt (csak olvas, modell nélkül)
                try:
                    from .ui80_modes import route_preview
                    q = (urllib.parse.parse_qs(u.query).get("q") or [""])[0]
                    return self._send(200, route_preview(app, q))
                except Exception as e:
                    return self._send(500, {"error": "az előnézet nem készült el: " + str(e)[:120]})
            if u.path == "/api/agents80":                     # UI-80 F4: Gép › Ügynökök (csak olvas)
                try:
                    from .ui80_agents import state as _ag80
                    return self._send(200, _ag80(app))
                except Exception as e:
                    return self._send(500, {"error": "az ügynökök állapota nem olvasható: " + str(e)[:120]})
            if u.path == "/api/team":
                try:
                    return self._send(200, app.team_info())
                except Exception as e:
                    return self._send(500, {"error": "a csapat nézet nem olvasható: " + str(e)[:120]})
            if u.path == "/api/w13":                          # W13: tudástár, Forge, Scout áttekintés (csak olvas)
                return self._send(200, app.w13_info())
            if u.path in ("/api/kb/ask", "/api/kb/chunk", "/api/kb/colls"):   # 6.0 (G3): dokumentum-asszisztens (csak olvas)
                kb = getattr(app.alfred.toolbox, "kbase", None)
                if kb is None:
                    return self._send(404, {"error": "nincs tudástár"})
                from .kbase import KBError
                try:
                    if u.path == "/api/kb/colls":
                        return self._send(200, {"items": [{"name": c["name"], "docs": c.get("docs", 0), "chunks": c.get("chunks", 0)}
                                                          for c in kb.collections()]})
                    if u.path == "/api/kb/chunk":
                        return self._send(200, kb.chunk(int((q.get("id") or ["0"])[0]), (q.get("claim") or [""])[0][:600]))
                    qq = (q.get("q") or [""])[0].strip()[:400]
                    if not qq:
                        return self._send(400, {"error": "üres kérdés"})
                    r = kb.cite(qq, (q.get("c") or [""])[0] or None)
                    return self._send(200, {k: r.get(k) for k in ("answer", "by_model", "check", "hits", "sources", "mode")} |
                                      {"raw": r.get("raw", "")})
                except (KBError, ValueError) as e:
                    return self._send(400, {"error": str(e)})
            if u.path == "/api/research/describe":            # 6.0 (G4): mi menne ki egy lépésnél (csak olvas)
                rs = getattr(app.alfred.toolbox, "research", None)
                try:
                    return self._send(200, {"text": rs.describe(int((q.get("job") or ["0"])[0]), int((q.get("step") or ["0"])[0]))})
                except Exception as e:
                    return self._send(400, {"error": str(e)})
            if u.path == "/api/research":                     # 6.0 (G4): kutatások (csak olvas)
                return self._send(200, app.research_info(int((q.get("job") or ["0"])[0] or 0)))
            if u.path == "/api/invoices":                     # 6.0 (G2): számlasor (csak olvas)
                return self._send(200, app.invoices_info((q.get("status") or ["vár"])[0]))
            if u.path == "/api/merleg":                       # 6.0 (G1): Alfréd-mérleg (csak olvas)
                return self._send(200, app.merleg_info())
            if u.path == "/api/update":                       # 5.0: távfrissítés állapota (token soha nem jön vissza)
                return self._send(200, app.update_info())
            if u.path == "/api/team/plan":
                txt = (q.get("text") or [""])[0][:300]
                return self._send(200, app.team().plan(txt) if txt.strip() else {"error": "üres kérés"})
            if u.path == "/api/memory":
                m = app.memory()
                ns = (q.get("ns") or [""])[0] or None
                return self._send(200, {"items": m.listing(ns=ns), "pending": m.pending(), "counts": m.counts()})
            if u.path == "/api/brief":
                br = app.brief()
                if not br:
                    return self._send(404, {"error": "nincs brief"})
                kind = (q.get("kind") or ["morning"])[0]
                try:
                    b = br.build(kind)
                except ValueError as e:
                    return self._send(400, {"error": str(e)})
                b["pending"] = br.pending_proposals() if kind == "evening" else []
                b["status"] = br.status()
                return self._send(200, b)
            if u.path == "/api/recent":
                evs = app.alfred.bus.recent(30) if app.alfred.bus else []
                return self._send(200, evs)
            return self._send(404, {"error": "nincs ilyen"})

        def _events(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.end_headers()
            self.close_connection = True
            if len(app.clients) >= 20:                     # W8: legfeljebb 20 élő eseménykapcsolat (szál-kimerülés ellen)
                self.wfile.write(b": tul sok kapcsolat\n\n")
                return
            q = app.add_client()
            try:
                self.wfile.write(b": hello\n\n"); self.wfile.flush()
                last = self.headers.get("Last-Event-ID") or ""
                if last.isdigit() and app.alfred.bus:        # W1.4: kimaradt események pótlása
                    evs, complete = app.alfred.bus.since(int(last))
                    if not complete:
                        self.wfile.write(b"data: " + json.dumps({"topic": "resync", "data": {}}).encode() + b"\n\n")
                    for ev in evs:
                        self.wfile.write(f"id: {ev['id']}\ndata: {json.dumps(ev, ensure_ascii=False)}\n\n".encode())
                    self.wfile.flush()
                import select
                idle = 0
                while not app.stop.is_set():
                    try:
                        ev = q.get(timeout=1)
                        chunk = (f"id: {ev['id']}\n" if ev.get("id") else "") + f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"
                        idle = 0
                    except queue.Empty:
                        # W8: a bontott kapcsolatot másodpercen belül észrevesszük (olvasható + üres = a kliens elment)
                        try:
                            r, _, _ = select.select([self.connection], [], [], 0)
                            if r and not self.connection.recv(1, socket.MSG_PEEK):
                                break
                        except (OSError, ValueError):
                            break
                        idle += 1
                        if idle < 15:
                            continue
                        idle, chunk = 0, ": ping\n\n"
                    self.wfile.write(chunk.encode()); self.wfile.flush()
            except (OSError, ValueError):
                pass
            finally:
                app.remove_client(q)

        # ---- POST
        def do_POST(self):
            if not self._host_ok():
                return self._reject(421, {"error": "ismeretlen Host"})
            if urllib.parse.urlparse(self.path).path == "/login":
                return self._login()
            if not self._authed():
                return self._reject(401, {"error": "nincs belépve"})
            if not self._origin_ok():
                return self._reject(403, {"error": "idegen Origin"})
            u = urllib.parse.urlparse(self.path)
            if u.path == "/api/voice/stt":                    # W6: nyers WAV-törzs, nem JSON
                return self._stt()
            try:
                body = self._json_body()
            except Exception as e:
                return self._send(400, {"error": str(e)})
            if u.path == "/api/shell/polish":                 # W11: vágólap-csiszoló (Ctrl+Alt+P a tálcán) – csak a gépről
                if not self._loopback():
                    return self._send(403, {"error": "csak a gépről"})
                txt = str(body.get("text") or "")[:6000]
                if not txt.strip():
                    return self._send(400, {"error": "üres a vágólap"})
                from .polish import rewrite, rules
                llm = app.alfred.llm if body.get("model", True) else None
                out = rewrite(llm, txt, "baráti" if body.get("tone") == "baráti" else "üzleti") if llm is not None else rules(txt)
                app.alfred.store.audit("clipboard_polish", {"chars": len(txt)}, "user")
                return self._send(200, {"text": out})
            if u.path == "/api/phone/link":                   # 8.07: telefon csatlakoztatása (telefon.cmd) – csak a gépről
                if not self._loopback():
                    return self._send(403, {"error": "csak a gépről"})
                if app.alfred.read_only():
                    return self._send(409, {"error": "csak olvasás mód van bekapcsolva – a módosítás tiltott"})
                ok = _phone_names(app)
                if ok and body.get("new_pin"):
                    app.rotate_pin()
                app.alfred.store.audit("phone_link", {"enabled": ok, "new_pin": bool(ok and body.get("new_pin"))}, "user")
                return self._send(200, {**app.phone_status(local=True), "ok": ok})
            if u.path == "/api/shell/quit":                   # W4.1: kilépés mentéssel (tálca, frissítő) – csak a gépről
                if not self._loopback():
                    return self._send(403, {"error": "csak a gépről"})
                try:                                           # W8: jelzés a tálcának – szándékos leállás, NEM kell újraindítani
                    from .terminal import data_dir
                    os.makedirs(data_dir(), exist_ok=True)
                    with open(os.path.join(data_dir(), "alfred-quit.flag"), "w") as f:
                        f.write(str(int(time.time())))
                except OSError:
                    pass
                app.alfred.store.audit("shell_quit", {}, "user")
                self._send(200, {"text": "Az Alfréd mentéssel leáll."})
                if app.on_exit:
                    threading.Thread(target=app.on_exit, daemon=True).start()
                return
            if u.path == "/api/clientlog":                    # W8: a felület hibái (maszkolva, korlátozva) a diagnosztikához
                app._clog = getattr(app, "_clog", 0) + 1
                if app._clog <= 50:
                    try:
                        from .maintenance import client_error
                        from .terminal import data_dir
                        client_error(data_dir(), body.get("msg", ""), body.get("src", ""), body.get("line", 0))
                    except Exception:
                        pass
                return self._send(200, {"ok": True})
            if u.path in ("/api/wake", "/api/voice/mode", "/api/shell/voice/press"):     # W12
                if app.alfred.read_only():
                    return self._send(409, {"error": "csak olvasás mód van bekapcsolva – a módosítás tiltott"})
                if u.path == "/api/wake":
                    src = str(body.get("source") or "felület")[:20]
                    if src == "tálca" and not self._loopback():
                        src = "felület"
                    return self._send(200, {"text": app.wake.start(source=src), "state": app.wake.state})
                if u.path == "/api/voice/mode":
                    vm = app.voicemode
                    if body.get("on") is True:
                        vm.start("a felületről")
                    else:
                        vm.stop("a felületről", cue=False)
                    return self._send(200, vm.status())
                if not self._loopback():                      # a médiagomb csak a gépen futó tálcáról jöhet
                    return self._send(403, {"error": "csak a gépről"})
                return self._send(200, app.voicemode.press())
            if u.path == "/api/stop":                         # zár nélkül: generálás közben is működjön
                return self._send(200, {"text": app.alfred.emergency_stop("felület")})
            if u.path == "/api/say":
                return self._say(str(body.get("text", "")), "voice" if body.get("voice") is True else "text")
            if u.path.startswith(("/api/agents/", "/api/flows/suggest/")):     # W11: Eszköztár, láncjavaslat
                if app.alfred.read_only():
                    return self._send(409, {"error": "csak olvasás mód van bekapcsolva – a módosítás tiltott"})
                from .agentcfg import CfgError
                tb = app.alfred.toolbox
                try:
                    if u.path == "/api/agents/move":
                        r = tb.agentcfg.move(str(body.get("tool") or ""), str(body.get("to") or ""))
                        app.alfred.store.audit("agent_tool_move", r, "user")
                        return self._send(200, r)
                    if u.path == "/api/agents/describe":
                        r = tb.agentcfg.describe(str(body.get("agent") or ""), body.get("role"), body.get("style"), body.get("intro"))
                        app.alfred.store.audit("agent_describe", {"agent": r["agent"]}, "user")
                        return self._send(200, r)
                    if u.path == "/api/agents/reset":
                        return self._send(200, {"reset": tb.agentcfg.reset(str(body.get("agent") or ""))})
                    if u.path == "/api/flows/suggest/accept":
                        from .terminal import home_dir
                        fdir = getattr(tb.flows, "dir", None) or os.path.join(home_dir(), "flows.d")
                        r = tb.insights.accept(int(body.get("id") or 0), fdir)
                        app.alfred.store.audit("flow_suggest_accept", r, "user")
                        return self._send(200, dict(r, text=f"Lánc létrehozva: {r['name']} ({r['at']})"))
                    if u.path == "/api/flows/suggest/dismiss":
                        return self._send(200, {"dismissed": tb.insights.dismiss(int(body.get("id") or 0))})
                except (CfgError, ValueError) as e:
                    return self._send(400, {"error": str(e)})
                except Exception as e:
                    from .flows import FlowError
                    if isinstance(e, FlowError):
                        return self._send(400, {"error": str(e)})
                    raise
                return self._send(404, {"error": "ismeretlen"})
            if u.path == "/api/tiles/layout":                 # 7.0-A: elrendezés mentése (a gépen, a beállításokban)
                if app.alfred.read_only():
                    return self._send(409, {"error": "csak olvasás mód van bekapcsolva – a módosítás tiltott"})
                if not isinstance(body.get("layout"), list):
                    return self._send(400, {"error": "hiányzik az elrendezés (layout lista)"})
                try:
                    lay = app.tilehub.save_layout(body.get("layout"))
                except ValueError as e:
                    return self._send(400, {"error": str(e)[:200]})
                app.alfred.store.audit("tiles_layout", {"n": len(lay)}, "user")
                return self._send(200, {"layout": lay})
            if u.path.startswith("/api/knowledge/"):          # W3.4: hozzáadás / eltávolítás / indítás
                if app.alfred.read_only():
                    return self._send(409, {"error": "csak olvasás mód van bekapcsolva – a módosítás tiltott"})
                from .knowledge import KnowledgeError
                kn = app.alfred.toolbox.knowledge
                try:
                    if u.path == "/api/knowledge/add":
                        r = kn.add(str(body.get("path") or ""))
                        app.alfred.store.audit("kb_add", {"name": r["name"]}, "user")
                        return self._send(200, dict(r, text=f"Hozzáadva: {r['name']} ({r['mb']} MB)"))
                    if u.path == "/api/knowledge/remove":
                        if body.get("confirm") is not True:
                            return self._send(400, {"error": "megerősítés kell"})
                        kn.remove(str(body.get("name") or ""))
                        app.alfred.store.audit("kb_remove", {"name": str(body.get("name"))[:120]}, "user")
                        return self._send(200, {"text": "Eltávolítva."})
                    if u.path in ("/api/knowledge/fetch", "/api/knowledge/job"):    # W3.4b: letöltés csak kattintásra
                        from .kbdownload import DownloadError
                        dl = kn.dl
                        if dl is None:
                            return self._send(400, {"error": "a letöltő nem elérhető"})
                        try:
                            if u.path == "/api/knowledge/fetch":
                                ids = [str(i) for i in (body.get("ids") or [])][:40]
                                added = dl.enqueue(ids)
                                app.alfred.store.audit("kb_fetch", {"ids": added}, "user")
                                return self._send(200, {"text": f"{len(added)} tudásbázis letöltése elindult a háttérben." if added else "Már folyamatban van."})
                            return self._send(200, {"text": dl.action(str(body.get("id") or ""), str(body.get("action") or ""))})
                        except DownloadError as e:
                            return self._send(400, {"error": str(e)})
                    if u.path == "/api/knowledge/start":
                        return self._send(200, {"text": "Kiwix: " + kn.start()})
                except (KnowledgeError, OSError) as e:
                    return self._send(400, {"error": str(e)})
                return self._send(404, {"error": "ismeretlen"})
            if u.path.startswith("/api/research/"):          # 6.0 (G4): indítás, kimenő lépés (megerősítéssel), kör, jelentés
                if app.alfred.read_only():
                    return self._send(409, {"error": "csak olvasás mód van bekapcsolva – a módosítás tiltott"})
                return self._send(*app.research_action(u.path[14:], body))
            if u.path.startswith("/api/invoices/"):          # 6.0 (G2): mező javítása, jóváhagyás (megerősítéssel), elutasítás, átnézés
                if app.alfred.read_only():
                    return self._send(409, {"error": "csak olvasás mód van bekapcsolva – a módosítás tiltott"})
                return self._send(*app.invoices_action(u.path[14:], body))
            if u.path.startswith("/api/merleg/"):            # 6.0 (G1): mérleg futtatása (háttérben)
                if app.alfred.read_only():
                    return self._send(409, {"error": "csak olvasás mód van bekapcsolva – a módosítás tiltott"})
                return self._send(*app.merleg_action(u.path[12:], body))
            if u.path.startswith("/api/update/"):            # 5.0: repó, token, jelszó, keresés, TELEPÍTÉS (megerősítéssel), pendrive
                if app.alfred.read_only():
                    return self._send(409, {"error": "csak olvasás mód"})
                return self._send(*app.update_action(u.path[12:], body))
            if u.path.startswith("/api/w13/"):               # W13: kiosztás, Forge szünet/folytatás/futtatás, Scout leállítás
                if app.alfred.read_only():
                    return self._send(409, {"error": "csak olvasás mód van bekapcsolva – a módosítás tiltott"})
                return self._send(*app.w13_action(u.path[9:], body))
            if u.path.startswith("/api/integrations/"):      # W5.9: beállítás a felületről
                if app.alfred.read_only():
                    return self._send(409, {"error": "csak olvasás mód van bekapcsolva – a módosítás tiltott"})
                from .integrations import IntegError
                ig = app.alfred.toolbox.integrations
                ad = str(body.get("adapter") or "")
                try:
                    if u.path == "/api/integrations/save":
                        return self._send(200, ig.save(ad, body.get("config") or {}, body.get("secrets") or {}, body.get("enabled")))
                    if u.path == "/api/integrations/test":
                        return self._send(200, ig.test(ad))
                    if u.path == "/api/integrations/sync":
                        try:
                            t = ig.sync(ad)
                            ig._mark(ad, True, t)
                            return self._send(200, {"ok": True, "text": t})
                        except IntegError as e:
                            ig._mark(ad, False, str(e))
                            return self._send(200, {"ok": False, "text": str(e)})
                    if u.path == "/api/integrations/remove":
                        if body.get("confirm") is not True:
                            return self._send(400, {"error": "megerősítés kell"})
                        ig.remove(ad)
                        return self._send(200, {"ok": True, "text": "Eltávolítva (a titkok és a letöltött adatok törölve)."})
                except IntegError as e:
                    return self._send(400, {"error": str(e)})
                return self._send(404, {"error": "ismeretlen"})
            if u.path.startswith("/api/plan/"):              # 3.3: a felhasználó saját tervező-műveletei (naplózva, visszavonhatók)
                if app.alfred.read_only():
                    return self._send(409, {"error": "csak olvasás mód van bekapcsolva – a módosítás tiltott"})
                from .planner import PlanError
                pl = app.alfred.toolbox.planner
                b = body
                try:
                    with app.lock:
                        if u.path == "/api/plan/add":
                            return self._send(200, pl.add(b.get("title"), b.get("day"), b.get("start"), b.get("end"),
                                                          b.get("lane") or "munka", b.get("status") or "booked",
                                                          b.get("kind") or "work", b.get("follows"), b.get("task")))
                        if u.path == "/api/plan/event":
                            return self._send(200, pl.add_event(b.get("title"), b.get("day"), b.get("start"), b.get("end")))
                        if u.path == "/api/plan/move":
                            return self._send(200, pl.move(str(b.get("ref")), str(b.get("day")), str(b.get("start"))))
                        if u.path == "/api/plan/shift":
                            return self._send(200, pl.shift(str(b.get("ref")), int(b.get("minutes") or 15)))
                        if u.path == "/api/plan/status":
                            return self._send(200, pl.set_status(str(b.get("ref")), str(b.get("status"))))
                        if u.path == "/api/plan/delete":
                            if b.get("confirm") is not True:
                                return self._send(400, {"error": "a törléshez megerősítés kell"})
                            return self._send(200, pl.delete(str(b.get("ref"))))
                        if u.path == "/api/plan/undo":
                            return self._send(200, pl.undo(int(b.get("undo") or 0)))
                except (PlanError, ValueError, TypeError) as e:
                    return self._send(400, {"error": str(e)})
                return self._send(404, {"error": "ismeretlen"})
            if u.path == "/api/voice/tts":
                return self._tts(str(body.get("text", "")))
            if u.path == "/api/world/refresh":                  # a felhasználó kifejezett kérése (nyilvános, kulcs nélküli források)
                return self._send(200, app.world().refresh())
            if u.path.startswith(("/api/memory/", "/api/brief/", "/api/telegram/", "/api/permissions/", "/api/security/")) and app.alfred.read_only():
                return self._send(409, {"error": "csak olvasás mód van bekapcsolva – a módosítás tiltott"})
            if u.path.startswith("/api/selfdev/"):            # M4: csak a Gépházból (eszköz nincs → hangból, Telegramról soha)
                if app.alfred.read_only():
                    return self._send(409, {"error": "csak olvasás mód van bekapcsolva – a módosítás tiltott"})
                from .selfdev import SelfDevError
                sd = getattr(app.alfred.toolbox, "selfdev", None)
                if sd is None:
                    return self._send(404, {"error": "nincs önfejlesztés"})
                try:
                    pid = int(body.get("id") or 0)
                    if u.path == "/api/selfdev/propose":
                        ctx = [str(x) for x in (body.get("files") or [])][:3]
                        return self._send(200, sd.propose(str(body.get("task", "")), context_files=ctx))
                    if u.path == "/api/selfdev/apply":
                        if body.get("confirm") != "ALKALMAZ":
                            return self._send(400, {"error": "a folt alkalmazásához külön megerősítés kell (confirm: ALKALMAZ)"})
                        return self._send(200, sd.apply(pid, str(body.get("sha", "")), channel="web"))
                    if u.path == "/api/selfdev/undo":
                        return self._send(200, sd.undo(pid, channel="web"))
                    if u.path == "/api/selfdev/reject":
                        return self._send(200, sd.reject(pid))
                except (SelfDevError, ValueError) as e:
                    return self._send(400, {"error": str(e)})
                return self._send(404, {"error": "ismeretlen"})
            if u.path.startswith("/api/watch/"):              # E3: be/ki, egyszeri forrás-jóváhagyás, futtatás most, kártya kész – olvasás módban tiltott
                if app.alfred.read_only():
                    return self._send(409, {"error": "csak olvasás mód van bekapcsolva – a módosítás tiltott"})
                from .watch90 import WatchError
                wt = getattr(app.alfred.toolbox, "watch", None)
                if wt is None:
                    return self._send(404, {"error": "nincs figyelő"})
                aid = str(body.get("agent") or "")
                try:
                    if u.path == "/api/watch/enable":
                        return self._send(200, wt.set_enabled(aid, bool(body.get("on"))))
                    if u.path == "/api/watch/consent":
                        if body.get("confirm") is not True and bool(body.get("on", True)):
                            return self._send(400, {"error": "megerősítés kell"})
                        return self._send(200, wt.consent(aid, bool(body.get("on", True))))
                    if u.path == "/api/watch/run":
                        return self._send(200, wt.run(aid, manual=True))
                    if u.path == "/api/watch/done":
                        return self._send(200, {"done": wt.done(int(body.get("id") or 0))})
                except (WatchError, ValueError) as e:
                    return self._send(400, {"error": str(e)})
                return self._send(404, {"error": "ismeretlen"})
            if u.path.startswith("/api/learning/"):           # M3: felvétel, elfogadás, elvetés, visszamérés – olvasás módban tiltott
                if app.alfred.read_only():
                    return self._send(409, {"error": "csak olvasás mód van bekapcsolva – a módosítás tiltott"})
                from .learnmetric import LearnError
                lr = getattr(app.alfred.toolbox, "learning", None)
                if lr is None:
                    return self._send(404, {"error": "nincs tanulásmérő"})
                try:
                    sid = int(body.get("id") or 0)
                    if u.path == "/api/learning/scan":
                        return self._send(200, {"new": lr.scan()})
                    if u.path == "/api/learning/accept":
                        from .terminal import home_dir
                        tb = app.alfred.toolbox
                        fdir = getattr(getattr(tb, "flows", None), "dir", None) or os.path.join(home_dir(), "flows.d")
                        return self._send(200, lr.accept(sid, fdir))
                    if u.path == "/api/learning/dismiss":
                        return self._send(200, lr.dismiss(sid, str(body.get("why", ""))))
                    if u.path == "/api/learning/measure":
                        return self._send(200, lr.measure(sid))
                    if u.path == "/api/learning/rule":
                        lr.set_rule(str(body.get("phrase", "")), bool(body.get("on")))
                        app.alfred.store.audit("learn.rule_toggle", {"phrase": str(body.get("phrase", ""))[:80], "on": bool(body.get("on"))}, "user")
                        return self._send(200, {"rules": lr.rules()})
                except (LearnError, ValueError) as e:
                    return self._send(400, {"error": str(e)})
                return self._send(404, {"error": "ismeretlen"})
            if u.path.startswith("/api/modules/"):            # M2.2: telepítés / ki-be / eltávolítás – csak a felületről, naplózva
                if app.alfred.read_only():
                    return self._send(409, {"error": "csak olvasás mód van bekapcsolva – a módosítás tiltott"})
                from .modules import ModuleError
                mm = getattr(app.alfred.toolbox, "modules", None)
                if mm is None:
                    return self._send(404, {"error": "nincs modulkezelő"})
                name = str(body.get("name", ""))
                try:
                    with app.lock:
                        if u.path == "/api/modules/install":
                            approve = body.get("approve")
                            if not isinstance(approve, list):
                                return self._send(400, {"error": "a jogosultságokat egyenként jóvá kell hagyni (approve: [...])"})
                            return self._send(200, mm.install(name, [str(x) for x in approve]))
                        if u.path == "/api/modules/enable":
                            return self._send(200, mm.set_enabled(name, bool(body.get("on"))))
                        if u.path == "/api/modules/uninstall":
                            dd = bool(body.get("delete_data"))
                            if dd and body.get("confirm") != "TÖRLÉS":
                                return self._send(400, {"error": "az adatok törléséhez külön megerősítés kell (confirm: TÖRLÉS)"})
                            return self._send(200, mm.uninstall(name, delete_data=dd))
                except ModuleError as e:
                    return self._send(400, {"error": str(e)})
                return self._send(404, {"error": "ismeretlen"})
            if u.path == "/api/ready10/mark":                 # Z1: TESZTKARTYA-pont jelölése – olvasás módban tiltott
                if app.alfred.read_only():
                    return self._send(409, {"error": "csak olvasás mód van bekapcsolva – a módosítás tiltott"})
                rd = getattr(app.alfred.toolbox, "ready10", None)
                if rd is None:
                    return self._send(404, {"error": "nincs KÉSZ-kritérium mérő"})
                try:
                    return self._send(200, rd.mark(str(body.get("id") or ""), str(body.get("state") or ""),
                                                   str(body.get("note") or "")))
                except ValueError as e:
                    return self._send(400, {"error": str(e)})
            if u.path == "/api/install/check":                # M5.3: újrafuttatás (helyi modellkérdés) – olvasás módban tiltott
                if app.alfred.read_only():
                    return self._send(409, {"error": "csak olvasás mód van bekapcsolva – a módosítás tiltott"})
                from . import postinstall
                from .terminal import data_dir as _dd
                if not app.lock.acquire(blocking=False):
                    return self._send(409, {"error": "az Alfréd éppen dolgozik – várd meg, vagy nyomd a STOP-ot"})
                try:
                    return self._send(200, {"report": postinstall.run(app.alfred, _dd())})
                finally:
                    app.lock.release()
            if u.path == "/api/security/portable":            # M1.4: jelszó beállítása / feloldás / zárolás
                from .passport import PortLocked
                pp = getattr(app.alfred, "portport", None)
                if pp is None:
                    return self._send(404, {"error": "nem hordozható módban fut"})
                act, pw = str(body.get("action", "")), str(body.get("password", ""))
                try:
                    if act == "set":
                        if pw != str(body.get("confirm", "")):
                            return self._send(400, {"error": "a két jelszó nem egyezik"})
                        pp.set_password(pw)
                    elif act == "unlock":
                        pp.unlock(pw)
                    elif act == "lock":
                        pp.lock()
                    else:
                        return self._send(400, {"error": "ismeretlen művelet"})
                except PortLocked as e:
                    app.alfred.store.audit("portable_" + act + "_failed", {}, "user")
                    return self._send(400, {"error": str(e)})
                app.alfred.store.audit("portable_" + act, {}, "user")
                if act in ("set", "unlock"):
                    try:
                        app.alfred.toolbox.integrations.apply_mail()          # a most olvasható titkokkal
                    except Exception:
                        pass
                return self._send(200, pp.status())
            if u.path == "/api/security/enable":              # W1.12: csak kifejezett megerősítéssel; a kód EGYSZER jön vissza
                from .cryptobox import enable_for, CryptoError
                if body.get("confirm") is not True:
                    return self._send(400, {"error": "megerősítés kell (confirm: true)"})
                try:
                    with app.lock:
                        r = enable_for(app.alfred)
                    return self._send(200, r)
                except CryptoError as e:
                    return self._send(400, {"error": str(e)})
            if u.path in ("/api/permissions/set", "/api/permissions/revoke"):     # W1.11: csak a helyi felületről, naplózva
                from .permissions import PermissionError_
                pm = getattr(app.alfred, "perms", None)
                if not pm:
                    return self._send(404, {"error": "nincs jogosultság-modul"})
                try:
                    tool = str(body.get("tool", ""))
                    if u.path.endswith("/revoke"):
                        return self._send(200, {"revoked": pm.revoke(tool, "felület"), "tool": pm.describe(tool)})
                    return self._send(200, {"tool": pm.set_rule(tool, str(body.get("action", "")), "felület")})
                except PermissionError_ as e:
                    return self._send(400, {"error": str(e)})
                except Exception:
                    return self._send(400, {"error": "nincs ilyen eszköz"})
            if u.path == "/api/telegram/pair":
                tg = app.telegram()
                if not tg:
                    return self._send(404, {"error": "nincs Telegram-modul"})
                act = str(body.get("action", ""))
                try:
                    uid = int(body.get("id", 0))
                except (TypeError, ValueError):
                    uid = 0
                if act == "start":
                    return self._send(200, tg.start_pairing())
                if act == "approve":
                    ok = tg.approve(uid)
                    tg.attach()
                    return self._send(200, {"approved": ok})
                if act == "reject":
                    return self._send(200, {"rejected": tg.reject(uid)})
                if act == "remove":
                    return self._send(200, {"removed": tg.remove(uid)})
                if act == "test":
                    try:
                        return self._send(200, {"text": tg.test_notification()})
                    except Exception as e:
                        return self._send(502, {"error": "a teszt nem ment ki: " + str(e)[:150]})
                return self._send(400, {"error": "ismeretlen művelet"})
            if u.path == "/api/brief/approve":
                br = app.brief()
                try:
                    return self._send(200, {"text": br.approve(int(body.get("id")))})
                except (KeyError, TypeError, ValueError) as e:
                    return self._send(404, {"error": str(e)})
            if u.path == "/api/brief/dismiss":
                br = app.brief()
                return self._send(200, {"dismissed": br.dismiss(int(body.get("id", 0)))})
            if u.path == "/api/memory/add":
                ns = str(body.get("ns", "general"))
                ag = str(body.get("agent") or "alfred")
                from .roster import BY_ID as _RB
                if ns in ("agent", "decision") and ag not in _RB:              # W11: ügynökönkénti emlék / döntés
                    return self._send(400, {"error": "ismeretlen ügynök"})
                if ns not in ("agent", "decision"):
                    ag = "alfred"
                try:
                    return self._send(200, app.memory().remember(ag, ns, str(body.get("text", "")), origin="user"))
                except (ValueError, PermissionError) as e:
                    return self._send(400, {"error": str(e)})
            if u.path == "/api/memory/export":                 # W11: Markdown-export a Kimenet mappába (pénzügyi rész nélkül)
                if app.alfred.read_only():
                    return self._send(409, {"error": "csak olvasás mód van bekapcsolva – a módosítás tiltott"})
                return self._send(200, app.alfred.toolbox.get("memory.export").fn())
            if u.path == "/api/memory/approve":
                return self._send(200, {"approved": app.memory().approve(int(body.get("id", 0)))})
            if u.path == "/api/memory/update":
                try:
                    return self._send(200, {"updated": app.memory().update(int(body.get("id", 0)), str(body.get("text", "")))})
                except ValueError as e:
                    return self._send(400, {"error": str(e)})
            if u.path == "/api/memory/delete":
                if body.get("confirm") is not True:                 # törlés csak kifejezett megerősítéssel (A41)
                    return self._send(400, {"error": "a törléshez megerősítés kell"})
                return self._send(200, {"deleted": app.memory().delete(int(body.get("id", 0)))})
            if u.path == "/api/inbox/read":
                nt = getattr(app.alfred, "notifier", None)
                if not nt:
                    return self._send(404, {"error": "nincs postaláda"})
                iid = body.get("id")
                return self._send(200, {"marked": nt.mark_read(int(iid) if iid is not None else None)})
            if u.path == "/api/report80":                     # napi jelentés: mentés, hangjegyzet, lezárás (csak helyben)
                if app.alfred.read_only():
                    return self._send(409, {"error": "csak olvasás mód van bekapcsolva – a módosítás tiltott"})
                from .dailyreport import ReportError
                dr, op = _dreports(app), str(body.get("op", ""))
                try:
                    if op == "save":
                        return self._send(200, dr.save(body))
                    if op == "note":
                        return self._send(200, dr.add_voice(str(body.get("text", ""))[:2000]))
                    if op == "close":
                        return self._send(200, dr.close())
                    if op == "reopen":
                        return self._send(200, dr.reopen())
                    return self._send(400, {"error": "ismeretlen művelet"})
                except ReportError as e:
                    return self._send(400, {"error": str(e)})
            if u.path == "/api/settings":
                from .settings import SettingError
                st = getattr(app.alfred, "settings", None)
                if st is None:
                    return self._send(404, {"error": "nincs beállítás-tár"})
                k = str(body.get("key", ""))
                if app.alfred.read_only() and k != "mode.readonly":   # olvasás módban csak maga a mód kapcsolható ki
                    return self._send(409, {"error": "csak olvasás mód van bekapcsolva – csak a mode.readonly módosítható"})
                try:
                    val = st.set(str(body.get("key", "")), body.get("value", ""))
                    tg = app.telegram()
                    if tg:
                        tg.attach()
                    return self._send(200, {"value": val})
                except SettingError as e:
                    return self._send(400, {"error": str(e)})
            if u.path == "/api/secret":                       # írható, de soha nem olvasható vissza
                from .settings import SettingError
                sc = getattr(app.alfred, "secrets", None)
                if app.alfred.read_only():
                    return self._send(409, {"error": "csak olvasás mód van bekapcsolva – a módosítás tiltott"})
                if sc is None:
                    return self._send(404, {"error": "nincs titoktár"})
                try:
                    name = str(body.get("name", ""))
                    if body.get("delete"):
                        r = sc.delete(name)
                        tg = app.telegram()
                        if tg:
                            tg.attach()
                        return self._send(200, {"deleted": r})
                    val = str(body.get("value", ""))
                    if not val.strip():
                        return self._send(400, {"error": "üres érték"})
                    sc.set(name, val.strip())
                    tg = app.telegram()
                    if tg:
                        tg.attach()
                    return self._send(200, {"ok": True})
                except SettingError as e:
                    return self._send(400, {"error": str(e)})
            return self._send(404, {"error": "nincs ilyen"})

        def _login(self):
            from .phone import login_page, MAX_FAILS
            page = lambda code, msg: self._send(code, login_page(msg), "text/html; charset=utf-8")
            if not app.pin:
                return self._reject(404, {"error": "nincs ilyen"}, 200)
            if not self._origin_ok():
                return self._reject(403, {"error": "idegen Origin"}, 200)
            try:
                n = self._clen(200)
                pin = (urllib.parse.parse_qs(self.rfile.read(n).decode("utf-8", "replace")).get("pin") or [""])[0].strip()
            except ValueError:
                return page(400, "Hibás kérés.")
            with app.pin_lock:
                if app.pin_fails >= MAX_FAILS:
                    return page(429, "Túl sok rossz PIN – a PIN zárolva. Indítsd újra az Alfrédot egy új PIN-kódért.")
                if hmac.compare_digest(pin, app.pin):
                    app.pin_fails = 0
                    return self._send(302, b"", headers={
                        "Location": "/", "Set-Cookie": f"{COOKIE}={app.token}; HttpOnly; SameSite=Strict; Path=/; Max-Age=31536000"})
                app.pin_fails += 1
                left = MAX_FAILS - app.pin_fails
            return page(403, "Rossz PIN." + (f" Még {left} próba." if left else " A PIN zárolva, indítsd újra az Alfrédot."))

        def _voice(self):
            return getattr(app.alfred.toolbox, "voice", None)

        def _stt(self):
            """W6: helyi beszédfelismerés. Ugyanaz a zár, mint a chaté: a modell-generálással soha nem fut egyszerre."""
            from .voice import MAX_WAV, VoiceError
            v = self._voice()
            try:
                n = self._clen(4 * MAX_WAV)
            except ValueError as e:
                self.close_connection = True                  # nagyon nagy / hibás: nem olvassuk végig
                return self._send(413, {"error": str(e)})
            if n > MAX_WAV:                                  # kicsit nagyobb: beolvassuk (Windowson ne legyen RST), aztán 413
                left = n
                while left > 0:
                    chunk = self.rfile.read(min(65536, left))
                    if not chunk:
                        break
                    left -= len(chunk)
                return self._send(413, {"error": "legfeljebb 60 mp-es felvétel küldhető"})
            data = self.rfile.read(n) if n else b""
            if v is None:
                return self._send(503, {"error": "a hang ebben a telepítésben nincs bekötve"})
            if not app.lock.acquire(blocking=False):
                return self._send(409, {"error": "az Alfréd éppen dolgozik – várd meg, vagy nyomd a STOP-ot"})
            conf = None
            try:
                if hasattr(v, "transcribe_ex"):
                    r = v.transcribe_ex(data)
                    text, conf = r["text"], r.get("conf")
                else:
                    text = v.transcribe(data)
            except VoiceError as e:
                return self._send(422, {"error": str(e)})
            finally:
                app.lock.release()
            from .voice60 import assess                     # 6.0 (G5): bizonytalan felismerésnél a felület visszakérdez
            bad, why = assess(text, conf) if text else (False, "")
            return self._send(200, {"text": text, "conf": conf, "unsure": bad, "why": why})

        def _tts(self, text: str):
            from .voice import VoiceError
            v = self._voice()
            if v is None:
                return self._send(503, {"error": "a hang ebben a telepítésben nincs bekötve"})
            if not app.lock.acquire(blocking=False):
                return self._send(409, {"error": "az Alfréd éppen dolgozik"})
            try:
                stg = getattr(app.alfred, "settings", None)
                if stg is not None and hasattr(v, "preferred"):
                    v.preferred = stg.get("voice.piper_voice")           # W11: a Gépházban választott hang
                wav = v.speak(text)
            except VoiceError as e:
                return self._send(422, {"error": str(e)})
            finally:
                app.lock.release()
            return self._send(200, wav, ctype="audio/wav")

        def _say(self, text: str, channel: str = "text"):
            if not text.strip():
                return self._send(400, {"error": "üres"})
            if not app.lock.acquire(blocking=False):
                return self._send(409, {"error": "az Alfréd éppen dolgozik – várd meg, vagy nyomd a STOP-ot"})
            try:
                self.send_response(200)
                self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Connection", "close")
                self.end_headers()
                self.close_connection = True

                def line(d):
                    try:
                        self.wfile.write((json.dumps(d, ensure_ascii=False) + "\n").encode())
                        self.wfile.flush()
                    except OSError:
                        pass                                   # a kliens elment; a kérés lefut

                from .wake import is_wake_phrase
                if is_wake_phrase(text) and not app.alfred.read_only():          # W12: „megjött apu” → töltőképernyő
                    app.alfred.store.audit("wake_phrase", {"channel": channel}, "user")
                    msg = app.wake.start(source="chat") if not app.wake.awake() or app.wake.state != "awake" else \
                        "Szia, itthon vagy! Minden fut. (Újraellenőrzés: Töltőképernyő → Újra)"
                    line({"t": "reply", "text": msg, "kind": "wake", "streamed": False})
                    return
                from .wake import _fold as _wf
                if re.sub(r"[^a-z ]", "", _wf(text)).strip() in ("hangmod", "hangmod be", "hangmod bekapcsolasa"):
                    app.voicemode.start("chatből")             # W12: a fülhallgató gombja ettől kezdve kérdez
                    line({"t": "reply", "text": "Hangmód bekapcsolva: nyomd meg a fülhallgató gombját, és a sípszó után kérdezz. "
                          "Kikapcsolás: „hangmód vége”.", "kind": "text", "streamed": False})
                    return
                r = app.alfred.handle(text.strip()[:4000], on_token=lambda t: line({"t": "token", "v": t}), channel=channel)
                line({"t": "reply", "text": r.text, "kind": r.kind, "streamed": r.streamed})
                if channel == "text" and r.kind not in ("approval", "exit"):
                    app.voicemode.mirror(r.text)              # W12: hangmódban a válasz a fülhallgatóba is
                if r.kind == "exit" and app.on_exit:
                    threading.Thread(target=app.on_exit, daemon=True).start()
            finally:
                app.lock.release()

    return H


class _Server(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):      # a megszakadt kapcsolatok ne szemeteljenek
        pass


class WebServer:
    def __init__(self, alfred, host="127.0.0.1", port=8787, token=None, allowed_hosts=(), pin=None):
        token = token or load_token(alfred.home or os.path.expanduser("~/.config/alfred"))
        env_hosts = {h.strip() for h in os.environ.get("ALFRED_WEB_HOSTS", "").split(",") if h.strip()}
        extra = set(allowed_hosts) | env_hosts | ({host} if host not in ("0.0.0.0", "::") else set())
        self.app = WebApp(alfred, token, extra)
        self.app.pin = pin
        self.httpd = _Server((host, port), make_handler(self.app))
        self.host, self.port = host, self.httpd.server_address[1]
        self.app.port = self.port
        self.app.on_exit = self.close

    @property
    def url(self) -> str:
        return f"http://{self.host}:{self.port}/?t={self.app.token}"

    def serve_forever(self):
        threading.Thread(target=self.app.watcher, daemon=True).start()
        self.app.tele.start()
        tg = None if getattr(self.app.alfred, "safe_mode", False) else self.app.telegram()
        if tg and self.app.wake.awake():
            tg.start()                       # W5.7: csak ha be van kapcsolva és van token (W12: alvó módban az ébresztés indítja)
        threading.Thread(target=self.app.voicemode.listen_loop, args=(self.app.stop,), daemon=True).start()
        try:
            self.httpd.serve_forever()
        finally:
            self.app.stop.set()
            self.app.tele.stop()
            tg = self.app.telegram()
            if tg:
                tg.close()

    def start_background(self):
        threading.Thread(target=self.serve_forever, daemon=True).start()

    def close(self):
        self.app.stop.set()
        self.app.tele.stop()
        self.httpd.shutdown()
        self.httpd.server_close()


def run(alfred, host="127.0.0.1", port=8787, quick=True, phone=False, serve=False, background=False) -> int:
    from . import health
    from .hud import render
    import sys
    pin, names = None, []
    if phone:
        from . import phone as ph
        info, why = ph.tailscale_info()
        if not info:
            print(f"✗ Telefonos mód: {why}.")
            return 2
        host, names, pin = ("127.0.0.1" if serve else info["ip"]), info["names"], ph.new_pin()      # serve: loopback + Tailscale Serve (HTTPS)
    try:
        srv = WebServer(alfred, host, port, allowed_hosts=names, pin=pin)
    except OSError as e:
        print(f"✗ A(z) {host}:{port} nem nyitható meg: {e}")
        return 2
    kn = getattr(alfred.toolbox, "knowledge", None)
    if kn is not None and getattr(kn, "dl", None) is not None:
        _wire_kb_download(alfred, kn.dl)
    wk = getattr(getattr(srv, "app", None), "wake", None)
    light = bool(wk is not None and wk.light())
    if light:
        print("Alvó indulás (startup.mode = light): csak a mag fut. Teljes indítás: „megjött apu” (chat, tálca, fülhallgató).")
    if kn is not None and not getattr(alfred, "safe_mode", False) and not light:
        try:
            print("Tudásbázis (Kiwix): " + kn.start())                     # W3.4: kiwix-serve külön folyamatként, csak 127.0.0.1
        except Exception as e:
            print(f"Tudásbázis (Kiwix): nem indult ({type(e).__name__})")
    if background:
        srv.app.attach_shell()                 # W4.1: Windows-értesítés a tálcán át
        threading.Thread(target=_phone_names, args=(srv.app,), daemon=True).start()     # 4.01: telefon a tálcás magon is
    if alfred.bus:
        color = sys.stdout.isatty()
        alfred.bus.subscribe(lambda ev: (lambda l: print(l, flush=True) if l else None)(render(ev, color)))
    print(f"Alfréd {__version__} – webes felület, rendszerellenőrzés…")
    from .terminal import autofollow
    af = autofollow(alfred)
    if af:
        print("Sherlock: " + af)
    print(health.format_report(health.run_checks(alfred, deep=not quick)))
    if phone:
        from . import phone as ph
        p = srv.port
        fq = next((n for n in names if "." in n), names[0] if names else "")
        short = (f"https://{fq}" if fq else f"http://127.0.0.1:{p}") if serve else (f"http://{names[0]}:{p}" if names else f"http://{host}:{p}")
        print("\n📱 TELEFONRÓL (a telefonon a Tailscale legyen bekapcsolva):")
        print(f"   cím: {short}")
        print(f"   PIN: {pin}   (telefononként egyszer kell; utána bejelentkezve marad)")
        if serve:
            print(f"   (a Tailscale Serve továbbítja a 127.0.0.1:{p} felé; ha még nem fut: tailscale serve --bg {p})")
        elif names:
            print(f"   ha a név nem működik: http://{host}:{p}")
        qr = ph.qr_text(short if serve else f"http://{host}:{p}")
        if qr:
            print(qr)
        else:
            print("   (QR-kódhoz: sudo apt install qrencode)")
        print("A géped böngészőjében: " + srv.url)
    elif background:
        print(f"\nHáttér mód: http://{host}:{srv.port} (a tálca nyitja meg; a token nem kerül a naplóba)")
    else:
        print("\nNyisd meg a böngészőben (a link titkos tokent tartalmaz, ne oszd meg):\n  " + srv.url)
    print("Bezárás mentéssel: Ctrl-C, vagy írd a felületen: end")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print()
    finally:
        msg = alfred.shutdown()
        if msg:
            print(msg)
    return 0


def _phone_names(app, info=None):
    """4.01: ha fut a Tailscale, a gép Tailscale-nevei bekerülnek az engedett Host-ok közé (PIN-nel védve)."""
    try:
        from . import phone as ph
        if info is None:
            exe = ph.find_exe()
            if not exe:
                return False
            info, _ = ph.tailscale_info(exe=exe)
        return bool(info) and app.enable_phone(info.get("names") or [])
    except Exception:
        return False


def _wire_kb_download(alfred, dl):
    """W3.4b: a letöltés játék / teljes képernyő alatt és akkun szünetel; keret a beállításból; audit."""
    def gate():
        pm = getattr(alfred, "power", None)
        if pm is None:
            return None
        if pm.port.user_state() in ("game", "fullscreen", "presentation"):
            return "játék / teljes képernyő – utána folytatódik"
        if pm.port.power().get("ac") is False:
            return "akkun – töltőre téve folytatódik"
        return None
    dl.gate = gate
    st = getattr(alfred, "settings", None)
    if st is not None:
        dl.quota_gb = lambda: int(st.get("knowledge.quota_gb"))
    dl.audit = lambda ev, data: alfred.store.audit(ev, data, "system")


def _proc_overview(pr) -> dict:
    """W11: a Beszerzés oldal adatai – számok kódból, a beszállítói szöveg nem kerül HTML-be (textContent)."""
    from decimal import Decimal
    orders = pr.orders("mind")
    st = pr.status_summary(7)
    rfqs = []
    for r in pr.db.execute("SELECT * FROM rfqs ORDER BY id DESC LIMIT 10").fetchall():
        n = pr.db.execute("SELECT COUNT(*) FROM offers WHERE rfq_id=?", (r["id"],)).fetchone()[0]
        rfqs.append({"number": r["number"], "item": r["item"], "qty": r["qty"], "due": r["due"], "offers": n, "created": r["created"][:10]})
    pick = lambda o: {"number": o["number"], "supplier": o["supplier"], "due": o["due"], "status": o["status"], "late": o["late"],
                      "late_days": o["late_days"], "total": str(Decimal(o["total"]).quantize(Decimal("1"))), "currency": o["currency"],
                      "items": len(o["items"]), "first": (o["items"][0]["name"] if o["items"] else ""), "file": bool(o.get("file"))}
    return {"orders": [pick(o) for o in orders[:200]],
            "suppliers": [{"id": s["id"], "name": s["name"], "email": s["email"], "lang": s["lang"], "currency": s["currency"],
                           "lead_days": s["lead_days"]} for s in pr.suppliers()[:200]],
            "rfqs": rfqs,
            "stats": {"open": len(st["open"]), "late": len(st["late"]), "coming": len(st["coming"]), "arrived": len(st["arrived"]),
                      "spend": str(st["spend"].quantize(Decimal("1")))}}


def _onboarding_path(a) -> list:
    """W11 (Jarvis-videó: rétegenként épülő asszisztens) – szintenként: kész-e, mi a részlet, mi a következő lépés."""
    tb = a.toolbox
    st = getattr(a, "settings", None)
    g = (lambda k: st.get(k)) if st is not None else (lambda k: tb.sget(k))
    out = []
    try:
        model_ok = bool(a.llm is not None and a.llm.available())
    except Exception:
        model_ok = False
    name = g("user.name")
    out.append({"id": "alap", "title": "Alap", "ok": model_ok and bool(name),
                "detail": ("modell elérhető" if model_ok else "a helyi modell nem érhető el") + (f" · megszólítás: {name}" if name else " · nincs megszólítás"),
                "next": "" if model_ok and name else ("Ollama indítása (menu 7: iGPU)" if not model_ok else "Varázsló: név megadása"),
                "action": "wizard" if not name else ""})
    ig = getattr(tb, "integrations", None)
    sts = {x["adapter"]: x for x in (ig.status() if ig else [])}
    mail_ok = bool(sts.get("mail", {}).get("enabled"))
    cal_ok = bool(sts.get("ical", {}).get("enabled") or sts.get("caldav", {}).get("enabled"))
    out.append({"id": "levél", "title": "Levél és naptár", "ok": mail_ok and cal_ok,
                "detail": f"levelezés: {'be' if mail_ok else 'nincs'} · naptár: {'be' if cal_ok else 'nincs'}",
                "next": "" if mail_ok and cal_ok else "Gépház → Integrációk", "action": "settings"})
    pr = getattr(tb, "procurement", None)
    ns = len(pr.suppliers()) if pr else 0
    no = len(pr.orders("mind")) if pr else 0
    comp = g("company.name")
    out.append({"id": "beszerzés", "title": "Beszerzés", "ok": bool(ns and no and comp),
                "detail": f"{ns} beszállító · {no} rendelés · cégnév: {comp or 'nincs'}",
                "next": "" if ns and no and comp else ("Varázsló: beszállítói interjú" if not comp or not ns else "Rendelések betöltése Excelből (Beszerzés oldal)"),
                "action": "wizard" if not comp or not ns else "buy"})
    v = getattr(tb, "voice", None)
    vs = v.status() if v else {"stt": False, "tts": False}
    out.append({"id": "hang", "title": "Hang", "ok": bool(vs.get("stt") and vs.get("tts")),
                "detail": f"beszédfelismerés: {'kész' if vs.get('stt') else 'nincs'} · felolvasás: {'kész' if vs.get('tts') else 'nincs'}",
                "next": "" if vs.get("stt") and vs.get("tts") else "menu.cmd → 9 (Hang telepítése)", "action": ""})
    seen = a.store.get_setting("phone.last_seen", "")
    out.append({"id": "telefon", "title": "Telefon", "ok": bool(seen), "detail": f"utoljára telefonról: {seen}" if seen else "még nem nyitottad meg telefonról",
                "next": "" if seen else "tálca → Telefon: cím és PIN (vagy menu.cmd → 5), majd a cím a telefonon", "action": ""})
    kn = getattr(tb, "knowledge", None)
    nz = len(kn.list()) if kn else 0
    inst = bool(kn and kn.server_exe())
    out.append({"id": "tudás", "title": "Tudásbázis", "ok": inst and nz > 0, "detail": f"Kiwix: {'telepítve' if inst else 'nincs'} · {nz} tudásbázis",
                "next": "" if inst and nz else ("menu.cmd → K" if not inst else "Tudásbázisok → Kijelöltek letöltése"), "action": "kb"})
    try:
        models = [m.get("name", "") if isinstance(m, dict) else str(m) for m in (a.llm.models() or [])] if a.llm is not None else []
    except Exception:
        models = []
    sm = g("steve.model")
    code_ok = any(str(m).startswith(sm.split(":")[0]) for m in models) if sm else False
    out.append({"id": "kód", "title": "Kódolás (Steve)", "ok": code_ok, "detail": f"kódmodell: {sm if code_ok else 'nincs letöltve'}",
                "next": "" if code_ok else "menu.cmd → C", "action": ""})
    return out
