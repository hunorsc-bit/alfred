"""6.1 – áttekinthető felület: öt terület + Rád vár + telefonos alsó sáv."""
import re
import unittest

from alfred import uiw61, uiw60, webui, uiext, uiplanner, uiuniverse, uiw11, uiw11b, uiw12, uiw3
from alfred.webui import INDEX_HTML


def registered_views():
    src = "".join(m.__dict__.get(k, "") for m in (webui, uiext, uiplanner, uiuniverse, uiw11, uiw11b, uiw12, uiw3)
                  for k in dir(m) if isinstance(m.__dict__.get(k), str))
    base = re.search(r"const VIEWS=\[(.*?)\];", src).group(1)
    ids = set(re.findall(r"\['([a-z]+)','[^']*','[a-z]+'\]", base))
    ids |= set(re.findall(r"w11View\('([a-z]+)'", src))
    ids |= set(re.findall(r"VIEWS\.push\(\['([a-z]+)'", src))
    m = re.search(r"const NEWV=\[([^\]]*)\]", src)
    ids |= set(re.findall(r"'([a-z]+)'", m.group(1)))
    m = re.search(r"for\(const \[id,label\] of \[(.*?)\]\)\{VIEWS\.splice", src)
    ids |= set(re.findall(r"\['([a-z]+)','", m.group(1)))
    return ids


def area_views():
    js = uiw61.NAV61_JS
    block = js.split("const AREAS=[")[1].split("];")[0]
    return {a: set(re.findall(r"'([a-z]+)'", v)) for a, v in re.findall(r"id:'([a-z]+)'.*?views:\[([^\]]*)\]", block)}


class Nav61Tests(unittest.TestCase):
    def test_wired_into_page(self):
        self.assertIn("const AREAS=[", INDEX_HTML)
        self.assertIn(".a-sheet{", INDEX_HTML)
        self.assertIn("RENDER.rad=radRender", INDEX_HTML)

    def test_safe_js(self):
        js = uiw61.NAV61_JS + uiw61.NAV61_CSS
        self.assertNotIn("innerHTML", js)
        self.assertNotIn("eval(", js)
        self.assertIsNone(re.search(r"https?://", js))

    def test_five_areas_plus_waiting(self):
        av = area_views()
        self.assertEqual(list(av), ["day", "rad", "talk", "work", "know", "sys"])
        for a in ("day", "rad", "talk", "work", "know", "sys"):
            self.assertIn(a, av)

    def test_every_view_has_an_area(self):
        """Minden régi oldal pontosan egy területen szerepel – semmi nem tűnik el a menüből."""
        av = area_views()
        allv = [v for vs in av.values() for v in vs]
        self.assertEqual(len(allv), len(set(allv)), "egy oldal két területen")
        views = registered_views()
        self.assertGreaterEqual(len(views), 20)
        self.assertEqual(views - set(allv), set())

    def test_waiting_view_uses_real_sources(self):
        js = uiw61.NAV61_JS
        for p in ("/api/invoices?status=", "/api/research", "/api/update", "/api/state"):
            self.assertIn(p, js)
        self.assertIn("Nincs rád váró döntés.", js)          # üres állapot valós, nem kitalált kártya
        self.assertIn("KIMENŐ · elhagyja a gépet", js)
        self.assertIn("SZÁMLA · helyben marad", js)

    def test_approval_only_by_tap(self):
        js = uiw61.NAV61_JS
        # „igen” csak gomb kezelőjéből megy ki (gépelt = koppintás), hangból soha
        for m in re.finditer(r"say\('igen'\)", js):
            self.assertIn("xBtn('Jóváhagyom'", js[max(0, m.start() - 80):m.start()])
        self.assertNotIn("say('igen')", js.split("function micBtn")[1].split("function aSheet")[0])

    def test_approval_bar_not_doubled_on_waiting_page(self):
        self.assertIn("view!=='rad'", uiw60.VOX_JS)

    def test_phone_bar_has_mic_and_more(self):
        css = uiw61.NAV61_CSS
        phone = css.split("@media(max-width:820px){")[1]
        self.assertIn(".ar.mic61{", phone)
        self.assertIn(".ar[data-a=talk],.ar[data-a=work],.ar[data-a=sys]", phone)
        self.assertIn("min-height:44px", css)                 # érintési cél


if __name__ == "__main__":
    unittest.main()
