import json
import tempfile
import time
import unittest

from alfred.postbox import Notifier
from alfred.power import PowerManager
from alfred.settings import Settings, Secrets
from alfred.telegram import TelegramBridge, TelegramError, BotClient, mask_money, split_text
from tests.helpers import make
from tests.test_w1 import FakePort

OWNER = 111222333
STRANGER = 999888777


class FakeClient:
    def __init__(self):
        self.sent, self.updates, self.fail = [], [], None

    def send_message(self, chat_id, text):
        if self.fail:
            raise self.fail
        self.sent.append((chat_id, text))

    def get_updates(self, offset=0, timeout=0):
        out = [u for u in self.updates if u["update_id"] >= offset]
        return out


def upd(uid, text, chat_type="private", chat_id=None, date=None, is_bot=False, uidn=1):
    return {"update_id": uidn, "message": {"text": text, "date": date or int(time.time()),
            "chat": {"id": chat_id if chat_id is not None else uid, "type": chat_type},
            "from": {"id": uid, "is_bot": is_bot}}}


class Base(unittest.TestCase):
    def setUp(self):
        self.a, self.llm, self.st, self.clock = make()
        self.a.home = tempfile.mkdtemp()
        self.a.settings = Settings(self.st)
        self.a.secrets = Secrets(self.a.home, FakePort())
        self.a.notifier = Notifier(self.st, self.a.settings, FakePort(), self.clock, self.a.bus)
        self.a.power = PowerManager(FakePort(), self.a.settings, None, self.a.bus)
        self.fc = FakeClient()
        self.br = TelegramBridge(self.a, lambda tok: self.fc, self.clock)
        self.a.secrets.set("telegram.token", "123456:TESTTOKEN")

    def on(self, mode="command", allow=True):
        self.a.settings.set("telegram.mode", mode)
        if allow:
            self.a.settings.set("telegram.allow", str(OWNER))


class AccessTests(Base):
    def test_stranger_gets_no_reply_and_no_action(self):
        self.on()
        self.assertEqual(self.br.handle_update(upd(STRANGER, "/ma")), "")
        self.assertEqual(self.br.handle_update(upd(STRANGER, "/uj hack")), "")
        self.assertEqual(self.st.list_tasks(), [])

    def test_group_chat_ignored_even_for_owner(self):
        self.on()
        self.assertEqual(self.br.handle_update(upd(OWNER, "/ma", chat_type="group", chat_id=-100123)), "")
        self.assertEqual(self.br.handle_update(upd(OWNER, "/ma", chat_type="supergroup", chat_id=-1)), "")
        self.assertEqual(self.br.handle_update(upd(OWNER, "/ma", chat_type="channel", chat_id=-2)), "")

    def test_chat_id_must_equal_user_id(self):
        self.on()
        self.assertEqual(self.br.handle_update(upd(OWNER, "/ma", chat_id=STRANGER)), "")

    def test_bot_sender_ignored(self):
        self.on()
        self.assertEqual(self.br.handle_update(upd(OWNER, "/ma", is_bot=True)), "")

    def test_non_message_updates_ignored(self):
        self.on()
        self.assertEqual(self.br.handle_update({"update_id": 1, "edited_message": {}}), "")
        self.assertEqual(self.br.handle_update({"update_id": 2, "message": "x"}), "")
        self.assertEqual(self.br.handle_update({}), "")

    def test_malformed_never_raises(self):
        self.on()
        for bad in (None, [], {"message": {"chat": None, "from": None}}, {"message": {"chat": {"type": "private", "id": "x"}, "from": {"id": "x"}}}):
            try:
                self.br.handle_update(bad)
            except Exception as e:
                self.fail(repr(e))

    def test_allowlist_numeric_only(self):
        from alfred.settings import SettingError
        for bad in ("@nev", "abc", "1,2", "123456,@x", "1234567890123456"):
            with self.assertRaises(SettingError):
                self.a.settings.set("telegram.allow", bad)
        self.a.settings.set("telegram.allow", "12345,67890")

    def test_username_cannot_grant_access(self):
        self.on()
        u = upd(STRANGER, "/ma")
        u["message"]["from"]["username"] = "owner"
        self.assertEqual(self.br.handle_update(u), "")


class CommandTests(Base):
    def test_notify_mode_rejects_commands_but_stop_works(self):
        self.on("notify")
        self.assertIn("ki van kapcsolva", self.br.handle_update(upd(OWNER, "/ma")))
        self.assertEqual(self.st.list_tasks(), [])
        self.assertTrue(self.br.handle_update(upd(OWNER, "/stop")))

    def test_off_mode_stop_still_answers_owner(self):
        self.on("off")
        self.assertTrue(self.br.handle_update(upd(OWNER, "/stop")))

    def test_free_text_never_reaches_router(self):
        self.on()
        self.st.add_event("fontos", self.clock() )
        for t in ("töröld az 5. eseményt", "küldj levelet Péternek", "kérdezd meg a Claude-ot", "mentsd el"):
            r = self.br.handle_update(upd(OWNER, t))
            self.assertIn("vezérelt", r)
        self.assertEqual(len(self.st.list_events()), 1)

    def test_destructive_commands_do_not_exist(self):
        self.on()
        for c in ("/torol", "/delete", "/torles", "/kuld", "/send", "/visszaallit", "/restore", "/ask", "/claude"):
            self.assertIn("nem csinálom", self.br.handle_update(upd(OWNER, c + " 1")))

    def test_uj_creates_task(self):
        self.on()
        r = self.br.handle_update(upd(OWNER, "/uj tej venni"))
        self.assertIn("Felvettem", r)
        t = self.st.list_tasks()[0]
        self.assertEqual((t["title"], t["source"]), ("tej venni", "telegram"))

    def test_uj_old_message_not_executed(self):
        self.on()
        r = self.br.handle_update(upd(OWNER, "/uj régi", date=int(time.time()) - 3600))
        self.assertIn("régi", r)
        self.assertEqual(self.st.list_tasks(), [])

    def test_uj_empty_and_long(self):
        self.on()
        self.assertIn("Írd utána", self.br.handle_update(upd(OWNER, "/uj")))
        self.assertIn("hosszú", self.br.handle_update(upd(OWNER, "/uj " + "x" * 300)))

    def test_ma_counts_only_by_default(self):
        self.on()
        self.st.add_task("Kovács Béla számla 250 000 Ft")
        r = self.br.handle_update(upd(OWNER, "/ma"))
        self.assertIn("1 nyitott teendő", r)
        self.assertNotIn("Kovács", r)
        self.assertNotIn("250", r)

    def test_details_mask_money(self):
        self.on()
        self.a.settings.set("telegram.details", "1")
        self.st.add_task("hívni Pétert")
        self.st.add_task("számla befizetése 120 000 Ft")
        r = self.br.handle_update(upd(OWNER, "/teendok"))
        self.assertIn("hívni Pétert", r)
        self.assertNotIn("120", r)
        self.assertIn("pénzügyi adat", r)

    def test_teendok_default_counts(self):
        self.on()
        self.st.add_task("titkos")
        r = self.br.handle_update(upd(OWNER, "/teendok"))
        self.assertNotIn("titkos", r)

    def test_stop_calls_emergency_stop(self):
        self.on()
        called = []
        self.a.emergency_stop = lambda reason="": called.append(reason) or "Leállítva."
        self.assertEqual(self.br.handle_update(upd(OWNER, "/stop")), "Leállítva.")
        self.assertEqual(called, ["Telegram"])

    def test_nemit(self):
        self.on()
        self.a.notifier.notify("normal", "x", "t")
        self.assertIn("1 olvasatlan", self.br.handle_update(upd(OWNER, "/nemit")))

    def test_bot_suffix_in_command(self):
        self.on()
        self.assertIn("Parancsok", self.br.handle_update(upd(OWNER, "/sugo@alfred_bot")))


class PairingTests(Base):
    def test_full_pairing_needs_machine_approval(self):
        self.on("notify", allow=False)
        code = self.br.start_pairing()["code"]
        r = self.br.handle_update(upd(OWNER, f"/start {code}"))
        self.assertIn("jóvá", r)
        self.assertEqual(self.br.allow(), [])                       # még NINCS engedélyezve
        self.assertEqual(self.br.pairing_state()["pending"][0]["id"], OWNER)
        self.assertTrue(self.br.approve(OWNER))
        self.assertEqual(self.br.allow(), [OWNER])

    def test_wrong_code_ignored_and_limited(self):
        self.on("notify", allow=False)
        self.br.start_pairing()
        for i in range(5):
            self.assertEqual(self.br.handle_update(upd(STRANGER, "/start 000000")), "")
        self.assertFalse(self.br.pairing_state()["active"])          # 5 hiba után a párosítás lezár

    def test_code_expires(self):
        self.on("notify", allow=False)
        code = self.br.start_pairing()["code"]
        self.br.pair["exp"] = time.time() - 1
        self.assertEqual(self.br.handle_update(upd(OWNER, f"/start {code}")), "")
        self.assertEqual(self.br.pairing_state()["pending"], [])

    def test_code_single_use(self):
        self.on("notify", allow=False)
        code = self.br.start_pairing()["code"]
        self.br.handle_update(upd(OWNER, f"/start {code}"))
        self.assertEqual(self.br.handle_update(upd(STRANGER, f"/start {code}")), "")

    def test_pairing_turns_on_command_mode_a59(self):
        """A59 (win-2.01): a gépen jóváhagyott párosítás után a parancs-mód bekapcsol."""
        self.on("notify", allow=False)
        code = self.br.start_pairing()["code"]
        self.br.handle_update(upd(OWNER, f"/start {code}"))
        self.assertEqual(self.br.mode(), "notify")                  # jóváhagyás előtt még nem
        self.assertTrue(self.br.approve(OWNER))
        self.assertEqual(self.br.mode(), "command")
        self.assertIn("telegram_command_mode_on", [x["kind"] for x in self.st.audit_tail(30)])

    def test_pairing_does_not_override_off_a59(self):
        """A59: ha a Telegram ki van kapcsolva, a párosítás nem kapcsolja be."""
        self.on("off", allow=False)
        self.br.pair = {"code": "111111", "exp": time.time() + 60, "tries": 0}
        self.br.pending = [{"id": OWNER, "ts": "x"}]
        self.assertTrue(self.br.approve(OWNER))
        self.assertEqual(self.br.mode(), "off")

    def test_command_mode_after_pairing_still_blocks_destructive(self):
        """A59: parancs-módban is: szabad szöveg nem megy a routerhez, törlés/levélküldés Telegramról soha."""
        self.on("notify", allow=False)
        code = self.br.start_pairing()["code"]
        self.br.handle_update(upd(OWNER, f"/start {code}"))
        self.br.approve(OWNER)
        self.st.add_note("marad")
        for t in ("töröld az összes jegyzetet", "/torol 1", "küldj levelet Annának", "/level kuld"):
            self.br.handle_update(upd(OWNER, t))
        self.assertEqual(len(self.st.list_notes()), 1)
        self.assertIsNone(self.a.pending)

    def test_user_can_switch_back_to_notify(self):
        self.on("notify", allow=False)
        code = self.br.start_pairing()["code"]
        self.br.handle_update(upd(OWNER, f"/start {code}"))
        self.br.approve(OWNER)
        self.a.settings.set("telegram.mode", "notify")
        self.assertIn("ki van kapcsolva", self.br.handle_update(upd(OWNER, "/ma")))

    def test_approve_unknown_id_fails(self):
        self.assertFalse(self.br.approve(12345))

    def test_telegram_cannot_change_allowlist(self):
        self.on()
        for t in ("/allow 555", "/pair", "/start 123456 555", "/token x", "/mode command"):
            self.br.handle_update(upd(OWNER, t))
        self.assertEqual(self.br.allow(), [OWNER])

    def test_remove(self):
        self.on()
        self.assertTrue(self.br.remove(OWNER))
        self.assertEqual(self.br.allow(), [])
        self.assertFalse(self.br.remove(OWNER))


class SendTests(Base):
    def test_driver_attached_only_when_active(self):
        self.br.attach()
        self.assertNotIn("telegram", self.a.notifier.drivers)
        self.on("notify")
        self.br.attach()
        self.assertIn("telegram", self.a.notifier.drivers)

    def test_notification_is_minimal_by_default(self):
        self.on("notify")
        self.br.attach()
        self.a.notifier.notify("important", "chronos", "⏰ Emlékeztető: Kovács úr számlája 80 000 Ft", ttl_min=60)
        self.a.notifier.flush()
        self.assertEqual(len(self.fc.sent), 1)
        txt = self.fc.sent[0][1]
        self.assertNotIn("Kovács", txt)
        self.assertNotIn("80", txt)

    def test_brief_is_generic_externally(self):
        self.on("notify")
        self.br.attach()
        self.a.notifier.notify("normal", "brief", "☀ Jó reggelt", "titkos tartalom", sensitive=True)
        self.a.notifier.flush()
        self.assertEqual(self.fc.sent[0][1], "Új értesítés az Alfrédban.")

    def test_quiet_hours_hold(self):
        from datetime import datetime
        self.on("notify")
        self.br.attach()
        self.clock.t = datetime(2026, 11, 30, 23, 30)
        self.a.notifier.notify("normal", "x", "valami")
        self.a.notifier.flush()
        self.assertEqual(self.fc.sent, [])

    def test_failure_retries_not_lost(self):
        self.on("notify")
        self.br.attach()
        self.fc.fail = TelegramError("HTTP 429", retry_after=5, code=429)
        self.a.notifier.notify("important", "x", "valami")
        n = self.a.notifier.flush()
        self.assertEqual(n["failed"], 1)
        row = self.st.db.execute("SELECT status,attempts FROM outbox").fetchone()
        self.assertEqual((row["status"], row["attempts"]), ("pending", 1))

    def test_no_token_or_allow_raises(self):
        self.on("notify", allow=False)
        with self.assertRaises(TelegramError):
            self.br.send_text("Teszt: x")

    def test_channel_switch_off(self):
        self.on("notify")
        self.br.attach()
        self.a.settings.set("notify.telegram", "0")
        self.a.notifier.notify("important", "x", "valami")
        self.a.notifier.flush()
        self.assertEqual(self.fc.sent, [])

    def test_test_notification(self):
        self.on("notify")
        self.assertIn("elküldve", self.br.test_notification())
        self.assertEqual(self.fc.sent[0][0], OWNER)


class HelperTests(unittest.TestCase):
    def test_split(self):
        parts = split_text("a" * 5000)
        self.assertEqual([len(p) for p in parts], [4096, 904])
        self.assertEqual(split_text("rövid"), ["rövid"])
        self.assertTrue(all(len(p) <= 4096 for p in split_text(("sor\n" * 3000))))

    def test_mask_money(self):
        self.assertIn("pénzügyi", mask_money("Számla 1 200 000 Ft"))
        self.assertIn("pénzügyi", mask_money("fizetni kell"))
        self.assertEqual(mask_money("hívni Pétert"), "hívni Pétert")

    def test_token_never_in_errors(self):
        class Boom:
            def open(self, req, timeout=0):
                raise OSError("connect failed for https://api.telegram.org/botSECRET123/getMe")
        c = BotClient("SECRET123", opener=Boom())
        with self.assertRaises(TelegramError) as cm:
            c.get_me()
        self.assertNotIn("SECRET123", str(cm.exception))

    def test_http_error_retry_after(self):
        import io
        import urllib.error

        class E:
            def open(self, req, timeout=0):
                raise urllib.error.HTTPError("u", 429, "x", {}, io.BytesIO(json.dumps(
                    {"ok": False, "description": "Too Many", "parameters": {"retry_after": 7}}).encode()))
        with self.assertRaises(TelegramError) as cm:
            BotClient("T", opener=E()).send_message(1, "x")
        self.assertEqual((cm.exception.code, cm.exception.retry_after), (429, 7))


class PollTests(Base):
    def test_poll_processes_and_advances_offset(self):
        self.on()
        self.fc.updates = [upd(OWNER, "/uj egy", uidn=10), upd(OWNER, "/uj kettő", uidn=11)]
        self.assertEqual(self.br.poll_once(), 2)
        self.assertEqual(len(self.st.list_tasks()), 2)
        self.assertEqual(self.st.get_setting("telegram.offset"), "12")
        self.assertEqual(self.br.poll_once(), 0)                    # nem fut le kétszer
        self.assertEqual(len(self.st.list_tasks()), 2)
        self.assertEqual(len(self.fc.sent), 2)

    def test_poll_off_does_nothing(self):
        self.a.settings.set("telegram.mode", "off")
        self.fc.updates = [upd(OWNER, "/uj x")]
        self.assertEqual(self.br.poll_once(), 0)
        self.assertEqual(self.st.list_tasks(), [])

    def test_conflict_is_reported_not_raised(self):
        self.on()

        class C409(FakeClient):
            def get_updates(self, offset=0, timeout=0):
                raise TelegramError("Conflict", code=409)
        self.br._client, self.br._tok = C409(), "123456:TESTTOKEN"
        self.assertEqual(self.br.poll_once(), 0)
        self.assertIn("Conflict", self.br.last_error)

    def test_status_masks_ids(self):
        self.on()
        s = self.br.status()
        self.assertEqual(s["allow"], ["…333"])
        self.assertNotIn("token", json.dumps(s).lower().replace("has_token", ""))


if __name__ == "__main__":
    unittest.main()


class WebTelegramTests(unittest.TestCase):
    def setUp(self):
        import urllib.request
        from alfred.web import WebServer
        a, llm, st, clock = make(["ok"])
        a.home = tempfile.mkdtemp()
        a.settings = Settings(st)
        a.secrets = Secrets(a.home, FakePort())
        a.notifier = Notifier(st, a.settings, FakePort(), clock, a.bus)
        a.power = PowerManager(FakePort(), a.settings, None, a.bus)
        a.boot = []
        self.fc = FakeClient()
        a.telegram = TelegramBridge(a, lambda t: self.fc, clock)
        self.a = a
        self.srv = WebServer(a, "127.0.0.1", 0)
        self.srv.start_background()
        self.base = f"http://127.0.0.1:{self.srv.port}"
        self.tok = self.srv.app.token

    def tearDown(self):
        self.srv.close()

    def req(self, path, data=None):
        import urllib.error
        import urllib.request
        h = {"Authorization": "Bearer " + self.tok}
        if data is not None:
            h["Content-Type"] = "application/json"
            data = json.dumps(data).encode()
        r = urllib.request.Request(self.base + path, data=data, headers=h)
        try:
            with urllib.request.urlopen(r, timeout=10) as resp:
                return resp.status, json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode() or "{}")

    def test_pairing_via_ui_only(self):
        self.req("/api/secret", {"name": "telegram.token", "value": "1:ABC"})
        self.req("/api/settings", {"key": "telegram.mode", "value": "notify"})
        code = self.req("/api/telegram/pair", {"action": "start"})[1]["code"]
        self.a.telegram.handle_update(upd(OWNER, f"/start {code}"))
        st = self.req("/api/telegram")[1]
        self.assertEqual(st["pairing"]["pending"][0]["id"], OWNER)
        self.assertEqual(st["allow"], [])
        self.assertTrue(self.req("/api/telegram/pair", {"action": "approve", "id": OWNER})[1]["approved"])
        st = self.req("/api/telegram")[1]
        self.assertEqual(st["allow"], ["…333"])
        self.assertIn("telegram", self.a.notifier.drivers)
        code, r = self.req("/api/telegram/pair", {"action": "test"})
        self.assertEqual(code, 200)
        self.assertEqual(self.fc.sent[0][0], OWNER)

    def test_status_never_shows_token_or_code_after_start(self):
        self.req("/api/secret", {"name": "telegram.token", "value": "1:SUPERSECRET"})
        self.req("/api/telegram/pair", {"action": "start"})
        raw = json.dumps(self.req("/api/telegram")[1])
        self.assertNotIn("SUPERSECRET", raw)
        self.assertNotIn('"code"', raw)

    def test_read_only_mode_blocks(self):
        self.a.settings.set("mode.readonly", "1")
        self.assertEqual(self.req("/api/telegram/pair", {"action": "start"})[0], 409)

    def test_unknown_action(self):
        self.assertEqual(self.req("/api/telegram/pair", {"action": "x"})[0], 400)
