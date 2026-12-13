"""5.0 terv-lezárás: mérések (modellmérés → modellválasztás, akku, hang, saját használat) és ügynök-varázsló 2.0."""
import os
import tempfile
import unittest
from datetime import datetime, timedelta

from alfred.measure50 import Measure
from alfred.registry import AgentSpec, validate_spec, MAX_AGENT_TOOLS
from alfred.router_w50 import w50_rules
from alfred.store import Store
from alfred.text import fold
from tests.helpers import make, Clock


class ModelLLM:
    """Modellenként más válasz és más „idő”."""
    def __init__(self, answers, timer):
        self.model, self.answers, self.timer = "qwen3:8b", answers, timer

    def chat(self, messages, max_tokens=None, **kw):
        a = self.answers[self.model]
        if a is None:
            raise RuntimeError("nem fut")
        self.timer.t += {"gyors:1b": 0.5, "jo:4b": 1.0, "hibas:2b": 0.7}.get(self.model, 2.0)
        return a

    def models(self):
        return list(self.answers) + ["bge-m3"]


class T:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def meas(clock=None, sget=None, timer=None):
    clock = clock or Clock()
    st = Store(":memory:", clock)
    return Measure(st, clock, sget or (lambda k: ""), timer or T()), st, clock


class BenchTests(unittest.TestCase):
    def test_bench_picks_fewest_errors_and_restores_model(self):
        tm = T()
        m, st, _ = meas(timer=tm)
        llm = ModelLLM({"gyors:1b": "Ez egy  hibás , szöveg ,", "jo:4b": "Rendben, ez jó.", "hibas:2b": None}, tm)
        rows = m.bench(llm, llm.models())
        self.assertEqual([r["model"] for r in rows], ["gyors:1b", "jo:4b", "hibas:2b"])       # a bge-m3 kimarad
        self.assertEqual(llm.model, "qwen3:8b")
        self.assertEqual(rows[2]["fails"], 5)
        self.assertGreater(rows[0]["errors"], rows[1]["errors"])
        self.assertEqual(m.best(), "jo:4b")
        self.assertEqual(m.best(["gyors:1b"]), "gyors:1b")                                    # csak telepítettből
        self.assertEqual(rows[1]["avg_ms"], 1000)

    def test_auto_choice_only_when_enabled(self):
        tm = T()
        flags = {"model.auto": "0"}
        m, st, _ = meas(sget=lambda k: flags.get(k, ""), timer=tm)
        llm = ModelLLM({"jo:4b": "Rendben.", "gyors:1b": "x  ,y"}, tm)
        m.bench(llm, llm.models())
        self.assertEqual(m.apply_choice(llm, llm.models), "")
        self.assertEqual(llm.model, "qwen3:8b")
        flags["model.auto"] = "1"
        old = os.environ.pop("ALFRED_MODEL", None)
        try:
            self.assertEqual(m.apply_choice(llm, llm.models), "jo:4b")
            self.assertEqual(llm.model, "jo:4b")
            os.environ["ALFRED_MODEL"] = "kezi:1b"
            llm.model = "kezi:1b"
            self.assertEqual(m.apply_choice(llm, llm.models), "")                            # a környezeti változó erősebb
            self.assertEqual(llm.model, "kezi:1b")
        finally:
            os.environ.pop("ALFRED_MODEL", None)
            if old is not None:
                os.environ["ALFRED_MODEL"] = old

    def test_no_chat_model(self):
        m, *_ = meas()
        with self.assertRaises(ValueError):
            m.bench(ModelLLM({}, T()), ["bge-m3", "nomic-embed-text", "qwen2.5vl:7b"])


class BatteryVoiceUsageTests(unittest.TestCase):
    def test_battery_rate_and_throttle(self):
        clock = Clock()
        m, st, _ = meas(clock)
        state = {"pct": 90, "ac": False, "us": "normal"}
        m.power_port = lambda: {"battery_pct": state["pct"], "ac": state["ac"]}
        m.user_state = lambda: state["us"]
        self.assertTrue(m.battery_sample())
        self.assertFalse(m.battery_sample())                    # 10 percen belül nincs új minta
        for _ in range(6):                                      # 1 óra akkun: 2%/10 perc
            clock.t += timedelta(minutes=10)
            state["pct"] -= 2
            self.assertTrue(m.battery_sample())
        r = m.battery_report()
        self.assertEqual(r["rate"], 12.0)
        self.assertAlmostEqual(r["runtime_h"], 8.3)
        clock.t += timedelta(hours=3)                       # alvás utáni ugrás nem számít
        state["pct"] -= 30
        m.battery_sample()
        self.assertEqual(m.battery_report()["rate"], 12.0)

    def test_no_battery_no_sample(self):
        m, *_ = meas()
        m.power_port = lambda: {"battery_pct": None, "ac": True}
        self.assertFalse(m.battery_sample())
        m.power_port = None
        self.assertFalse(m.battery_sample())

    def test_voice_timing_wrapper(self):
        tm = T()
        m, *_ = meas(timer=tm)

        class V:
            def transcribe(self, wav):
                tm.t += 1.5
                return "szia"

            def speak(self, text):
                tm.t += 0.25
                return b"RIFF"
        v = V()
        m.wrap_voice(v)
        m.wrap_voice(v)                                         # kétszer becsomagolva sem mér duplán
        self.assertEqual(v.transcribe(b""), "szia")
        v.speak("x")
        r = m.voice_report()
        self.assertEqual((r["stt"]["n"], r["stt"]["median"]), (1, 1500))
        self.assertEqual(r["tts"]["median"], 250)

    def test_usage_two_days_without_error_is_ready(self):
        clock = Clock()
        m, st, _ = meas(clock)
        m.note_version("win-5.10")
        st.add_trace({"text": "szia", "kind": "chat"})
        self.assertFalse(m.usage("win-5.10")["ready"])
        clock.t += timedelta(days=1)
        st.add_trace({"text": "mi újság", "kind": "chat"})
        u = m.usage("win-5.10")
        self.assertEqual((u["days"], u["errors"], u["ready"]), (2, 0, True))
        st.add_trace({"text": "hiba", "kind": "chat", "ok": False})
        self.assertFalse(m.usage("win-5.10")["ready"])
        self.assertIn("még nem kész", m.report_text("win-5.10"))
        self.assertFalse(m.usage("win-9.99")["ready"])

    def test_report_text_empty(self):
        m, *_ = meas()
        t = m.report_text("win-5.10")
        for s in ("Modellmérés: még nem volt", "Tudástár-minőség", "Hang: még nincs minta", "Akku: nincs minta"):
            self.assertIn(s, t)


class WiringTests(unittest.TestCase):
    def test_tools_and_routes(self):
        a, llm, *_ = make()
        self.assertIn("model.bench", a.toolbox.tools)
        self.assertIn("measure.report", a.toolbox.tools)
        r = a.handle("mérések")
        self.assertIn("Mérések összesítője", r.text)
        for s, want in (("mérd meg a modelleket", "model.bench"), ("Banner, mérések", "measure.report"),
                        ("kész-e a kiadás?", "measure.report"), ("mennyit bír az akku", "measure.report")):
            route = w50_rules(s, fold(s))
            self.assertEqual(route.name if route else None, want, s)

    def test_banner_roster_within_limit(self):
        from alfred.roster import ROSTER
        b = next(x for x in ROSTER if x.id == "banner")
        self.assertIn("model.bench", b.tools)
        self.assertLessEqual(len(b.tools), 15)


class WizardTests(unittest.TestCase):
    def run_wiz(self, a, steps):
        r = None
        for s in steps:
            r = a.handle(s)
        return r

    def test_suggestions_offered_and_accepted(self):
        d = tempfile.mkdtemp()
        a, *_ = make(agents_dir=d)
        r = self.run_wiz(a, ["új ügynök", "jegyzo", "jegyzetek keresése és rendezése", "receptkönyv, főzőcske"])
        self.assertIn("Javaslat a leírás alapján", r.text)
        sug = a.wizard["data"]["_suggest"]
        self.assertTrue(any(t.startswith("note.") for t in sug), sug)
        self.assertFalse([t for t in sug if t.startswith("oracle.") or a.toolbox.tools[t].risk not in ("read", "write")])
        self.run_wiz(a, ["javasolt"])
        self.assertEqual(a.wizard["data"]["tools"], sug)
        r = self.run_wiz(a, ["-"])
        self.assertIn(f"/{MAX_AGENT_TOOLS}", r.text)
        self.assertIn("önteszt rendben", a.handle("igen").text)

    def test_copy_tools_from_agent_and_limit(self):
        a, *_ = make()
        self.run_wiz(a, ["új ügynök", "naptaros", "naptár kezelése", "naptár, időpont"])
        self.run_wiz(a, ["mint chronos"])
        self.assertTrue(a.wizard["data"]["tools"])
        self.assertLessEqual(len(a.wizard["data"]["tools"]), MAX_AGENT_TOOLS)
        a.handle("mégse")
        self.run_wiz(a, ["új ügynök", "sokeszkoz", "sok minden", "sok, minden"])
        many = ", ".join(sorted(n for n, t in a.toolbox.tools.items() if t.risk == "read")[:16])
        r = a.handle(many)
        self.assertIn("legfeljebb 15", r.text)
        self.assertEqual(a.wizard["step"], "tools")
        self.assertIn("Nincs ilyen ügynök", a.handle("mint senki").text)

    def test_validate_spec_caps_tools(self):
        a, *_ = make()
        tools = sorted(a.toolbox.tools)[:16]
        errs = validate_spec(AgentSpec("tizenhat", "tizenhat eszköz", ["teszt"], "", tools), a.toolbox)
        self.assertTrue(any("legfeljebb 15" in e for e in errs))

    def test_edit_existing_custom_agent(self):
        d = tempfile.mkdtemp()
        a, *_ = make(agents_dir=d)
        self.run_wiz(a, ["új ügynök", "recept", "receptek keresése", "recept, főzés", "semmi", "-", "igen"])
        self.assertIn("recept", a.registry.agents)
        r = a.handle("szerkeszd a recept ügynököt")
        self.assertIn("Leírás – most: receptek keresése", r.text)
        r = self.run_wiz(a, ["receptek keresése és ajánlása", "-", "note.search", "-"])
        self.assertIn("Mentsem a változást?", r.text)
        self.assertIn("note.search", r.text)
        self.assertIn("frissítettem", a.handle("igen").text)
        spec = a.registry.agents["recept"]
        self.assertEqual(spec.description, "receptek keresése és ajánlása")
        self.assertEqual(spec.keywords, ["recept", "főzés"])
        self.assertEqual(spec.tools, ["note.search"])
        self.assertIn("note.search", open(os.path.join(d, "recept.toml"), encoding="utf-8").read())

    def test_edit_rejects_builtin_and_unknown(self):
        a, *_ = make()
        self.assertIn("Melyik egyéni ügynököt", a.handle("szerkeszd a pepper ügynököt").text)
        self.assertIsNone(a.wizard)
        self.assertIn("Melyik egyéni ügynököt", a.handle("ügynök szerkesztése").text)

    def test_edit_cancel_keeps_old(self):
        d = tempfile.mkdtemp()
        a, *_ = make(agents_dir=d)
        self.run_wiz(a, ["új ügynök", "utazo", "utazás tervezése", "utazás, szállás", "semmi", "-", "igen"])
        a.handle("módosítsd az utazo ügynököt")
        a.handle("valami más")
        self.assertIn("minden maradt", a.handle("mégse").text)
        self.assertEqual(a.registry.agents["utazo"].description, "utazás tervezése")


class RestoreTests(unittest.TestCase):
    """5.0 W4.4: pendrive-os visszaállítás – titkosított mentés → épség, napló-lánc → csere, a régi félre."""
    def setUp(self):
        from alfred.ultron import Ultron, MARKER
        self.root = tempfile.mkdtemp()
        self.usb = os.path.join(self.root, "usb")
        os.makedirs(self.usb)
        open(os.path.join(self.usb, MARKER), "w").close()
        self.home = os.path.join(self.root, "home")
        os.makedirs(self.home)
        with open(os.path.join(self.home, "data.key"), "w") as f:
            f.write('{"rec": "x"}')
        self.src_db = os.path.join(self.root, "forras.db")
        self.clock = Clock()
        st = Store(self.src_db, self.clock)
        st.add_task("visszaállítandó feladat")
        st.audit("teszt", {"a": 1})
        a, *_ = make()

        class Sec:
            def get(self, k):
                return "nagyontitkos" if k == "backup.password" else None
        ul = Ultron(st, a.toolbox, self.clock, drives=lambda: [self.usb])
        ul.secrets, ul.home = Sec(), self.home
        ul.usb_backup()
        st.db.close()
        md = os.path.join(self.usb, "AlfredMentes")
        self.amb = os.path.join(md, next(f for f in os.listdir(md) if not f.endswith(".key.amb")))
        self.assertTrue(os.path.exists(self.amb[:-4] + ".key.amb"))

    def test_restore_to_new_machine(self):
        from alfred.restore import restore
        data, home = os.path.join(self.root, "uj", "data"), os.path.join(self.root, "uj", "home")
        r = restore(self.amb, "nagyontitkos", data, home, self.clock)
        self.assertEqual(r["tasks"], 1)
        self.assertEqual(r["saved"], "")
        self.assertIn("helyreállítási kóddal", r["key"])
        self.assertEqual(open(os.path.join(home, "data.key")).read(), '{"rec": "x"}')
        st = Store(os.path.join(data, "alfred.db"), self.clock)
        self.assertEqual(st.list_tasks()[0]["title"], "visszaállítandó feladat")
        st.db.close()

    def test_existing_db_is_set_aside_and_key_not_overwritten(self):
        from alfred.restore import restore
        data = os.path.join(self.root, "data")
        os.makedirs(data)
        st = Store(os.path.join(data, "alfred.db"), self.clock)
        st.add_task("mostani")
        st.db.close()
        r = restore(self.amb, "nagyontitkos", data, self.home, self.clock)
        self.assertTrue(os.path.exists(r["saved"]))
        old = Store(r["saved"], self.clock)
        self.assertEqual(old.list_tasks()[0]["title"], "mostani")
        old.db.close()
        self.assertTrue(os.path.exists(os.path.join(self.home, "data.key.mentesbol")))

    def test_wrong_password_and_bad_files_change_nothing(self):
        from alfred.restore import restore, RestoreError
        from alfred.ultron import encrypt_backup
        data = os.path.join(self.root, "data2")
        with self.assertRaises(RestoreError):
            restore(self.amb, "rosszjelszo", data, self.home)
        self.assertFalse(os.path.exists(os.path.join(data, "alfred.db")))
        other = os.path.join(self.root, "idegen.db")
        import sqlite3
        c = sqlite3.connect(other)
        c.execute("CREATE TABLE x(a)")
        c.commit()
        c.close()
        encrypt_backup(other, os.path.join(self.root, "idegen.amb"), "nagyontitkos")
        with self.assertRaisesRegex(RestoreError, "nem Alfréd"):
            restore(os.path.join(self.root, "idegen.amb"), "nagyontitkos", data, self.home)
        with self.assertRaises(RestoreError):
            restore(os.path.join(self.root, "nincs.txt"), "nagyontitkos", data, self.home)

    def test_tampered_audit_chain_refused(self):
        from alfred.restore import restore, RestoreError
        from alfred.ultron import encrypt_backup
        import sqlite3
        bad = os.path.join(self.root, "rossz.db")
        st = Store(bad, self.clock)
        st.audit("eredeti", {"x": 1})
        st.db.close()
        c = sqlite3.connect(bad)
        c.execute("DROP TRIGGER IF EXISTS audit_no_update")
        c.execute("UPDATE audit SET detail='{\"x\": 2}'")
        c.commit()
        c.close()
        encrypt_backup(bad, os.path.join(self.root, "rossz.amb"), "nagyontitkos")
        with self.assertRaisesRegex(RestoreError, "hash-lánc"):
            restore(os.path.join(self.root, "rossz.amb"), "nagyontitkos", os.path.join(self.root, "d3"), self.home)


class ShellKitTests(unittest.TestCase):
    ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    def read(self, *p):
        return open(os.path.join(self.ROOT, *p), encoding="utf-8-sig").read()

    def test_menu_and_ps_restore_mode(self):
        self.assertIn('-Mod Visszaallitas', self.read("menu.cmd"))
        ps = self.read("alfred-win.ps1")
        self.assertRegex(ps, r"ValidateSet\([^)]*'Visszaallitas'")
        self.assertIn("-m alfred.restore", ps)
        self.assertIn("api/shell/quit", ps[ps.index("if ($Mod -eq 'Visszaallitas')"):])
        self.assertIn("installer\\ellenorzes.cmd", ps)
        self.assertIn("ollama-modellek", ps)

    def test_pendrive_checker_verifies_hash_before_start(self):
        c = self.read("installer", "ellenorzes.cmd")
        self.assertIn("certutil -hashfile", c)
        self.assertLess(c.index("ELTERES"), c.index('start "" "%EXE%"'))
        self.assertIn("/XC /XN /XO", c)                          # meglévő modellfájlt nem ír felül
        self.assertIn("helyreallitas", self.read("installer", "TELEPITES-PENDRIVEROL.txt"))


if __name__ == "__main__":
    unittest.main()
