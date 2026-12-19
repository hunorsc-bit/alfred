"""U6 (#78): asztal és kontroller – térbeli lépés élek szerint, saját terület előbb, takart keret inert,
látható fókusz a keret nélküli mezőkön, szélesebb keret 1920 px-en."""
import unittest

from alfred.ui80_a11y import A11Y_CSS
from alfred.ui80_nav import NAV80_JS
from alfred.webui import INDEX_HTML


class Controller(unittest.TestCase):
    def test_edge_based_step(self):
        self.assertIn("function padNext(r,C,dx,dy,cur){", INDEX_HTML)
        # rés az élek között, átfedésnél nincs oldalirányú büntetés; különben a régi középpont-szabály
        self.assertIn(":dx>0?q.left-r.right:dx<0?r.left-q.right:dy>0?q.top-r.bottom:r.top-q.bottom;if(nest?gap<1:gap<-2)continue;", INDEX_HTML)
        # kártya és a benne lévő gomb között is lehet lépni (a kezdő élhez mérve)
        self.assertIn("const nest=cur&&(cur.contains(e)||e.contains(cur));", INDEX_HTML)
        self.assertIn("d=Math.max(0,gap)+side*2.5+c*.1", INDEX_HTML)

    def test_own_region_first(self):
        self.assertIn("const padReg=e=>e.closest('#nav80,nav,header,.top,.view,.main')||document.body;", INDEX_HTML)
        self.assertIn("padNext(r,C.filter(x=>g.contains(x[0])),dx,dy,cur)||padNext(r,C,dx,dy,cur)", INDEX_HTML)

    def test_pad_skips_inert(self):
        self.assertIn(".filter(e=>!e.disabled&&!e.closest('[inert]')&&e.offsetParent!==null", INDEX_HTML)

    def test_buttons_unchanged(self):
        # kiosztás: D-pad 12–15, A 0, B 1, LB 4, RB 5 (TESZTKARTYA és D24 szerint)
        for frag in ("up:b(12)", "down:b(13)", "left:b(14)", "right:b(15)", "a:b(0)", "bb:b(1)", "lb:b(4)", "rb:b(5)"):
            self.assertIn(frag, INDEX_HTML)


class FullScreen(unittest.TestCase):
    def test_inert_behind_fullscreen(self):
        self.assertIn("function n80Inert(){", NAV80_JS)
        self.assertIn("document.querySelector('.view.on .ks,.view.on .bt')||(document.body.classList.contains('uni-on')&&$('v-universe'))", NAV80_JS)
        self.assertIn("while(N80IN.length)N80IN.pop().inert=false;", NAV80_JS)     # kilépéskor visszaáll
        self.assertIn("setTimeout(n80Inert,80)", NAV80_JS)
        self.assertIn("n80Back();n80Inert()", NAV80_JS)


class Desktop(unittest.TestCase):
    def test_focus_ring_on_bare_inputs(self):
        self.assertIn("html[data-theme] :is(input,textarea,select,#in):not([id=cmd-in],[id=d80-in]):focus-visible{outline:2px solid var(--acc);outline-offset:2px}", A11Y_CSS)

    def test_wide_shell(self):
        self.assertIn("@media (min-width:1800px){.shell{max-width:1840px}}", A11Y_CSS)
        self.assertIn("max-width:1500px", INDEX_HTML)                           # 1280 px-en marad a régi keret


if __name__ == "__main__":
    unittest.main()
