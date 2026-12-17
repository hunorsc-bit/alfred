import json
import os
import tempfile
import unittest

from alfred import devtask
from alfred.roster import ROSTER
from tests.helpers import make


class FakeSecrets:
    def __init__(self, d=None):
        self.d = dict(d or {})

    def get(self, k):
        return self.d.get(k, "")


class FakeResp:
    def __init__(self, body):
        self.body = body

    def read(self, n=-1):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class FakeOpener:
    def __init__(self):
        self.reqs = []

    def open(self, req, timeout=None):
        self.reqs.append(req)
        return FakeResp(json.dumps({"html_url": "https://github.com/hunorsc-bit/alfred/issues/99", "number": 99}).encode())


class DevTaskUnit(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        from alfred.store import Store
        self.store = Store(":memory:")
        self.op = FakeOpener()
        self.dt = devtask.DevTasks(self.store, secrets=FakeSecrets({"github.issues_token": "tok" + "en-xyz"}),
                                   out_dir=self.tmp.name, opener=self.op, roster=ROSTER)

    def tearDown(self):
        self.tmp.cleanup()

    @staticmethod
    def _read(p):
        with open(p, encoding="utf-8") as f:
            return f.read()

    def test_kinds(self):
        self.assertEqual(devtask.kind_of("legyen nagyobb a gomb a telefonos felületen"), "felulet")
        self.assertEqual(devtask.kind_of("Steve tudjon árfolyamot lekérni egy új eszközzel"), "eszkoz")
        self.assertEqual(devtask.kind_of("a reggeli beszámoló legyen rövidebb"), "egyeb")
        self.assertEqual(devtask.labels_for("vegyes"), ["steve-feladat", "felulet", "eszkoz"])

    def test_private_hits(self):
        self.assertIn("összeg", devtask.private_hits("a számla 120 000 Ft volt"))
        self.assertIn("IBAN", devtask.private_hits("HU42 1177 3016 1111 1018 0000 0000"))
        self.assertIn("e-mail-cím", devtask.private_hits("írj a kiss@pelda.hu címre"))
        self.assertEqual(devtask.private_hits("legyen sötét téma a Ma oldalon"), [])

    def test_add_writes_sheet_with_kind_rules(self):
        r = self.dt.add("legyen nagyobb a gomb a telefonos felületen", "voice")
        self.assertTrue(os.path.exists(r["path"]))
        body = self._read(r["path"])
        self.assertIn(f"# Steve-feladat #{r['id']}", body)
        self.assertIn("hangból", body)
        self.assertIn("Felület (UI/UX)", body)
        self.assertIn("8.0-ui-ux-terv.md", body)
        self.assertEqual(self.store.get_dev(r["id"])["agent"], "steve")

    def test_tool_kind_mentions_tool_limits(self):
        r = self.dt.add("legyen egy új eszköz az MNB-árfolyam heti grafikonjához")
        self.assertIn("legfeljebb 15 eszköz", r["body"])
        self.assertIn("CATALOG", r["body"])

    def test_too_short(self):
        with self.assertRaises(devtask.DevTaskError):
            self.dt.add("ab")

    def test_publish_posts_issue_with_labels_and_token(self):
        r = self.dt.add("legyen sötét téma a Ma oldalon")
        out = self.dt.publish(r["id"])
        self.assertEqual(out["url"], "https://github.com/hunorsc-bit/alfred/issues/99")
        req = self.op.reqs[0]
        self.assertEqual(req.full_url, "https://api.github.com/repos/hunorsc-bit/alfred/issues")
        self.assertEqual(req.get_method(), "POST")
        data = json.loads(req.data.decode())
        self.assertIn("steve-feladat", data["labels"])
        self.assertIn("felulet", data["labels"])
        self.assertTrue(data["title"].startswith(f"Steve #{r['id']}:"))
        self.assertEqual(req.unredirected_hdrs.get("Authorization"), "Bearer " + "tok" + "en-xyz")
        self.assertIn("GitHub-issue:", self._read(r["path"]))
        with self.assertRaises(devtask.DevTaskError):          # kétszer nem megy ki
            self.dt.check_publish(r["id"])

    def test_publish_refuses_private_data(self):
        r = self.dt.add("a Fém Kft. számlája 250 000 Ft, ezt mutassa a Ma oldal")
        with self.assertRaises(devtask.DevTaskError) as cm:
            self.dt.check_publish(r["id"])
        self.assertIn("nyilvános", str(cm.exception))
        self.assertEqual(self.op.reqs, [])

    def test_publish_without_token(self):
        self.dt.secrets = FakeSecrets()
        r = self.dt.add("legyen sötét téma a Ma oldalon")
        with self.assertRaises(devtask.DevTaskError) as cm:
            self.dt.check_publish(r["id"])
        self.assertIn("github.issues_token", str(cm.exception))

    def test_other_agents_task_is_not_steves(self):
        did = self.store.add_dev("rose", "valami")
        with self.assertRaises(devtask.DevTaskError):
            self.dt.check_publish(did)


class DevTaskFlow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.a, *_ = make()
        dt = self.a.toolbox.devtasks
        dt.out_dir = self.tmp.name
        dt.secrets = FakeSecrets({"github.issues_token": "tok" + "en-xyz"})
        self.op = dt.opener = FakeOpener()

    def tearDown(self):
        self.tmp.cleanup()

    def test_voice_task_then_publish_needs_tap(self):
        r = self.a.handle("fejlesztés: legyen nagyobb a Ma oldal gombja a telefonos felületen", channel="voice")
        self.assertIn("Steve rögzítette", r.text)
        did = self.a.store.list_dev("steve")[-1]["id"]
        r = self.a.handle(f"küldd a githubra a {did}. feladatot", channel="voice")
        self.assertEqual(r.kind, "approval")
        self.assertIn("NYILVÁNOS", r.text)
        r = self.a.handle("igen", channel="voice")             # hangból nem hagyható jóvá
        self.assertEqual(self.op.reqs, [])
        r = self.a.handle(f"küldd a githubra a {did}. feladatot")
        r = self.a.handle("igen")                               # szövegből / koppintással igen
        self.assertEqual(len(self.op.reqs), 1)
        self.assertIn("github.com", r.text)

    def test_list(self):
        self.a.handle("fejlesztési feladat: legyen egy eszköz az MNB-árfolyam heti grafikonjához")
        r = self.a.handle("fejlesztési feladatok")
        self.assertIn("MNB-árfolyam", r.text)


if __name__ == "__main__":
    unittest.main()
