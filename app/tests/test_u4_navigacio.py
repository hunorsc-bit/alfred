"""U4 (#76): navigációs térkép, minden nézet legfeljebb 2 lépés, egységes vissza-navigáció."""
import os
import unittest

from alfred import navmap
from alfred.ui80_nav import NAV80, NAV80_JS
from alfred.webui import INDEX_HTML

DOC = os.path.join(os.path.dirname(__file__), "..", "..", "docs", "navigacio.md")
# a böngészőben mért nézetlista (section.view), a „soon” a még el nem készült menüpontok helye
ALL_VIEWS = {"home", "soon", "ds", "widgets", "rad", "calendar", "planner", "hud", "chat", "tasks", "notes", "reports", "news",
             "agents", "squad", "talk", "paper", "hud80", "boot", "kiosk", "tools", "mem", "buy", "kb", "settings", "world",
             "team", "brief", "inbox", "universe"}


class Reach(unittest.TestCase):
    def test_every_view_in_the_menu(self):
        self.assertEqual(ALL_VIEWS - set(navmap.steps()), {"soon"})
        for v in ALL_VIEWS:
            self.assertIn(v, INDEX_HTML)

    def test_at_most_two_steps(self):
        for v, (desk, phone, path) in navmap.steps().items():
            self.assertLessEqual(desk, navmap.MAX_STEPS, (v, path))
            self.assertLessEqual(phone, navmap.MAX_STEPS, (v, path))

    def test_tab_only_views_become_subitems(self):
        # a régi 3. lépés (főpont → menüpont → fül) nézetei alpontként 2 lépésből érhetők el
        for v in ("planner", "widgets", "squad", "brief", "talk", "world", "team", "universe", "boot", "hud", "ds"):
            self.assertIn(" › ", navmap.steps()[v][2], v)
            self.assertEqual(navmap.steps()[v][:2], (2, 2), v)

    def test_subs_mirror_js(self):
        self.assertIn("function n80Subs(it){const seen=new Set([it.view]);return it.tabs.filter(t=>t.view&&!t.cat&&!seen.has(t.view)&&seen.add(t.view))}", NAV80_JS)
        ag = next(it for m in NAV80 for g in m["groups"] for it in g["items"] if it["id"] == "gep.ugynokok")
        self.assertEqual([t["view"] for t in navmap.subs(ag)], ["team"])     # a kategória-fülek ugyanaz a nézet, nem alpont

    def test_subitems_rendered_everywhere(self):
        self.assertIn("sub.append(n80ItemBtn(it,cur),...n80SubBtns(it,cur,'n80-t'))", NAV80_JS)          # oldalsáv
        self.assertIn("sb.append(n80ItemBtn(it,cur,'x'),...n80SubBtns(it,cur,'x n80-tx'))", NAV80_JS)    # felső menüsor
        self.assertIn("...n80Subs(it).map(t=>h('button',{class:'sub','data-v':t.view", NAV80_JS)          # Több lap
        self.assertIn("'data-i':it.id,onclick:()=>pick(it)}", NAV80_JS)

    @unittest.skipUnless(os.path.isfile(DOC), "docs/ nincs a kiadási csomagban")
    def test_map_document_current(self):
        with open(DOC, encoding="utf-8") as f:
            self.assertEqual(f.read(), navmap.render())


class Back(unittest.TestCase):
    def test_history_entries(self):
        self.assertIn("function navState(u)", INDEX_HTML)
        self.assertIn("history.pushState({n:n+1,prev:$('title').textContent},'',u)", INDEX_HTML)
        self.assertIn("if(location.hash===u)history.replaceState(", INDEX_HTML)     # indulás / visszalépés: nincs új bejegyzés
        self.assertIn("window.addEventListener('popstate',", INDEX_HTML)
        self.assertNotIn("history.replaceState(null,'','#/'+v", INDEX_HTML)

    def test_one_back_everywhere(self):
        self.assertIn("function navBack(){if(navCanBack())history.back();else if(view!=='home')go('home')}", INDEX_HTML)
        self.assertIn("id:'b-back'", NAV80_JS)
        self.assertIn("onclick:()=>navBack()", NAV80_JS)
        for snippet in ("if(e('back'))navBack()",                                   # kontroller a teljes képernyős módokban
                        "e.preventDefault();navBack();return}",                    # Esc a teljes képernyős módokban
                        "else if(view===v0&&!o0)navBack()",                         # kontroller B, ha nincs mit bezárni
                        "document.body.classList.remove('kiosk');navBack()",       # Kijelző mód
                        "if(to)go(to);else navBack()"):                            # Töltőképernyő
            self.assertIn(snippet, INDEX_HTML, snippet)
        self.assertNotIn("go(U.back||'home')", INDEX_HTML)                          # Univerzum
        self.assertIn("Esc / B: vissza'", INDEX_HTML)

    def test_back_button_label_names_previous_page(self):
        self.assertIn("'Vissza: '+p", NAV80_JS)
        self.assertIn("b.hidden=!ok", NAV80_JS)


if __name__ == "__main__":
    unittest.main()
