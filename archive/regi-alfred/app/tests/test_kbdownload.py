"""W3.4b: tudásbázis-letöltő – könyvtárlista, folytatás (Range), sha256, keret, szünet, akku/játék-kapu, felület."""
import hashlib
import io
import os
import re
import tempfile
import time
import unittest
import urllib.error

from alfred import kbdownload as K
from alfred.knowledge import Knowledge

BODY = b"ZIM\x04" + os.urandom(300_000)
NAME = "wikipedia_hu_all_nopic_2026-10.zim"
LISTING = ('<a href="wikipedia_hu_all_nopic_2025-01.zim">x</a><a href="' + NAME + '">x</a>'
           '<a href="wikipedia_hu_all_maxi_2026-11.zim">x</a><a href="wikipedia_en_all_mini_2026-09.zim">')


class Resp(io.BytesIO):
    def __init__(self, data, status=200, headers=None):
        super().__init__(data)
        self.status, self.headers = status, headers or {}


class Fake:
    """Hamis Kiwix-tárhely: lista, .sha256, Range; opcionális megszakadás."""
    def __init__(self, body=BODY, sha=None, cut_after=None, no_sha=False):
        self.body, self.sha = body, sha or hashlib.sha256(body).hexdigest()
        self.cut_after, self.no_sha, self.calls = cut_after, no_sha, []

    def __call__(self, req, timeout=60):
        url = req.full_url
        self.calls.append((url, req.headers.get("Range")))
        assert url.startswith("https://download.kiwix.org/zim/")
        if url.endswith("/"):
            return Resp(LISTING.encode())
        if url.endswith(".sha256"):
            if self.no_sha:
                raise urllib.error.HTTPError(url, 404, "nf", {}, None)
            return Resp(f"{self.sha}  {NAME}\n".encode())
        if not url.endswith(NAME):
            raise urllib.error.HTTPError(url, 404, "nf", {}, None)
        rng = req.headers.get("Range")
        start = int(re.match(r"bytes=(\d+)-", rng).group(1)) if rng else 0
        data = self.body[start:]
        if self.cut_after is not None:
            data, self.cut_after = data[:self.cut_after], None          # első kérés: félbeszakad
        if rng:
            return Resp(data, 206, {"Content-Range": f"bytes {start}-{len(self.body) - 1}/{len(self.body)}",
                                    "Content-Length": str(len(self.body) - start)})
        return Resp(data, 200, {"Content-Length": str(len(self.body))})


class Disk:
    def __init__(self, free):
        self.free = free


def wait(dl, cid, states, t=10):
    end = time.time() + t
    while time.time() < end:
        j = dl.jobs.get(cid)
        if j and j["state"] in states and not (dl.worker and dl.worker.is_alive() and j["state"] in K.ACTIVE):
            return j
        time.sleep(0.02)
    return dl.jobs.get(cid)


class DownloadTests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.kn = Knowledge(self.d)

    def mk(self, fake, **kw):
        kw.setdefault("disk", lambda p: Disk(100 * K.GB))
        dl = K.Downloader(self.kn, opener=fake, sleep=lambda s: None, retry_wait=(0, 0), **kw)
        self.kn.dl = dl
        return dl

    def test_newest_prefers_prefix_order_and_date(self):
        self.assertEqual(K.newest(LISTING, ["wikipedia_hu_all_nopic"]), NAME)
        self.assertEqual(K.newest(LISTING, ["nincs_ilyen", "wikipedia_hu_all_maxi"]), "wikipedia_hu_all_maxi_2026-11.zim")
        self.assertEqual(K.newest('<a href="../evil.zim">', ["evil"]), "")
        self.assertTrue(all(c[3] and c[4] for c in K.CATALOG))

    def test_full_download_verified_and_audited(self):
        ev = []
        dl = self.mk(Fake(), audit=lambda e, d: ev.append(e))
        dl.enqueue(["hu_wp"])
        j = wait(dl, "hu_wp", ("done", "error"))
        self.assertEqual(j["state"], "done", j)
        self.assertEqual([z["name"] for z in self.kn.list()], [NAME])
        self.assertEqual(ev, ["kb_download"])
        st = dl.status()
        self.assertEqual(next(c for c in st["catalog"] if c["id"] == "hu_wp")["installed"], NAME)
        dl.enqueue(["hu_wp"])                                          # már a legújabb: nem tölti újra
        self.assertEqual(wait(dl, "hu_wp", ("done",))["reason"], "már telepítve (ez a legújabb)")

    def test_resume_after_network_cut(self):
        f = Fake(cut_after=100_000)
        dl = self.mk(f)
        dl.enqueue(["hu_wp"])
        self.assertEqual(wait(dl, "hu_wp", ("done", "error"))["state"], "done")
        ranges = [r for u, r in f.calls if u.endswith(".zim")]
        self.assertEqual(ranges, [None, "bytes=100000-"])
        with open(os.path.join(self.d, NAME), "rb") as x:
            self.assertEqual(x.read(), BODY)

    def test_bad_checksum_rejected_and_deleted(self):
        dl = self.mk(Fake(sha="0" * 64))
        dl.enqueue(["hu_wp"])
        j = wait(dl, "hu_wp", ("done", "error"))
        self.assertEqual(j["state"], "error")
        self.assertIn("NEM egyezik", j["reason"])
        self.assertEqual(self.kn.list(), [])
        self.assertEqual([n for n in os.listdir(self.d) if n.endswith(".reszleges")], [])

    def test_missing_checksum_needs_consent(self):
        dl = self.mk(Fake(no_sha=True))
        dl.enqueue(["hu_wp"])
        self.assertEqual(wait(dl, "hu_wp", ("consent", "error"))["state"], "consent")
        self.assertEqual(self.kn.list(), [])                           # elfogadás nélkül nem kerül be
        dl.action("hu_wp", "accept")
        self.assertEqual(wait(dl, "hu_wp", ("done", "error"))["state"], "done")

    def test_quota_and_disk(self):
        dl = self.mk(Fake(), quota_gb=lambda: 0)
        dl.enqueue(["hu_wp"])
        self.assertIn("keret", wait(dl, "hu_wp", ("error", "done"))["reason"])
        dl2 = self.mk(Fake(), disk=lambda p: Disk(K.RESERVE + 10))
        dl2.jobs = None
        dl2.enqueue(["hu_wp"])
        self.assertIn("nincs elég hely", wait(dl2, "hu_wp", ("error", "done"))["reason"])

    def test_gate_pauses_then_resumes(self):
        g = {"v": "akkun – töltőre téve folytatódik"}
        sleeps = []

        def sl(s):
            sleeps.append(s)
            g["v"] = None                                           # töltőre tették
        dl = K.Downloader(self.kn, opener=Fake(), sleep=sl, gate=lambda: g["v"], disk=lambda p: Disk(100 * K.GB))
        dl.enqueue(["hu_wp"])
        self.assertEqual(wait(dl, "hu_wp", ("done", "error"))["state"], "done")
        self.assertEqual(sleeps, [30])

    def test_pause_cancel_and_restart_state(self):
        dl = self.mk(Fake())
        with dl.lock:
            dl.enqueue(["hu_wp", "hu_wikt", "nincs"])
            self.assertEqual(set(dl.jobs), {"hu_wp", "hu_wikt"})
            dl.action("hu_wikt", "pause")
        self.assertEqual(wait(dl, "hu_wikt", ("paused",))["state"], "paused")
        wait(dl, "hu_wp", ("done", "error"))
        dl.jobs["hu_wikt"]["state"] = "downloading"; dl._save()        # mintha futás közben állt volna le
        dl2 = self.mk(Fake())
        self.assertEqual(next(c for c in dl2.status()["catalog"] if c["id"] == "hu_wikt")["job"]["state"], "paused")
        self.assertIn("Megszakítva", dl2.action("hu_wikt", "cancel"))
        self.assertNotIn("hu_wikt", dl2.jobs)
        with self.assertRaises(K.DownloadError):
            dl2.enqueue(["nincs"])

    def test_https_only(self):
        dl = self.mk(Fake())
        with self.assertRaises(K.DownloadError):
            dl._get("http://download.kiwix.org/zim/")
        h = K._HttpsRedirect()
        import urllib.request
        r = h.redirect_request(urllib.request.Request("https://download.kiwix.org/x"), None, 302, "", {}, "http://mirror.example/x")
        self.assertTrue(r.full_url.startswith("https://mirror.example/"))
        self.assertIsNone(h.redirect_request(urllib.request.Request("https://a/x"), None, 302, "", {}, "ftp://m/x"))


class WebAndUiTests(unittest.TestCase):
    def test_api_fetch_readonly_and_ui(self):
        import json
        import urllib.request
        from alfred.settings import Settings
        from alfred.web import WebServer
        from tests.helpers import make
        a, _, st, _ = make()
        a.home = tempfile.mkdtemp()
        a.settings = Settings(st)
        a.toolbox.knowledge.dir = tempfile.mkdtemp()
        dl = a.toolbox.knowledge.dl
        dl.opener = Fake()
        srv = WebServer(a, "127.0.0.1", 0)
        srv.start_background()
        try:
            def call(p, body=None):
                r = urllib.request.Request(f"http://127.0.0.1:{srv.port}{p}", data=None if body is None else json.dumps(body).encode(),
                                           headers={"Authorization": "Bearer " + srv.app.token, "Content-Type": "application/json"})
                try:
                    with urllib.request.urlopen(r, timeout=10) as x:
                        return x.status, json.loads(x.read())
                except urllib.error.HTTPError as e:
                    return e.code, json.loads(e.read())
            code, k = call("/api/knowledge")
            self.assertEqual(k["download"]["quota_gb"], 60)
            self.assertEqual(len(k["download"]["catalog"]), len(K.CATALOG))
            self.assertEqual(call("/api/knowledge/fetch", {"ids": []})[0], 400)
            code, r = call("/api/knowledge/fetch", {"ids": ["hu_wp"]})
            self.assertEqual(code, 200, r)
            self.assertEqual(wait(dl, "hu_wp", ("done", "error"))["state"], "done")
            a.settings.set("mode.readonly", "1")
            self.assertEqual(call("/api/knowledge/fetch", {"ids": ["hu_wikt"]})[0], 409)
        finally:
            srv.close()
        from alfred.uiw3 import W3_JS
        self.assertNotIn("innerHTML", W3_JS)
        self.assertIn("/api/knowledge/fetch", W3_JS)
        self.assertFalse(re.search(r"https?://", W3_JS.split("RENDER.kb=")[0]))


if __name__ == "__main__":
    unittest.main()
