import os
import re
import unittest

from alfred.webui import OFFLINE_HTML, SERVICE_WORKER


class PhoneStartOffline(unittest.TestCase):
    """8.06: a kezdőképernyő-ikon elérhetetlen gépnél is magyar útmutatót ad (Tailscale, gép ébren), és újrapróbál."""

    def test_service_worker_only_caches_offline_page(self):
        self.assertIn("c.add('/offline.html')", SERVICE_WORKER)
        self.assertIn("e.request.mode!=='navigate'", SERVICE_WORKER)      # API-hívások érintetlenek
        self.assertEqual(re.findall(r"\.put\(", SERVICE_WORKER), [])      # semmi más nem kerül a gyorsítótárba
        self.assertIn("caches.match('/offline.html')", SERVICE_WORKER)

    def test_offline_page_guides_and_retries(self):
        self.assertIn("Tailscale", OFFLINE_HTML)
        self.assertIn("Újrapróbálom", OFFLINE_HTML)
        self.assertIn("setTimeout(t,5000)", OFFLINE_HTML)
        self.assertIn("location.replace('/')", OFFLINE_HTML)
        self.assertNotIn("innerHTML", OFFLINE_HTML)
        self.assertEqual(re.findall(r"https?://", OFFLINE_HTML), [])     # nincs külső hivatkozás

    def test_served_without_login(self):
        web = open(os.path.join(os.path.dirname(__file__), "..", "alfred", "web.py"), encoding="utf-8").read()
        i = web.index('"/offline.html": (OFFLINE_HTML')
        self.assertLess(i, web.index("if not self._authed():", i - 600))


if __name__ == "__main__":
    unittest.main()
