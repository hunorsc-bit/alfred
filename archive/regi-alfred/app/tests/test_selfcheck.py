"""Önellenőrzés (alfred.selfcheck): minden eszköz, minden ügynök és az ügynökök közti kommunikáció – minden futáskor.

Ez a teszt a fejlesztéssel párhuzamosan fut (helyben, a GitHub Tesztek és a Kiadás munkafolyamatban): ha egy új vagy
módosított eszköz programhibára fut, rossz ügynökhöz kerül, vagy megszakad a kommunikáció, itt bukik el.
"""
import json
import os
import socket
import subprocess
import tempfile
import unittest

from alfred import selfcheck as S
from alfred.roster import ROSTER


class SelfCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = S.run()

    def _items(self, check):
        return [it for it in self.res["items"] if it["check"] == check]

    def test_no_errors_anywhere(self):
        self.assertEqual([], [f"{it.get('agent', '')} | {it.get('ex', '')} | {it['text']}" for it in self.res["errors"]])

    def test_every_catalog_sentence_ran(self):
        from alfred.commands import CATALOG
        self.assertEqual(len(self._items("parancs")), len(CATALOG))
        self.assertGreater(self.res["count"].get(S.OK, 0), 250)

    def test_every_awake_agent_is_reached_and_sleeper_has_nothing(self):
        reach = {it["agent"]: it for it in self._items("ügynök") if it.get("agent")}
        for ag in ROSTER:
            if ag.active and ag.tools:
                self.assertEqual(reach[ag.id]["status"], S.OK, reach[ag.id]["text"])
            if not ag.active:
                self.assertIn("alszik", reach[ag.id]["text"])

    def test_communication_channels(self):
        txt = " ".join(it["text"] for it in self._items("kommunikáció") if it["status"] == S.OK)
        for k in ("koordinátor-átadás", "eseménybusz", "közös memória", "pénzügyi emléket csak", "lánc:"):
            self.assertIn(k, txt)

    def test_sample_files_run_through_file_tools(self):
        smp = self._items("mintafájl")
        self.assertGreaterEqual(len(smp), 25)
        self.assertTrue(all(it["status"] == S.OK for it in smp), [it for it in smp if it["status"] != S.OK])
        self.assertTrue(all("<minta>" in it["ex"] or "minta" not in it["ex"] for it in smp))   # helyi útvonal nem kerül a jelentésbe

    def test_external_and_destructive_stop_at_the_gate(self):
        risky = [it for it in self._items("parancs") if it["risk"] in ("external", "destructive")]
        self.assertGreater(len(risky), 20)
        for it in risky:
            self.assertIn(it["status"], (S.APPROVAL, S.PRE), it)
        self.assertTrue(any(it["status"] == S.APPROVAL for it in risky))

    def test_report_text(self):
        t = S.report(self.res)
        self.assertIn("Önellenőrzés", t)
        self.assertIn("HIBA 0", t)


class Sandbox(unittest.TestCase):
    def test_blocks_and_restores(self):
        cwd, home = os.getcwd(), os.environ.get("HOME")
        orig = (socket.socket.connect, subprocess.run, tempfile.tempdir)
        with S.sandbox() as tmp:
            self.assertEqual(os.path.realpath(os.getcwd()), os.path.realpath(tmp))
            with self.assertRaises(OSError):
                subprocess.run(["echo", "x"])
            with self.assertRaises(OSError):
                socket.create_connection(("example.com", 443))
            self.assertEqual(tempfile.tempdir, tmp)
        self.assertFalse(os.path.exists(tmp))
        self.assertEqual((socket.socket.connect, subprocess.run, tempfile.tempdir), orig)
        self.assertEqual(os.getcwd(), cwd)
        self.assertEqual(os.environ.get("HOME"), home)

    def test_cli_writes_json(self):
        p = os.path.join(tempfile.mkdtemp(), "e.json")
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(S.main(["--json", p]), 0)
        self.assertIn("HIBA 0", out.getvalue())
        with open(p, encoding="utf-8") as f:
            self.assertEqual(json.load(f)["errors"], [])


class Menu(unittest.TestCase):
    ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    def test_menu_entry_and_ps_mode(self):
        menu = open(os.path.join(self.ROOT, "menu.cmd"), encoding="utf-8").read()
        ps = open(os.path.join(self.ROOT, "alfred-win.ps1"), encoding="utf-8-sig").read()
        self.assertIn("-Mod Onellenorzes", menu)
        self.assertRegex(ps, r"ValidateSet\([^)]*'Onellenorzes'")
        self.assertIn("'-m', 'alfred.selfcheck'", ps[ps.index("if ($Mod -eq 'Onellenorzes')"):])


class Regressions(unittest.TestCase):
    """Az önellenőrzés által talált hibák."""

    def test_text_result_from_office_tool_is_a_reply_not_a_crash(self):
        # Jerome/Ultron „nem végezhető el: …” szöveget ad vissza → régen TypeError („Hiba történt”)
        from tests.helpers import make
        a, *_ = make()
        def fail(vk):                                     # platformfüggetlen: a billentyű OSError-t dob (mint a homokozóban)
            raise OSError("teszt")
        a.toolbox.jerome._keypress = fail
        r = a.handle("következő szám")
        self.assertNotIn("Hiba történt", r.text)
        self.assertTrue(r.text.startswith("Nem végezhető el"))
        tr = a.store.traces(1)[0]
        self.assertTrue(tr["ok"])

    def test_flow_step_with_text_result(self):
        from alfred.tools import Tool
        from tests.helpers import make
        a, *_ = make()
        a.toolbox.add(Tool("selfcheck.text", "szöveges eredmény", "read", {}, lambda: "nem végezhető el: teszt"))
        d = tempfile.mkdtemp()
        a.toolbox.flows.dir = d
        with open(os.path.join(d, "t.json"), "w", encoding="utf-8") as f:
            json.dump({"name": "szoveges", "steps": [{"tool": "selfcheck.text", "args": {}}, {"tool": "time.now", "args": {}}]}, f)
        r = a._flow_run("szoveges")
        self.assertIn("Lánc kész", r.text)
        self.assertIn("nem végezhető el: teszt", r.text)

    def test_invoice_pdf_without_pdftotext(self):
        # a Legion Gón nincs pdftotext: a számla-PDF-et a beépített pdfminer olvassa
        import shutil
        from alfred import finance
        d = tempfile.mkdtemp()
        p = os.path.join(d, "szamla.pdf")
        S.sample_pdf(p, ["SZAMLA", "Brutto: 6858 Ft"])
        orig = shutil.which
        shutil.which = lambda n, *a, **k: None if n == "pdftotext" else orig(n, *a, **k)
        try:
            self.assertIn("6858", finance.extract_text(p))
        finally:
            shutil.which = orig

    def test_classify_is_accent_insensitive(self):
        from alfred.docops import classify
        self.assertEqual(classify("SZAMLA Adoszam Brutto Fizetesi hatarido")[0]["class"], "számla")

    def test_notebook_hint_names_a_working_command(self):
        from tests.helpers import make
        a, *_ = make()
        r = a.handle("foglald össze a nincsilyen füzetet")
        self.assertNotIn("új füzet:", r.text)
        self.assertIn("füzetbe:", r.text)


if __name__ == "__main__":
    unittest.main()
