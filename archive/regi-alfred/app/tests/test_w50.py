"""5.0: távfrissítés (Updater), Ultron (engedélylistás háttérfelügyelet, pendrive), Jerome (zene, rádió), útválasztó, webes végpontok.
Hálózat nincs: a GitHub hamis „opener”, a lejátszás és a médiabillentyű hamis függvény."""
import hashlib
import io
import json
import os
import tempfile
import unittest
import urllib.error
from datetime import datetime, timedelta

from alfred import updater as U
from alfred.jerome import Jerome, JeromeError, mood_of
from alfred.router_w50 import w50_rules
from alfred.store import Store
from alfred.text import fold
from alfred.ultron import Ultron, UltronError, decrypt_backup, encrypt_backup, MARKER
from tests import test_w2 as _t2
from tests.helpers import Clock, NOW, make

API = U.API
REPO = "valaki/alfred"


class Resp(io.BytesIO):
    def __init__(self, data, headers=None):
        super().__init__(data)
        self.headers = headers or {}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


class FakeOpener:
    def __init__(self, routes):
        self.routes, self.seen = routes, []

    def open(self, req, timeout=None):
        self.seen.append((req.full_url, req.unredirected_hdrs.get("Authorization", "")))
        v = self.routes.get(req.full_url)
        if v is None:
            raise urllib.error.HTTPError(req.full_url, 404, "nf", {}, None)
        if isinstance(v, int):
            raise urllib.error.HTTPError(req.full_url, v, "err", {}, None)
        if isinstance(v, (dict, list)):
            return Resp(json.dumps(v).encode(), {"github-authentication-token-expiration": "2027-01-01 10:00:00 UTC"})
        return Resp(v)


class Sec:
    def __init__(self, **kw):
        self.d = dict(kw)

    def get(self, k):
        return self.d.get(k)

    def set(self, k, v):
        self.d[k] = v

    def has(self, k):
        return k in self.d


def release(tag="win-5.10", payload=b"PK-csomag", sha=None, assets=True):
    z = f"alfred-{tag}.zip"
    sha = sha if sha is not None else hashlib.sha256(payload).hexdigest()
    rel = {"tag_name": tag, "body": "Újdonságok", "published_at": "2026-12-08T01:00:00Z",
           "assets": [{"name": z, "url": f"{API}/repos/{REPO}/releases/assets/1", "size": len(payload)},
                      {"name": z + ".sha256", "url": f"{API}/repos/{REPO}/releases/assets/2", "size": 80}] if assets else []}
    return {f"{API}/repos/{REPO}/releases/latest": rel,
            f"{API}/repos/{REPO}/releases/assets/1": payload,
            f"{API}/repos/{REPO}/releases/assets/2": f"{sha}  {z}\n".encode()}


def updater(routes=None, current="win-5.0", repo=REPO, token="ghp_titok", root=None, audit=None):
    root = root if root is not None else tempfile.mkdtemp()
    sec = Sec(**({"github.token": token} if token else {}))
    return U.Updater(lambda k: {"update.repo": repo}.get(k, ""), sec, current, root=root,
                     opener=FakeOpener(routes or release()), clock=Clock(), audit=audit)


class VersionTests(unittest.TestCase):
    def test_parse_and_compare(self):
        self.assertEqual(U.parse_ver("win-5.0"), (5, 0))
        self.assertEqual(U.parse_ver("win-4.10"), (4, 10))
        self.assertIsNone(U.parse_ver("v5"))
        self.assertTrue(U.newer("win-5.0", "win-4.10"))
        self.assertTrue(U.newer("win-5.10", "win-5.0"))
        self.assertFalse(U.newer("win-4.10", "win-5.0"))
        self.assertFalse(U.newer("win-5.0", "win-5.0"))

    def test_program_root(self):
        d = tempfile.mkdtemp()
        app = os.path.join(d, "aktualis", "app")
        os.makedirs(app)
        self.assertEqual(U.program_root(app), d)
        self.assertIsNone(U.program_root(tempfile.mkdtemp()))


class UpdaterTests(unittest.TestCase):
    def test_not_configured(self):
        with self.assertRaises(U.UpdateError):
            updater(token="").check()
        self.assertEqual(updater(repo="nem jó repó").repo(), "")

    def test_check_and_download_verifies_hash(self):
        log = []
        up = updater(audit=lambda *a: log.append(a))
        info = up.check()
        self.assertTrue(info["newer"])
        self.assertEqual(info["zip"], "alfred-win-5.10.zip")
        self.assertEqual(up.token_expires, "2027-01-01T10:00:00")
        p = up.download(info)
        self.assertTrue(p["ok"])
        self.assertEqual(p["version"], "win-5.10")
        self.assertIsNone(p["tests"])
        self.assertIn("a tesztek a telepítéskor futnak le", up.message(p))
        self.assertEqual(log[0][0], "update.download")
        self.assertTrue(all(a.startswith("Bearer ") for _, a in up.opener.seen))       # token csak a saját API-hívásokon

    def test_bad_hash_is_deleted(self):
        up = updater(release(sha="0" * 64))
        with self.assertRaises(U.UpdateError) as c:
            up.download()
        self.assertIn("NEM egyezik", str(c.exception))
        self.assertFalse(os.path.exists(os.path.join(up.root, "_varakozo", "alfred-win-5.10.zip")))
        self.assertIsNone(up.pending())

    def test_not_newer_and_missing_assets(self):
        with self.assertRaises(U.UpdateError):
            updater(release(tag="win-4.10")).download()
        with self.assertRaises(U.UpdateError):
            updater(release(assets=False)).download()

    def test_http_errors_hide_token(self):
        up = updater({f"{API}/repos/{REPO}/releases/latest": 401})
        with self.assertRaises(U.UpdateError) as c:
            up.check()
        self.assertNotIn("ghp_titok", str(c.exception))
        self.assertIn("tokent", str(c.exception))

    def test_only_api_urls(self):
        up = updater()
        with self.assertRaises(U.UpdateError):
            up._req("https://example.com/x")

    def test_runner_report_and_approve(self):
        up = updater()
        p = up.download()
        st = os.path.join(up.root, "_varakozo")
        with open(os.path.join(st, U.REPORT), "w") as f:            # más hash-re szóló jelentést nem veszünk figyelembe
            json.dump({"version": p["version"], "sha256": "x" * 64, "tests_ok": True}, f)
        self.assertIsNone(up.pending()["tests"])
        with open(os.path.join(st, U.REPORT), "w") as f:
            json.dump({"version": p["version"], "sha256": p["sha256"], "tests_ok": False, "summary": "2 hiba"}, f)
        self.assertFalse(up.pending()["tests"]["ok"])
        with self.assertRaises(U.UpdateError):
            up.approve(p["version"], p["sha256"])                          # hibás tesztekkel nem
        with open(os.path.join(st, U.REPORT), "w") as f:
            json.dump({"version": p["version"], "sha256": p["sha256"], "tests_ok": True, "summary": "981 OK"}, f)
        self.assertIn("a tesztek zöldek", up.message(up.pending()))
        with self.assertRaises(U.UpdateError):
            up.approve(p["version"], "f" * 64)                              # más hash-re nem
        path = up.approve(p["version"], p["sha256"])
        d = json.load(open(path))
        self.assertEqual((d["version"], d["sha256"], d["zip"]), (p["version"], p["sha256"], p["zip"]))
        self.assertEqual(len(d["nonce"]), 16)

    def test_launch_refuses_without_script(self):
        up = updater()
        with self.assertRaises(U.UpdateError):
            up.launch()

    def test_no_root(self):
        up = U.Updater(lambda k: "", Sec(), "win-5.0", root="", opener=FakeOpener({}))
        up.root = None
        with self.assertRaises(U.UpdateError):
            up.staging()
        self.assertIsNone(up.pending())
        self.assertFalse(up.status()["root"])


class UltronTests(unittest.TestCase):
    def setUp(self):
        self.a, _, self.st, self.clock = make(["ok"])
        self.ul = self.a.toolbox.ultron
        self.notes = []
        self.ul.notify = lambda level, title, body="", key=None, external=False: self.notes.append((level, title, external))

    def test_registered_tools(self):
        names = {t for t in self.a.toolbox.tools if t.startswith("ultron.")}
        self.assertEqual(names, {"ultron.status", "ultron.update_status", "ultron.update_check", "ultron.rerun",
                                 "ultron.backup", "ultron.usb_backup"})
        self.assertTrue(self.a.toolbox.tools["ultron.usb_backup"].confirm)

    def test_watch_and_status_tool(self):
        ws = self.ul.watch()
        self.assertTrue(any(w["area"] == "napló" and w["level"] == "ok" for w in ws))
        out = self.a.toolbox.tools["ultron.status"].fn()
        self.assertIn("Telepíteni, törölni, küldeni nem tud", out["text"])

    def test_update_check_downloads_and_notifies(self):
        self.ul.updater = updater()
        r = self.ul.update_check(download=True)
        self.assertTrue(r["new"])
        self.assertEqual(self.notes[-1][0], "important")
        self.assertTrue(self.notes[-1][2])                                   # külső értesítés (Telegram)
        self.assertIn("win-5.10 letöltve", self.notes[-1][1])
        self.assertNotIn("http", self.notes[-1][1])                          # link nincs

    def test_tick_downloads_once_and_respects_switch(self):
        self.ul.updater = updater()
        did = self.ul.tick()
        self.assertIn("download", did)
        self.assertNotIn("download", self.ul.tick())                        # óránként egyszer
        self.ul._last.clear()
        self.ul.sget = lambda k: "0" if k == "ultron.enabled" else ""
        self.assertEqual(self.ul.tick(), [])

    def test_tick_never_installs(self):
        self.ul.updater = updater()
        self.ul.tick()
        self.assertFalse(os.path.exists(os.path.join(self.ul.updater.root, "_varakozo", U.APPROVAL)))

    def test_rerun_only_failed_once_a_day(self):
        fg = self.a.toolbox.forge
        fg.add("napi", "brief.today", "naponta 7:30")
        with self.assertRaises(UltronError):
            self.ul.rerun_job("napi")                                        # nem hibás
        self.st.db.execute("UPDATE forge_jobs SET last_ok=0, last_run=? WHERE name='napi'", (NOW.isoformat(),))
        self.st.db.commit()
        self.ul.rerun_job("napi")
        with self.assertRaises(UltronError):
            self.ul.rerun_job("napi")

    def test_usb_needs_drive_password_and_confirm(self):
        tool = self.a.toolbox.tools["ultron.usb_backup"]
        from alfred.tools import ToolError
        with self.assertRaises(ToolError):
            tool.prepare({})
        d = tempfile.mkdtemp()
        open(os.path.join(d, MARKER), "w").close()
        self.ul.drives = lambda: [d]
        self.assertEqual(tool.prepare({}), {})
        with self.assertRaises(UltronError):
            self.ul.usb_backup()                                             # nincs jelszó
        self.ul.secrets = Sec(**{"backup.password": "nagyontitkos"})
        with self.assertRaises(UltronError):
            self.ul.usb_backup()                                             # memóriabeli adatbázis

    def test_usb_backup_rotates_and_decrypts(self):
        db = os.path.join(tempfile.mkdtemp(), "a.db")
        st = Store(db, Clock())
        st.remember("teszt emlék") if hasattr(st, "remember") else None
        d = tempfile.mkdtemp()
        open(os.path.join(d, MARKER), "w").close()
        clock = Clock(datetime(2026, 12, 8, 1, 0))
        ul = Ultron(st, self.a.toolbox, clock, drives=lambda: [d])
        ul.secrets = Sec(**{"backup.password": "nagyontitkos"})
        for i in range(7):
            clock.t = datetime(2026, 12, 8, 1, i)
            ul.usb_backup()
        files = sorted(os.listdir(os.path.join(d, "AlfredMentes")))
        self.assertEqual(len(files), 5)
        out = os.path.join(tempfile.mkdtemp(), "vissza.db")
        decrypt_backup(os.path.join(d, "AlfredMentes", files[-1]), out, "nagyontitkos")
        with open(out, "rb") as f:
            self.assertTrue(f.read(16).startswith(b"SQLite format 3"))
        with self.assertRaises(UltronError):
            decrypt_backup(os.path.join(d, "AlfredMentes", files[-1]), out, "rosszjelszo")
        st.db.close()

    def test_encrypt_short_password(self):
        p = os.path.join(tempfile.mkdtemp(), "x")
        open(p, "wb").write(b"a")
        with self.assertRaises(UltronError):
            encrypt_backup(p, p + ".amb", "rovid")

    def test_pendrive_insert_notifies_once(self):
        self.ul.drives = lambda: ["E:\\"]
        self.ul.tick()
        self.ul.tick()
        self.assertEqual(sum(1 for n in self.notes if "pendrive" in n[1]), 1)
        self.assertFalse(any(n[2] for n in self.notes if "pendrive" in n[1]))


class JeromeTests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        for rel in ("Nyugodt/eso.mp3", "Edzes/fut.flac", "Queen/Bohemian.mp3", "Queen/borito.jpg"):
            p = os.path.join(self.d, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, "wb").close()
        self.opened, self.keys = [], []
        self.st = Store(":memory:", Clock())
        self.j = Jerome(self.st, lambda k: self.d if k == "jerome.music_dir" else "", Clock(), tempfile.mkdtemp(),
                        startfile=self.opened.append, keypress=self.keys.append)

    def test_scan_and_moods(self):
        self.assertEqual(len(self.j.scan()), 3)
        m = self.j.moods()
        self.assertEqual(m["moods"]["nyugodt"], 1)
        self.assertEqual(m["moods"]["edzes"], 1)
        self.assertEqual(mood_of("valami nyugis zenét"), "nyugodt")

    def test_play_query_and_mood(self):
        r = self.j.play(query="queen")
        self.assertEqual(r["count"], 1)
        pl = open(self.opened[-1], encoding="utf-8").read()
        self.assertIn("Bohemian.mp3", pl)
        self.j.play(mood="nyugodt")
        self.assertIn("eso.mp3", open(self.opened[-1], encoding="utf-8").read())
        with self.assertRaises(JeromeError):
            self.j.play(query="nincsilyen")

    def test_media_keys(self):
        self.j.key("next")
        self.assertEqual(self.keys, [0xB0])
        with self.assertRaises(JeromeError):
            self.j.key("hangosabb")

    def test_radio_https_only(self):
        with self.assertRaises(JeromeError):
            self.j.radio_add("Rossz", "http://radio.example/stream")
        with self.assertRaises(JeromeError):
            self.j.radio_add("Rossz", "javascript:alert(1)")
        self.j.radio_add("Petőfi", "https://radio.example/petofi.mp3")
        self.j.radio_play("petofi")
        pl = open(self.opened[-1], encoding="utf-8").read()
        self.assertIn("https://radio.example/petofi.mp3", pl)
        self.assertTrue(self.j.radio_remove("Petőfi"))
        with self.assertRaises(JeromeError):
            self.j.radio_play("petofi")

    def test_no_music_dir(self):
        j = Jerome(self.st, lambda k: os.path.join(self.d, "nincs"), Clock(), tempfile.mkdtemp(), startfile=self.opened.append)
        with self.assertRaises(JeromeError):
            j.scan()

    def test_tools_registered_and_radio_prepare(self):
        a, *_ = make(["ok"])
        tools = a.toolbox.tools
        for n in ("music.play", "music.pause", "music.next", "music.prev", "music.stop", "music.moods",
                  "radio.list", "radio.play", "radio.add", "radio.remove"):
            self.assertIn(n, tools)
        self.assertEqual(tools["radio.remove"].risk, "destructive")
        from alfred.tools import ToolError
        with self.assertRaises(ToolError):
            tools["radio.add"].prepare({"name": "x", "url": "http://nem.biztonsagos"})


class RouterW50Tests(unittest.TestCase):
    def r(self, text):
        x = w50_rules(text, fold(text))
        return (x.name, x.args) if x else None

    def test_ultron_phrases(self):
        self.assertEqual(self.r("Ultron állapot")[0], "ultron.status")
        self.assertEqual(self.r("Van új frissítés?")[0], "ultron.update_check")
        self.assertEqual(self.r("frissítés állapota")[0], "ultron.update_status")
        self.assertEqual(self.r("futtasd újra a hibás feladatot: napi lista"), ("ultron.rerun", {"name": "napi lista"}))
        self.assertEqual(self.r("ments a pendrive-ra")[0], "ultron.usb_backup")
        self.assertEqual(self.r("készíts helyi mentést")[0], "ultron.backup")
        self.assertIsNone(self.r("mentés most"))                            # a meglévő backup.now marad

    def test_jerome_phrases(self):
        self.assertEqual(self.r("add hozzá a rádiót: Petőfi – https://radio.example/p.mp3"),
                         ("radio.add", {"name": "Petőfi", "url": "https://radio.example/p.mp3"}))
        self.assertEqual(self.r("indítsd a rádiót: Petőfi"), ("radio.play", {"name": "Petőfi"}))
        self.assertEqual(self.r("vedd le a rádiót: Petőfi"), ("radio.remove", {"name": "Petőfi"}))
        self.assertEqual(self.r("rádióim")[0], "radio.list")
        self.assertEqual(self.r("játssz valami nyugodtat"), ("music.play", {"mood": "nyugodt"}))
        self.assertEqual(self.r("játszd: Queen"), ("music.play", {"query": "Queen"}))
        self.assertEqual(self.r("következő szám")[0], "music.next")
        self.assertEqual(self.r("állítsd le a zenét")[0], "music.stop")
        self.assertIsNone(self.r("milyen idő lesz holnap"))

    def test_routes_through_alfred(self):
        a, *_ = make(["ok"])
        out = a.handle("Ultron állapot")
        self.assertIn("Ultron", out.text)


class SecretScanTests(unittest.TestCase):
    def test_finds_strong_patterns_only(self):
        from alfred.secretscan import scan_repo, scan_text
        self.assertEqual(scan_text("password = valami"), [])                     # értékadás-minta a CI-ben nem riaszt
        tok = "ghp_" + "A" * 36
        hits = scan_text("x = '" + tok + "'")
        self.assertEqual(hits[0]["type"], "GitHub-token")
        self.assertNotIn(tok, hits[0]["sample"])                                 # maszkolva
        d = tempfile.mkdtemp()
        os.makedirs(os.path.join(d, "app", "tests"))
        open(os.path.join(d, "a.py"), "w").write("k = '" + tok + "'\n")
        open(os.path.join(d, "app", "tests", "t.py"), "w").write("k = '" + tok + "'\n")
        open(os.path.join(d, "alfred.db"), "wb").write(b"x")
        found = {(h["file"], h["type"]) for h in scan_repo(d)}
        self.assertIn(("a.py", "GitHub-token"), found)
        self.assertIn(("alfred.db", "adatbázis/mentés a repóban"), found)
        self.assertFalse(any(f.startswith("app/tests/") for f, _ in found))


class W50WebTests(_t2.WebW2Tests):
    def test_team_endpoint(self):
        pass

    def setUp(self):
        super().setUp()
        self.up = updater()
        self.a.toolbox.ultron.updater = self.up

    def test_update_flow(self):
        self.assertEqual(self.req("/api/update", token=False)[0], 401)
        code, s = self.req("/api/update")
        self.assertEqual(code, 200)
        self.assertTrue(s["available"])
        self.assertNotIn("ghp_titok", json.dumps(s))                       # token soha nem jön vissza
        self.assertEqual(self.req("/api/update/check", {})[0], 200)
        p = self.req("/api/update")[1]["pending"]
        self.assertEqual(p["version"], "win-5.10")
        self.assertEqual(self.req("/api/update/install", {"version": p["version"], "sha256": p["sha256"]})[0], 400)  # megerősítés nélkül
        code, r = self.req("/api/update/install", {"version": p["version"], "sha256": "0" * 64, "confirm": True})
        self.assertEqual(code, 400)
        code, r = self.req("/api/update/install", {"version": p["version"], "sha256": p["sha256"], "confirm": True})
        self.assertEqual(code, 400)                                          # Linuxon / frissites.ps1 nélkül nem indul
        self.assertIn("frissites.ps1", r["error"])

    def test_token_and_password_validation(self):
        self.assertEqual(self.req("/api/update/token", {"token": "van benne szóköz"})[0], 400)
        self.assertEqual(self.req("/api/update/password", {"password": "rovid"})[0], 400)
        self.assertEqual(self.req("/api/update/usb", {})[0], 400)
        self.assertEqual(self.req("/api/update/repo", {"repo": "nem jó"})[0], 400)

    def test_readonly_blocks_posts(self):
        self.a.settings.set("mode.readonly", "1")
        for w in ("check", "install", "repo", "token", "password", "usb"):
            self.assertEqual(self.req("/api/update/" + w, {"confirm": True})[0], 409)
        self.assertEqual(self.req("/api/update")[0], 200)

    def test_ui_card_uses_textcontent(self):
        from alfred.uiw14 import W14_JS
        self.assertIn("xUpdCard", W14_JS)
        self.assertNotIn("innerHTML", W14_JS)
        self.assertIn("/api/update/install", W14_JS)


if __name__ == "__main__":
    unittest.main()
