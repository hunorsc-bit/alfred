"""U8 (#80): első indítás és üres állapotok – tiszta adatbázissal minden nézet ad teendőt vagy magyarázatot."""
import os
import unittest

from alfred.webui import INDEX_HTML

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def _read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


class EmptyStates(unittest.TestCase):
    def test_inbox_error_not_swallowed(self):
        # a postaláda hibája nem ragad „Betöltés…”-en: hibaüzenet + magyarázat + Újra
        self.assertIn("catch(e){EX.inboxErr=e.message}", INDEX_HTML)
        self.assertIn("EX.inboxErr?h('div',{class:'x-card'},h('p',{},xt('err')+': '+EX.inboxErr)", INDEX_HTML)
        self.assertIn("inbox_what:'Ide gyűlnek az ügynökök értesítései:", INDEX_HTML)

    def test_rad_explains(self):
        self.assertIn("'Ide kerül minden, amihez a jóváhagyásod kell:", INDEX_HTML)

    def test_tasks_first_steps(self):
        self.assertIn("...(D.items.length?[]:[card('',h('p',{},'Még nincs teendőd.')", INDEX_HTML)
        self.assertIn("„új feladat: számla befizetése péntekig”", INDEX_HTML)
        self.assertNotIn("'Nincs ilyen.'", INDEX_HTML)

    def test_notes_and_activity_explain(self):
        self.assertIn("'Még nincs jegyzet. Az „Új jegyzet” gombbal", INDEX_HTML)
        self.assertIn("'Még nincs rögzített tevékenység. Ha kérsz valamit ettől az ügynöktől", INDEX_HTML)


class Wizard(unittest.TestCase):
    def test_wizard_runs_on_first_start(self):
        self.assertIn("setTimeout(wzCheck,1200)", INDEX_HTML)
        self.assertIn("if(o&&o.value==='1')return;", INDEX_HTML)

    def test_no_fake_done_marks(self):
        # a tippek nem kapnak ✓-et (az állapotjelzés valós)
        self.assertNotIn("st(true,'Indítás: menu.cmd", INDEX_HTML)
        self.assertIn("a „Bekapcsolási útvonal” mutatja.')", INDEX_HTML)


@unittest.skipUnless(os.path.isdir(os.path.join(ROOT, "a11y")), "a11y/ nincs a csomagban")
class Audit(unittest.TestCase):
    def test_clean_db_check_in_ci(self):
        self.assertIn('TISZTA = len(sys.argv) > 3 and sys.argv[3] == "tiszta"', _read("a11y", "demo.py"))
        js = _read("a11y", "ures.js")
        self.assertIn("üres állapot teendő nélkül", js)
        self.assertIn("process.exit(bad?1:0)", js)
        ci = _read(".github", "workflows", "tesztek.yml")
        self.assertIn("python ../a11y/demo.py ../a11y/run2 900 tiszta &", ci)
        self.assertIn("node ures.js run2", ci)


if __name__ == "__main__":
    unittest.main()
