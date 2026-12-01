"""W5.9–10: integrációk – iCal, CalDAV (felderítéssel), Todoist, Trello, levél-beállítás, titkok, jóváhagyás, idempotens sor."""
import io
import json
import tempfile
import unittest
import urllib.error
import urllib.request
from datetime import datetime, date

from alfred.integrations import Integrations, IntegError, parse_ics, _safe_url
from tests.helpers import make, Clock

ICS = """BEGIN:VCALENDAR\r\nVERSION:2.0\r\nBEGIN:VEVENT\r\nUID:a1\r\nSUMMARY:Fogorvos\\, kontroll\r\nDTSTART:20261118T080000\r\nDTEND:20261118T084500\r\n
END:VEVENT\r\nBEGIN:VEVENT\r\nUID:w1\r\nSUMMARY:Heti meeting\r\nDTSTART:20261116T100000\r\nDTEND:20261116T110000\r\nRRULE:FREQ=WEEKLY;BYDAY=MO,WE;COUNT=4\r\n
EXDATE:20261118T100000\r\nEND:VEVENT\r\nBEGIN:VEVENT\r\nUID:d1\r\nSUMMARY:Szabadság\r\nDTSTART;VALUE=DATE:20261120\r\nDTEND;VALUE=DATE:20261121\r\nEND:VEVENT\r\n
BEGIN:VEVENT\r\nUID:c1\r\nSUMMARY:Elmarad\r\nSTATUS:CANCELLED\r\nDTSTART:20261119T090000\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n""".replace("\n\n", "\n")


class FakeSecrets(dict):
    def set(self, k, v):
        self[k] = v

    def delete(self, k):
        return self.pop(k, None) is not None


class Resp:
    def __init__(self, code, body):
        self.status, self.body = code, body if isinstance(body, bytes) else body.encode()

    def read(self, n=-1):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class Net:
    """Hamis hálózat: (módszer, url-előtag) -> (kód, törzs); a kéréseket naplózza."""
    def __init__(self, routes, offline=False):
        self.routes, self.calls, self.offline = routes, [], offline

    def __call__(self, req, timeout=25):
        self.calls.append((req.get_method(), req.full_url, dict(req.header_items()), req.data))
        if self.offline:
            raise urllib.error.URLError("offline")
        for (m, pre), (code, body) in self.routes.items():
            if req.get_method() == m and req.full_url.startswith(pre):
                if code >= 400:
                    raise urllib.error.HTTPError(req.full_url, code, "x", {}, io.BytesIO(body.encode() if isinstance(body, str) else body))
                return Resp(code, body)
        raise urllib.error.HTTPError(req.full_url, 404, "nf", {}, io.BytesIO(b""))


def ig_with(routes, offline=False):
    a, llm, st, _ = make(clock=Clock(datetime(2026, 11, 17, 10, 0)))
    ig = a.toolbox.integrations
    ig.secrets = FakeSecrets()
    ig.opener = Net(routes, offline)
    return a, st, ig


class IcsTests(unittest.TestCase):
    def test_parse(self):
        ev = parse_ics(ICS, datetime(2026, 11, 1), datetime(2026, 12, 31))
        t = sorted((e["start"].strftime("%m-%d %H:%M"), e["title"]) for e in ev)
        self.assertIn(("11-18 08:00", "Fogorvos, kontroll"), t)
        meet = [x for x in t if x[1] == "Heti meeting"]
        self.assertEqual([m[0] for m in meet], ["11-16 10:00", "11-23 10:00", "11-25 10:00"])   # COUNT=4, egy EXDATE
        self.assertIn(("11-20 00:00", "Szabadság"), t)
        self.assertNotIn("Elmarad", [x[1] for x in t])

    def test_https_only(self):
        self.assertTrue(_safe_url("webcal://x.example/cal.ics").startswith("https://"))
        with self.assertRaises(IntegError):
            _safe_url("http://evil.example/cal.ics")
        with self.assertRaises(IntegError):
            _safe_url("file:///etc/passwd")


class SyncTests(unittest.TestCase):
    def test_ical_sync_into_planner_read_only(self):
        a, st, ig = ig_with({("GET", "https://cal.example/"): (200, ICS)})
        ig.save("ical", {}, {"ical.urls": "https://cal.example/secret.ics"}, True)
        self.assertEqual(ig.secrets["ical.urls"], "https://cal.example/secret.ics")
        self.assertNotIn("secret.ics", json.dumps(ig.status()))                    # a link titok: nem jön vissza
        self.assertIn("esemény", ig.sync("ical"))
        its = [i for i in a.toolbox.planner.items(date(2026, 11, 16), 7) if i["ref"].startswith("x:")]
        self.assertTrue(any(i["title"] == "Fogorvos, kontroll" and i["movable"] is False for i in its))
        from alfred.planner import PlanError
        with self.assertRaises(PlanError):
            a.toolbox.planner.move(its[0]["ref"], "2026-11-18", "09:00")

    def test_caldav_discovery_and_report(self):
        P = '<d:multistatus xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"><d:response><d:href>/</d:href><d:propstat><d:prop>{}</d:prop></d:propstat></d:response></d:multistatus>'
        routes = {
            ("PROPFIND", "https://dav.example/123/calendars/"): (207, '<d:multistatus xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">'
                '<d:response><d:href>/123/calendars/</d:href><d:propstat><d:prop><d:resourcetype><d:collection/></d:resourcetype></d:prop></d:propstat></d:response>'
                '<d:response><d:href>/123/calendars/tasks/</d:href><d:propstat><d:prop><d:resourcetype><d:collection/><c:calendar/></d:resourcetype>'
                '<c:supported-calendar-component-set><c:comp name="VTODO"/></c:supported-calendar-component-set></d:prop></d:propstat></d:response>'
                '<d:response><d:href>/123/calendars/home/</d:href><d:propstat><d:prop><d:resourcetype><d:collection/><c:calendar/></d:resourcetype>'
                '<c:supported-calendar-component-set><c:comp name="VEVENT"/></c:supported-calendar-component-set></d:prop></d:propstat></d:response></d:multistatus>'),
            ("PROPFIND", "https://dav.example/123/principal/"): (207, P.format('<c:calendar-home-set><d:href>/123/calendars/</d:href></c:calendar-home-set>')),
            ("PROPFIND", "https://dav.example/"): (207, P.format('<d:current-user-principal><d:href>/123/principal/</d:href></d:current-user-principal>')),
            ("REPORT", "https://dav.example/123/calendars/home/"): (207, '<d:multistatus xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">'
                '<d:response><d:propstat><d:prop><c:calendar-data>' + ICS.replace("&", "&amp;") + '</c:calendar-data></d:prop></d:propstat></d:response></d:multistatus>'),
            ("PUT", "https://dav.example/123/calendars/home/"): (201, ""),
        }
        a, st, ig = ig_with(routes)
        ig.save("caldav", {"url": "https://dav.example/", "user": "anna@icloud.com"}, {"caldav.password": "abcd-efgh"}, True)
        self.assertIn("esemény", ig.sync("caldav"))
        self.assertEqual(ig.config("caldav")["url"], "https://dav.example/123/calendars/home/")   # felderítve, megjegyezve
        auth = ig.opener.calls[0][2].get("Authorization")
        self.assertTrue(auth.startswith("Basic "))
        r = ig.enqueue("caldav", "add", {"title": "Új", "start": "2026-11-20T10:00", "end": "2026-11-20T11:00", "uid": "u-1"})
        self.assertEqual(r["status"], "done")
        put = [c for c in ig.opener.calls if c[0] == "PUT"][0]
        self.assertTrue(put[1].endswith("/u-1.ics"))
        self.assertIn(b"SUMMARY:\xc3\x9aj", put[3])

    def test_todoist_sync_add_idempotent_and_offline_queue(self):
        routes = {("GET", "https://api.todoist.com/rest/v2/tasks"): (200, json.dumps([{"id": "7", "content": "Tej", "due": {"date": "2026-11-18"}}])),
                  ("POST", "https://api.todoist.com/rest/v2/tasks"): (200, "{}")}
        a, st, ig = ig_with(routes)
        ig.save("todoist", {}, {"todoist.token": "tok123"}, True)
        self.assertIn("1 feladat", ig.sync("todoist"))
        self.assertEqual(ig.tasks()[0]["title"], "Tej")
        r1 = ig.enqueue("todoist", "add", {"title": "Ajánlat", "due": ""})
        r2 = ig.enqueue("todoist", "add", {"title": "Ajánlat", "due": ""})
        self.assertEqual((r1["status"], r2["duplicate"]), ("done", True))
        posts = [c for c in ig.opener.calls if c[0] == "POST"]
        self.assertEqual(len(posts), 1)                                             # kétszer nem megy ki
        self.assertIn("X-request-id", posts[0][2])
        ig.opener.offline = True
        r3 = ig.enqueue("todoist", "add", {"title": "Offline feladat", "due": ""})
        self.assertEqual(r3["status"], "pending")
        ig.opener.offline = False
        self.assertEqual(ig.flush_queue(), 1)

    def test_trello(self):
        routes = {("GET", "https://api.trello.com/1/boards/B1/cards"): (200, json.dumps([{"id": "c1", "name": "Kártya", "idList": "L1", "closed": False},
                                                                                       {"id": "c2", "name": "Archív", "closed": True}])),
                  ("POST", "https://api.trello.com/1/cards"): (200, "{}")}
        a, st, ig = ig_with(routes)
        ig.save("trello", {"board": "B1", "list": "L1"}, {"trello.key": "k", "trello.token": "t"}, True)
        self.assertIn("1 feladat", ig.sync("trello"))
        self.assertEqual(ig.enqueue("trello", "add", {"title": "Új kártya", "list": "L1"})["status"], "done")

    def test_bad_token_message(self):
        a, st, ig = ig_with({("GET", "https://api.todoist.com/"): (401, "")})
        ig.save("todoist", {}, {"todoist.token": "rossz"}, True)
        r = ig.test("todoist")
        self.assertFalse(r["ok"])
        self.assertIn("érvénytelen token", r["text"])

    def test_remove_wipes_secrets_and_data(self):
        a, st, ig = ig_with({("GET", "https://cal.example/"): (200, ICS)})
        ig.save("ical", {}, {"ical.urls": "https://cal.example/x.ics"}, True)
        ig.sync("ical")
        ig.remove("ical")
        self.assertNotIn("ical.urls", ig.secrets)
        self.assertEqual(ig.events(date(2026, 11, 1), 60), [])

    def test_mail_settings_apply(self):
        a, st, ig = ig_with({})
        ig.save("mail", {"provider": "icloud", "address": "anna@icloud.com"}, {"mail.password": "abcd-efgh-ijkl-mnop"}, True)
        env = a.toolbox.mail.env
        self.assertEqual((env["MAIL_IMAP_HOST"], env["MAIL_SMTP_PORT"]), ("imap.mail.me.com", "587"))
        self.assertTrue(a.toolbox.mail.configured())
        with self.assertRaises(IntegError):
            ig.save("mail", {"address": "nem-email"})
        with self.assertRaises(IntegError):
            ig.save("mail", {"imap": "rossz host"})


class ToolGateTests(unittest.TestCase):
    def test_external_add_needs_approval_and_calendar_is_untrusted(self):
        a, st, ig = ig_with({("POST", "https://api.todoist.com/rest/v2/tasks"): (200, "{}")})
        ig.save("todoist", {}, {"todoist.token": "tok"}, True)
        r = a.handle("todoist: árajánlat Kovácsnak")
        self.assertEqual(r.kind, "approval")
        self.assertEqual(len(ig.opener.calls), 0)                                   # jóváhagyás előtt semmi nem megy ki
        a.handle("igen")
        self.assertEqual(len([c for c in ig.opener.calls if c[0] == "POST"]), 1)
        self.assertTrue(a.toolbox.get("ext.calendar").untrusted_output)
        self.assertEqual(a.toolbox.get("ext.task_add").risk, "external")


class IntegWebTests(unittest.TestCase):
    def test_api_secret_never_returned_and_read_only(self):
        from alfred.web import WebServer
        from alfred.settings import Settings
        a, st, ig = ig_with({})
        a.home = tempfile.mkdtemp()
        a.settings = Settings(st)
        srv = WebServer(a, "127.0.0.1", 0)
        srv.start_background()
        try:
            base, tok = f"http://127.0.0.1:{srv.port}", srv.app.token

            def req(path, data=None):
                h = {"Authorization": "Bearer " + tok}
                if data is not None:
                    h["Content-Type"] = "application/json"
                    data = json.dumps(data).encode()
                try:
                    with urllib.request.urlopen(urllib.request.Request(base + path, data=data, headers=h), timeout=10) as r:
                        return r.status, r.read().decode()
                except urllib.error.HTTPError as e:
                    return e.code, e.read().decode()
            code, body = req("/api/integrations/save", {"adapter": "todoist", "secrets": {"todoist.token": "SZUPERTITOK"}, "enabled": True})
            self.assertEqual(code, 200)
            self.assertNotIn("SZUPERTITOK", body)
            code, body = req("/api/integrations")
            self.assertNotIn("SZUPERTITOK", body)
            self.assertIn('"todoist.token": true', body)
            self.assertNotIn("SZUPERTITOK", json.dumps(st.audit_tail(30), ensure_ascii=False))
            self.assertEqual(req("/api/integrations/remove", {"adapter": "todoist"})[0], 400)
            a.settings.set("mode.readonly", "1")
            self.assertEqual(req("/api/integrations/save", {"adapter": "todoist"})[0], 409)
        finally:
            srv.close()


if __name__ == "__main__":
    unittest.main()
