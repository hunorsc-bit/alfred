"""5.0 mérések (W7 lezárása): modellmérés → modellválasztás, akkunapló, hangidők, saját használat napjai, összesítő.

- Modellmérés (`model.bench`): a telepített csevegőmodelleken lefut ugyanaz a magyar feladatsor (a `polish.TESTS`
  első öt feladata); mérjük a szabályalapú magyar hibaszámot és a válaszidőt. Az eredmény a gépen marad.
- Modellválasztás: ha a Gépházban be van kapcsolva a „model.auto”, a csevegés a mérésben legjobb modellel megy
  (kevesebb hiba; egyenlőségnél a gyorsabb). Alapból KI – a választás csak akkor változik, ha te bekapcsolod.
  Ha az ALFRED_MODEL környezeti változó be van állítva, az erősebb.
- Akkunapló: 10 percenként egy minta (töltöttség, töltő, állapot); a jelentés akkus szakaszokból számol %/órát.
- Hangidők: a beszédfelismerés és a felolvasás ideje (ms) – a hangfájl tartalma nem kerül sehova.
- Saját használat: a futó verzió első indulása óta hány különböző napon használtad és hány kérés hibázott.
  A terv szerint egy kiadás akkor kész, ha két nap saját használat hiba nélkül telt el (és a tesztek zöldek).
Pénzügyi és személyes adat nem kerül a mérésekbe; csak számok és modellnevek.
"""
import json
import os
import statistics
import time
from datetime import datetime, timedelta

SCHEMA = """
CREATE TABLE IF NOT EXISTS meas_bench(id INTEGER PRIMARY KEY, ts TEXT NOT NULL, model TEXT NOT NULL, tasks INTEGER NOT NULL,
  errors INTEGER NOT NULL, fails INTEGER NOT NULL, avg_ms INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS meas_battery(id INTEGER PRIMARY KEY, ts TEXT NOT NULL, pct INTEGER, ac INTEGER, state TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS meas_voice(id INTEGER PRIMARY KEY, ts TEXT NOT NULL, kind TEXT NOT NULL, ms INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS meas_install(version TEXT PRIMARY KEY, first_seen TEXT NOT NULL);
"""
BENCH_TASKS = 5
CHAT_SKIP = ("embed", "bge", "nomic", "minilm", "vl", "vision", "llava")      # nem csevegőmodell
BATTERY_EVERY = timedelta(minutes=10)
KEEP_DAYS = 30
READY_DAYS = 2


def _iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%S")


class Measure:
    def __init__(self, store, clock=datetime.now, settings_get=lambda k: "", timer=time.monotonic):
        self.store, self.clock, self.sget, self.timer = store, clock, settings_get, timer
        self.db = store.db
        for stmt in SCHEMA.strip().split(";"):
            if stmt.strip():
                self.db.execute(stmt)
        self.db.commit()
        self.power_port = None          # fn() -> {"ac", "battery_pct"} – a terminal köti be
        self.user_state = None          # fn() -> "normal" | "game" | ...

    # ---------------------------------------------------------------- modellmérés
    @staticmethod
    def chat_models(names) -> list:
        return [n for n in (names or []) if not any(s in n.lower() for s in CHAT_SKIP)]

    def bench(self, llm, models, tasks=None) -> list:
        from . import polish
        tasks = list(tasks or polish.TESTS[:BENCH_TASKS])
        models = self.chat_models(models)
        if not models:
            raise ValueError("nincs mérhető csevegőmodell telepítve")
        orig, out = llm.model, []
        try:
            for m in models[:6]:
                llm.model = m
                errs = fails = 0
                times = []
                for task in tasks:
                    t0 = self.timer()
                    try:
                        raw = llm.chat([{"role": "system", "content": "Válaszolj magyarul, röviden."},
                                        {"role": "user", "content": task}], max_tokens=300) or ""
                    except Exception:
                        fails += 1
                        continue
                    times.append(int((self.timer() - t0) * 1000))
                    errs += polish.score(raw)["összesen"]
                row = {"model": m, "tasks": len(tasks), "errors": errs, "fails": fails,
                       "avg_ms": int(statistics.mean(times)) if times else 0}
                self.db.execute("INSERT INTO meas_bench(ts,model,tasks,errors,fails,avg_ms) VALUES(?,?,?,?,?,?)",
                                (_iso(self.clock()), m, row["tasks"], errs, fails, row["avg_ms"]))
                out.append(row)
        finally:
            llm.model = orig
            self.db.commit()
        return out

    def latest_bench(self) -> list:
        since = _iso(self.clock() - timedelta(days=60))
        rows = self.db.execute("SELECT * FROM meas_bench WHERE ts >= ? ORDER BY id DESC", (since,)).fetchall()
        seen, out = set(), []
        for r in rows:
            if r["model"] not in seen:
                seen.add(r["model"])
                out.append(dict(r))
        return out

    def best(self, installed=None) -> str:
        """A mérésben legjobb csevegőmodell: hiba nélkül lefutott, legkevesebb hiba/feladat, egyenlőségnél gyorsabb."""
        rows = [r for r in self.latest_bench() if r["fails"] == 0 and r["tasks"] > 0
                and (installed is None or r["model"] in installed)]
        if not rows:
            return ""
        rows.sort(key=lambda r: (r["errors"] / r["tasks"], r["avg_ms"]))
        return rows[0]["model"]

    def apply_choice(self, llm, installed=None) -> str:
        """Ha a model.auto be van kapcsolva: a csevegőmodell a mért legjobb. Visszaadja az új modellt (vagy "")."""
        if str(self.sget("model.auto") or "0") != "1" or os.environ.get("ALFRED_MODEL"):
            return ""
        try:
            have = installed() if callable(installed) else installed
        except Exception:
            have = None
        m = self.best(have)
        if m and getattr(llm, "model", None) != m:
            llm.model = m
            self.store.audit("model_auto", {"model": m}, "banner")
            return m
        return ""

    # ---------------------------------------------------------------- akku
    def battery_sample(self, force=False) -> bool:
        if self.power_port is None:
            return False
        last = self.db.execute("SELECT ts FROM meas_battery ORDER BY id DESC LIMIT 1").fetchone()
        now = self.clock()
        if last and not force:
            try:
                if now - datetime.fromisoformat(last["ts"]) < BATTERY_EVERY:
                    return False
            except ValueError:
                pass
        try:
            pw = self.power_port() or {}
        except Exception:
            return False
        pct = pw.get("battery_pct")
        if pct is None:
            return False                                   # asztali gép / nincs akku: nincs mit mérni
        st = ""
        try:
            st = (self.user_state() if self.user_state else "") or ""
        except Exception:
            pass
        ac = pw.get("ac")
        self.db.execute("INSERT INTO meas_battery(ts,pct,ac,state) VALUES(?,?,?,?)",
                        (_iso(now), int(pct), None if ac is None else (1 if ac else 0), str(st)[:20]))
        self.db.execute("DELETE FROM meas_battery WHERE ts < ?", (_iso(now - timedelta(days=KEEP_DAYS)),))
        self.db.commit()
        return True

    def battery_report(self, days=7) -> dict:
        since = _iso(self.clock() - timedelta(days=days))
        rows = self.db.execute("SELECT ts,pct,ac,state FROM meas_battery WHERE ts >= ? ORDER BY id", (since,)).fetchall()
        drops, hours, game_drops, game_hours = 0.0, 0.0, 0.0, 0.0
        for a, b in zip(rows, rows[1:]):
            if a["ac"] != 0 or b["ac"] != 0:
                continue
            try:
                dt = (datetime.fromisoformat(b["ts"]) - datetime.fromisoformat(a["ts"])).total_seconds() / 3600
            except ValueError:
                continue
            if dt <= 0 or dt > 0.5:                      # kihagyott minta (alvás) – nem számoljuk
                continue
            d = max(0, a["pct"] - b["pct"])
            if a["state"] in ("game", "fullscreen"):
                game_drops, game_hours = game_drops + d, game_hours + dt
            else:
                drops, hours = drops + d, hours + dt
        rate = round(drops / hours, 1) if hours >= 0.5 else None
        grate = round(game_drops / game_hours, 1) if game_hours >= 0.5 else None
        return {"samples": len(rows), "hours": round(hours, 1), "rate": rate, "runtime_h": round(100 / rate, 1) if rate else None,
                "game_rate": grate, "last": dict(rows[-1]) if rows else None}

    # ---------------------------------------------------------------- hang
    def voice_note(self, kind: str, ms: int):
        self.db.execute("INSERT INTO meas_voice(ts,kind,ms) VALUES(?,?,?)", (_iso(self.clock()), kind, int(ms)))
        self.db.execute("DELETE FROM meas_voice WHERE id <= (SELECT MAX(id) FROM meas_voice) - 500")
        self.db.commit()

    def wrap_voice(self, voice):
        """A Voice példány transcribe/speak hívásait időzíti (a hang tartalmát nem nézi)."""
        if voice is None or getattr(voice, "_measured", False):
            return
        for kind, attr in (("stt", "transcribe"), ("tts", "speak")):
            fn = getattr(voice, attr, None)
            if fn is None:
                continue

            def timed(*a, _fn=fn, _kind=kind, **kw):
                t0 = self.timer()
                r = _fn(*a, **kw)
                try:
                    self.voice_note(_kind, int((self.timer() - t0) * 1000))
                except Exception:
                    pass
                return r
            setattr(voice, attr, timed)
        voice._measured = True

    def voice_report(self) -> dict:
        out = {}
        for kind in ("stt", "tts"):
            ms = [r["ms"] for r in self.db.execute("SELECT ms FROM meas_voice WHERE kind=? ORDER BY id DESC LIMIT 100", (kind,))]
            out[kind] = {"n": len(ms), "median": int(statistics.median(ms)) if ms else 0, "max": max(ms) if ms else 0}
        return out

    # ---------------------------------------------------------------- saját használat (kiadás kész-e)
    def note_version(self, version: str):
        self.db.execute("INSERT OR IGNORE INTO meas_install(version,first_seen) VALUES(?,?)", (version, _iso(self.clock())))
        self.db.commit()

    def usage(self, version: str) -> dict:
        r = self.db.execute("SELECT first_seen FROM meas_install WHERE version=?", (version,)).fetchone()
        if not r:
            return {"version": version, "since": "", "days": 0, "turns": 0, "errors": 0, "ready": False}
        since = r["first_seen"]
        rows = self.db.execute("SELECT substr(ts,1,10) AS d, COUNT(*) AS n, SUM(CASE WHEN ok=0 THEN 1 ELSE 0 END) AS e "
                               "FROM traces WHERE ts >= ? GROUP BY d", (since,)).fetchall()
        days = len(rows)
        turns = sum(x["n"] for x in rows)
        errors = sum(x["e"] or 0 for x in rows)
        return {"version": version, "since": since, "days": days, "turns": turns, "errors": errors,
                "ready": days >= READY_DAYS and errors == 0}

    # ---------------------------------------------------------------- összesítő
    def report(self, version: str, kb_db=None) -> dict:
        rep = {"bench": self.latest_bench(), "best": self.best(), "auto": str(self.sget("model.auto") or "0") == "1",
               "battery": self.battery_report(), "voice": self.voice_report(), "usage": self.usage(version), "kb": None}
        if kb_db is not None:
            try:
                r = kb_db.execute("SELECT ts,total,hits FROM kb_qa_runs ORDER BY id DESC LIMIT 1").fetchone()
                if r and r["total"]:
                    rep["kb"] = {"ts": r["ts"], "pct": round(100 * r["hits"] / r["total"]), "total": r["total"]}
            except Exception:
                pass
        return rep

    def report_text(self, version: str, kb_db=None) -> str:
        r = self.report(version, kb_db)
        L = ["Mérések összesítője:"]
        if r["bench"]:
            L.append("• Modellmérés (magyar hibák / feladat, átlagos válaszidő):")
            for b in r["bench"]:
                per = round(b["errors"] / b["tasks"], 1) if b["tasks"] else 0
                L.append(f"   – {b['model']}: {per} hiba, {round(b['avg_ms'] / 1000, 1)} mp" + (f", {b['fails']} sikertelen" if b["fails"] else "")
                         + (" ← legjobb" if b["model"] == r["best"] else ""))
            L.append("   Automatikus modellválasztás: " + ("BE" if r["auto"] else "KI (Gépház → Modellek → model.auto)"))
        else:
            L.append("• Modellmérés: még nem volt – „mérd meg a modelleket”.")
        L.append(f"• Tudástár-minőség: {r['kb']['pct']}% ({r['kb']['total']} kérdés, {r['kb']['ts'][:10]})" if r["kb"]
                 else "• Tudástár-minőség: még nem volt mérés – „mérd meg a tudástár minőségét”.")
        v = r["voice"]
        if v["stt"]["n"] or v["tts"]["n"]:
            L.append(f"• Hang: felismerés medián {v['stt']['median']} ms ({v['stt']['n']} minta), "
                     f"felolvasás medián {v['tts']['median']} ms ({v['tts']['n']} minta).")
        else:
            L.append("• Hang: még nincs minta (a hangparancsok idejét magától méri).")
        bt = r["battery"]
        if bt["rate"]:
            L.append(f"• Akku: {bt['rate']} %/óra akkun ({bt['hours']} óra mérésből) → kb. {bt['runtime_h']} óra üzemidő"
                     + (f"; játék közben {bt['game_rate']} %/óra" if bt["game_rate"] else "") + ".")
        elif bt["samples"]:
            L.append(f"• Akku: {bt['samples']} minta, de még kevés az akkus szakasz (fél óra kell).")
        else:
            L.append("• Akku: nincs minta (töltőn vagy akku nélkül; 10 percenként mintavétel).")
        u = r["usage"]
        if u["since"]:
            L.append(f"• Saját használat ({u['version']}, {u['since'][:10]} óta): {u['days']} nap, {u['turns']} kérés, {u['errors']} hibás → "
                     + ("a kiadás KÉSZ (2 nap hiba nélkül)." if u["ready"] else f"még nem kész (kell: {READY_DAYS} nap hiba nélkül)."))
        return "\n".join(L)


def add_tools(tb, meas: "Measure", llm=None, version=""):
    from .tools import Tool, ToolError

    def t_bench():
        if llm is None or not hasattr(llm, "models"):
            raise ToolError("a méréshez a helyi modell kell (Ollama)")
        try:
            names = llm.models() or []
        except Exception:
            names = []
        try:
            rows = meas.bench(llm, names)
        except ValueError as e:
            raise ToolError(str(e))
        best = meas.best()
        lines = [f"– {r['model']}: {r['errors']} hiba {r['tasks']} feladaton, átlag {round(r['avg_ms'] / 1000, 1)} mp"
                 + (f", {r['fails']} sikertelen" if r["fails"] else "") for r in rows]
        auto = str(meas.sget("model.auto") or "0") == "1"
        changed = meas.apply_choice(llm, names) if auto else ""
        tail = (f"\nA csevegés mostantól ezzel megy: {changed}." if changed else
                (f"\nLegjobb: {best}." + ("" if auto else " Ha ezt szeretnéd használni: Gépház → Modellek → model.auto = 1.")) if best else "")
        return {"text": "Modellmérés (magyar feladatsor, szabály-alapú hibaszám):\n" + "\n".join(lines) + tail}

    def t_report():
        kb = getattr(tb, "kbase", None)
        return {"text": meas.report_text(version, getattr(kb, "db", None))}

    tb.add(Tool("model.bench", "a telepített helyi modellek mérése magyar feladatsoron (hibaszám + válaszidő); a legjobbat ajánlja",
                "write", {}, t_bench))
    tb.add(Tool("measure.report", "a mérések összesítője: modellek, tudástár-minőség, hang, akku, saját használat napjai",
                "read", {}, t_report))
    tb.measure = meas
