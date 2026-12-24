import io
import json
import unittest
import urllib.error

from alfred.homeassist import check_url, HAError, parse_entities, local_host
from alfred.integrations import IntegError
from tests.helpers import make


class Secrets(dict):
    def set(self, k, v):
        self[k] = v

    def delete(self, k):
        self.pop(k, None)


class FakeResp(io.BytesIO):
    def __init__(self, code, body):
        super().__init__(body)
        self.status = code

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class FakeHA:
    STATES = {"sensor.nappali_homerseklet": {"state": "21.5", "attributes": {"friendly_name": "Nappali", "unit_of_measurement": "°C"},
                                             "last_changed": "2026-11-20T09:00:00"},
              "light.konyha": {"state": "off", "attributes": {"friendly_name": "Konyha lámpa"}}}

    def __init__(self):
        self.calls = []

    def __call__(self, req, timeout=25):
        self.calls.append((req.get_method(), req.full_url, req.headers.get("Authorization")))
        if req.headers.get("Authorization") != "Bearer jo-token":
            raise urllib.error.HTTPError(req.full_url, 401, "unauth", {}, io.BytesIO(b""))
        path = req.full_url.split(":8123", 1)[1]
        if path == "/api/":
            return FakeResp(200, b'{"message": "API running."}')
        ent = path.rsplit("/", 1)[1]
        if ent in self.STATES:
            return FakeResp(200, json.dumps(dict(self.STATES[ent], entity_id=ent)).encode())
        raise urllib.error.HTTPError(req.full_url, 404, "nf", {}, io.BytesIO(b""))


class UrlTests(unittest.TestCase):
    def test_http_only_local(self):
        self.assertEqual(check_url("http://homeassistant.local:8123/"), "http://homeassistant.local:8123")
        self.assertTrue(check_url("http://192.168.1.20:8123"))
        self.assertTrue(check_url("https://ha.pelda.hu"))
        with self.assertRaises(HAError):
            check_url("http://ha.pelda.hu:8123")
        with self.assertRaises(HAError):
            check_url("http://8.8.8.8:8123")
        self.assertFalse(local_host("example.com"))

    def test_entities(self):
        self.assertEqual(parse_entities("sensor.a, light.B ; rossz, sensor.a"), ["sensor.a", "light.b"])


class D4Tests(unittest.TestCase):
    def setUp(self):
        self.a, *_ = make()
        self.ig = self.a.toolbox.integrations
        self.ig.secrets = Secrets()
        self.fake = FakeHA()
        self.ig.opener = self.fake

    def connect(self, enabled=True, token="jo-token"):
        self.ig.save("homeassistant", {"url": "http://homeassistant.local:8123", "entities": "sensor.nappali_homerseklet, light.konyha"},
                     {"ha.token": token}, enabled=enabled)

    def test_public_http_refused_on_save(self):
        with self.assertRaises(IntegError):
            self.ig.save("homeassistant", {"url": "http://ha.pelda.hu"})

    def test_off_means_no_network(self):
        self.connect(enabled=False)
        r = self.a.handle("mi a helyzet otthon?")
        self.assertIn("kikapcsolva", r.text)
        self.assertEqual(self.fake.calls, [])

    def test_state_list_and_single(self):
        self.connect()
        r = self.a.handle("mi a helyzet otthon?")
        self.assertIn("Nappali: 21.5 °C", r.text)
        self.assertIn("Konyha lámpa: off", r.text)
        self.assertTrue(all(m == "GET" for m, _, _ in self.fake.calls))
        r = self.a.handle("home assistant: light.konyha")
        self.assertIn("Konyha lámpa: off", r.text)
        self.assertTrue(self.a.tainted)

    def test_cache(self):
        self.connect()
        self.a.handle("mi a helyzet otthon?")
        n = len(self.fake.calls)
        self.a.handle("mi a helyzet otthon?")
        self.assertEqual(len(self.fake.calls), n)

    def test_bad_token_and_test_button(self):
        self.connect(token="rossz")
        r = self.ig.test("homeassistant")
        self.assertFalse(r["ok"])
        self.assertIn("401", r["text"])
        self.assertEqual(self.a.toolbox.homeassist.state()[0], "KÉSZ")
        self.ig.secrets["ha.token"] = "jo-token"
        self.assertTrue(self.ig.test("homeassistant")["ok"])

    def test_tile(self):
        from alfred.tiles import _otthon, TileLimited
        ctx = type("C", (), {"alfred": self.a})()
        with self.assertRaises(TileLimited):
            _otthon(ctx)
        self.connect()
        d = _otthon(ctx)
        self.assertEqual([i["name"] for i in d["items"]], ["Nappali", "Konyha lámpa"])


class TodoistTileTests(unittest.TestCase):
    def test_tile_from_synced_tasks(self):
        from alfred.tiles import _todoist, TileLimited
        a, *_ = make()
        ig = a.toolbox.integrations
        ctx = type("C", (), {"alfred": a})()
        with self.assertRaises(TileLimited):
            _todoist(ctx)
        ig.secrets = Secrets()
        ig.save("todoist", {"project": ""}, {"todoist.token": "x"}, enabled=True)
        today = a.clock().date().isoformat()
        ig._store_tasks("todoist", [{"ext_id": "1", "title": "Számla befizetése", "due": "2020-01-01", "list": "", "url": ""},
                                    {"ext_id": "2", "title": "Bevásárlás", "due": today, "list": "", "url": ""}], False)
        d = _todoist(ctx)
        self.assertEqual((d["n"], d["overdue"], d["today"]), (2, 1, 1))


if __name__ == "__main__":
    unittest.main()
