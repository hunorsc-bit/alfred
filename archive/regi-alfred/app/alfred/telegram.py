"""Telegram-csatorna (W5.6–W5.8, A13/A14, A59): „Csak értesítés" a párosításig; a gépen jóváhagyott párosítás után
parancs-mód (A59, win-2.01) – a felhasználó bármikor visszaállíthatja „Csak értesítés"-re vagy kikapcsolhatja.

Biztonsági elvek (K16 tesztelt):
- Csak a tulajdonos NUMERIKUS azonosítója (engedélylista); magáncsevegés; csoportban/csatornán nem reagál; idegen feladónak NEM válaszol.
- Párosítás: a gépen (a felületen) indított egyszeri kód + a gépen jóváhagyott kártya. Az engedélylista és a token CSAK a helyi
  alkalmazásból módosítható – Telegramról soha.
- Parancs-mód: zárt, vezérelt készlet (/ma /teendok /naptar /uj /allapot /nemit /level /stop). Szabad szöveg NEM kerül az
  útválasztóhoz, pusztító vagy külső művelet (törlés, levélküldés, külső AI) Telegramról SOHA; /stop mindig működik.
- Kimenő tartalom minimális: alapból csak számok; a részletek külön beállításra; pénzügyi adat soha (maszkolva).
- Kifelé csak HTTPS kapcsolat (hosszú lekérdezés), bejövő port nincs. A token sosem kerül naplóba/hibaszövegbe.
"""
import hmac
import json
import re
import secrets as _secrets
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime

API = "https://api.telegram.org"
MAX_LEN = 4096
PAIR_TTL = 600
PAIR_TRIES = 5
OLD_CMD_SEC = 300
COMMANDS = ("/ma", "/teendok", "/naptar", "/uj", "/allapot", "/nemit", "/level", "/stop", "/start", "/sugo")
MONEY_RE = re.compile(r"(\d[\d .]{2,}\s*(ft|huf|eur|euro|usd|\$|€))|\b(szamla|számla|osszeg|összeg|fizet\w*|utal\w*|ar(ajanlat|ajánlat)|keret)\b|[€$]\s*\d", re.I)


class TelegramError(Exception):
    def __init__(self, msg, retry_after=None, code=None):
        super().__init__(msg)
        self.retry_after, self.code = retry_after, code


def mask_money(text: str) -> str:
    """Pénzügyi jellegű sorok kimaszkolása (A13: pénzügyi adat Telegramra soha)."""
    out = []
    for line in str(text).splitlines():
        out.append("[pénzügyi adat – az alkalmazásban]" if MONEY_RE.search(line) else line)
    return "\n".join(out)


def split_text(text: str, n: int = MAX_LEN) -> list:
    text = str(text) or " "
    parts = []
    while len(text) > n:
        cut = text.rfind("\n", 0, n)
        cut = cut if cut > n // 2 else n
        parts.append(text[:cut])
        text = text[cut:].lstrip("\n")
    parts.append(text)
    return parts


class BotClient:
    """Minimális Bot API-kliens (urllib, HTTPS). A token csak itt él; a hibaszövegből kimaszkolva."""

    def __init__(self, token: str, opener=None, base: str = API):
        self.token, self.base = token, base
        self.opener = opener or urllib.request.build_opener()

    def _call(self, method: str, payload: dict, timeout: float = 35):
        url = f"{self.base}/bot{self.token}/{method}"
        req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json"})
        try:
            with self.opener.open(req, timeout=timeout) as r:
                d = json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            ra, body = None, {}
            try:
                body = json.loads(e.read().decode())
                ra = (body.get("parameters") or {}).get("retry_after")
            except Exception:
                pass
            raise TelegramError(self._clean(f"HTTP {e.code}: {body.get('description', '')}"), retry_after=ra, code=e.code)
        except (urllib.error.URLError, OSError, ValueError) as e:
            raise TelegramError(self._clean("hálózati hiba: " + str(e)[:120]))
        if not d.get("ok"):
            raise TelegramError(self._clean(str(d.get("description", "hiba"))), code=d.get("error_code"))
        return d.get("result")

    def _clean(self, s: str) -> str:
        return s.replace(self.token, "***") if self.token else s

    def get_updates(self, offset: int = 0, timeout: int = 25) -> list:
        return self._call("getUpdates", {"offset": offset, "timeout": timeout, "allowed_updates": ["message"]},
                          timeout=timeout + 10) or []

    def send_message(self, chat_id: int, text: str):
        return self._call("sendMessage", {"chat_id": int(chat_id), "text": text, "disable_web_page_preview": True})

    def get_me(self) -> dict:
        return self._call("getMe", {}, timeout=10)

    def download_file(self, file_id: str, limit: int = 20 * 1024 * 1024) -> bytes:
        """W11: hangjegyzet letöltése (getFile → fájl-URL a Telegram saját kiszolgálóján)."""
        info = self._call("getFile", {"file_id": str(file_id)}, timeout=20) or {}
        fp = str(info.get("file_path") or "")
        if not fp or ".." in fp or int(info.get("file_size") or 0) > limit:
            raise TelegramError("a hangfájl nem tölthető le")
        req = urllib.request.Request(f"{self.base}/file/bot{self.token}/{fp}")
        try:
            with self.opener.open(req, timeout=60) as r:
                data = r.read(limit + 1)
        except (urllib.error.URLError, OSError) as e:
            raise TelegramError(self._clean("hálózati hiba: " + str(e)[:120]))
        if len(data) > limit:
            raise TelegramError("túl nagy hangfájl")
        return data


class TelegramBridge:
    def __init__(self, alfred, client_factory=None, clock=datetime.now):
        self.a = alfred
        self.client_factory = client_factory or (lambda token: BotClient(token))
        self.clock = clock
        self.lock = threading.Lock()
        self.pair = None                 # {"code","exp","tries"} – csak memóriában
        self.pending = []                # [{"id": numerikus azonosító, "ts"}] – a gépen jóváhagyandó
        self.denied = {}                 # azonosító -> darab (naplózáshoz, nem válaszolunk)
        self.last_error = ""
        self.stop = threading.Event()
        self.thread = None
        self._client = None
        self._tok = None

    # ------------------------------------------------------------ beállítások
    def _st(self):
        return self.a.settings

    def mode(self) -> str:
        return self._st().get("telegram.mode")

    def allow(self) -> list:
        raw = self._st().get("telegram.allow")
        return [int(x) for x in raw.split(",") if x.strip().isdigit()]

    def details_on(self) -> bool:
        return self._st().flag("telegram.details")

    def token(self) -> str:
        try:
            return self.a.secrets.get("telegram.token") or ""
        except Exception:
            return ""

    def client(self):
        tok = self.token()
        if not tok:
            return None
        if self._client is None or tok != self._tok:
            self._client, self._tok = self.client_factory(tok), tok
        return self._client

    def active(self) -> bool:
        return self.mode() != "off" and bool(self.token())

    # ------------------------------------------------------------ kimenő értesítés
    def send_text(self, text: str):
        """Notifier-meghajtó: minden engedélyezett azonosítóra, 4096-nál darabolva. Hiba: kivétel (a kimenő sor újrapróbálja)."""
        cl = self.client()
        ids = self.allow()
        if cl is None or not ids:
            raise TelegramError("nincs token vagy engedélyezett azonosító")
        if not self.details_on() and not text.startswith("Teszt:"):      # alapból minimális: nincs cím, név, összeg
            text = ("⏰ Emlékeztető esedékes – a részletek az Alfrédban." if text.lstrip().startswith("⏰")
                    else "Új értesítés az Alfrédban.")
        text = mask_money(text)
        for cid in ids:
            for part in split_text(text):
                cl.send_message(cid, part)

    def attach(self):
        """Bekötés a Notifier-be (csak ha be van kapcsolva és van token)."""
        nt = getattr(self.a, "notifier", None)
        if nt is None:
            return
        if self.active():
            nt.drivers["telegram"] = self.send_text
        else:
            nt.drivers.pop("telegram", None)

    def test_notification(self) -> str:
        self.send_text("Teszt: az Alfréd Telegram-értesítése működik.")
        return "Teszt-értesítés elküldve."

    # ------------------------------------------------------------ párosítás (a gépen indítva és jóváhagyva)
    def start_pairing(self) -> dict:
        with self.lock:
            code = f"{_secrets.randbelow(10 ** 6):06d}"
            self.pair = {"code": code, "exp": time.time() + PAIR_TTL, "tries": 0}
            self.pending = []
        self.a.store.audit("telegram_pair_start", {}, "user")
        return {"code": code, "ttl": PAIR_TTL}

    def pairing_state(self) -> dict:
        with self.lock:
            p = self.pair
            live = bool(p and p["exp"] > time.time())
            return {"active": live, "ttl": int(p["exp"] - time.time()) if live else 0, "pending": list(self.pending)}

    def _try_code(self, uid: int, code: str) -> bool:
        with self.lock:
            p = self.pair
            if not p or p["exp"] <= time.time():
                return False
            p["tries"] += 1
            ok = hmac.compare_digest(p["code"], code)
            if p["tries"] >= PAIR_TRIES and not ok:
                self.pair = None
            if ok:
                self.pair = None
                self.pending = [{"id": uid, "ts": self.clock().strftime("%Y-%m-%dT%H:%M:%S")}]
            return ok

    def approve(self, uid: int) -> bool:
        """A felhasználó a gépen jóváhagyja a párosítandó azonosítót."""
        with self.lock:
            if not any(x["id"] == uid for x in self.pending):
                return False
            self.pending = [x for x in self.pending if x["id"] != uid]
        ids = self.allow()
        if uid not in ids:
            ids.append(uid)
        self._st().set("telegram.allow", ",".join(str(i) for i in ids[:5]))
        self.a.store.audit("telegram_paired", {"id_tail": str(uid)[-3:]}, "user")
        if self.mode() == "notify":
            # A59 (win-2.01): a gépen jóváhagyott párosítás után a parancs-mód bekapcsol. A zárt parancskészlet,
            # a „pusztító/külső művelet soha" és a pénzügyi maszkolás változatlan. A „ki" állapotot nem írja felül.
            self._st().set("telegram.mode", "command")
            self.a.store.audit("telegram_command_mode_on", {"reason": "A59: párosítás után"}, "gate")
        return True

    def reject(self, uid: int) -> bool:
        with self.lock:
            n = len(self.pending)
            self.pending = [x for x in self.pending if x["id"] != uid]
            return len(self.pending) < n

    def remove(self, uid: int) -> bool:
        ids = self.allow()
        if uid not in ids:
            return False
        ids.remove(uid)
        self._st().set("telegram.allow", ",".join(str(i) for i in ids))
        self.a.store.audit("telegram_unpaired", {"id_tail": str(uid)[-3:]}, "user")
        return True

    # ------------------------------------------------------------ bejövő feldolgozás
    def handle_update(self, u: dict) -> str:
        """Egy frissítés feldolgozása; visszaadja a válasz szövegét (vagy ''-t, ha nem válaszolunk). Soha nem dob."""
        try:
            m = u.get("message")
            if not isinstance(m, dict):
                return ""
            chat, frm = m.get("chat") or {}, m.get("from") or {}
            uid, cid = frm.get("id"), chat.get("id")
            text = str(m.get("text") or "").strip()
            if chat.get("type") != "private" or not isinstance(uid, int) or uid != cid or frm.get("is_bot"):
                return ""                                           # csoport, csatorna, bot: nem reagálunk
            if uid not in self.allow():
                mm = re.match(r"^/start\s+(\d{6})$", text)
                if mm and self._try_code(uid, mm.group(1)):
                    return "A kérés megvan. Hagyd jóvá az Alfréd alkalmazásban (Beállítások → Telegram)."
                self.denied[uid] = self.denied.get(uid, 0) + 1
                if self.denied[uid] in (1, 10, 100):
                    self.a.store.audit("telegram_denied", {"id_tail": str(uid)[-3:], "n": self.denied[uid]}, "telegram")
                return ""                                           # idegennek nem válaszolunk
            if isinstance(m.get("voice"), dict) or isinstance(m.get("audio"), dict):
                return self.voice_note(m)
            return self.command(text, int(m.get("date") or 0))
        except Exception:
            return "Hiba történt; az Alfréd alkalmazásban nézd meg."

    def voice_note(self, m: dict) -> str:
        """W11: hangjegyzet → helyi átírás → Postaláda. NEM megy az útválasztóhoz (zárt parancskészlet marad),
        és a szöveget nem küldjük vissza Telegramra (ott csak a visszaigazolás megy)."""
        v = m.get("voice") or m.get("audio") or {}
        if int(v.get("duration") or 0) > 300:
            return "A hangjegyzet legfeljebb 5 perces lehet."
        voice = getattr(self.a.toolbox, "voice", None)
        if voice is None or not voice.status().get("stt"):
            return "A gépen nincs telepítve a beszédfelismerés (menu.cmd → H)."
        try:
            data = self.client().download_file(v.get("file_id", ""))
            wav = voice.to_wav(data)
            lk = getattr(self.a, "web_lock", None)              # W6: beszédfelismerés és modell soha nem egyszerre
            if lk is not None and not lk.acquire(timeout=180):
                return "Az Alfréd most foglalt – küldd el újra a hangjegyzetet pár perc múlva."
            try:
                text = voice.transcribe(wav, timeout=240, max_sec=300)
            finally:
                if lk is not None:
                    lk.release()
        except Exception as e:
            from .voice import VoiceError
            return f"A hangjegyzetet nem tudtam átírni: {e}" if isinstance(e, (VoiceError, TelegramError)) else "A hangjegyzetet nem tudtam átírni."
        if not text.strip():
            return "A hangjegyzetben nem hallottam beszédet."
        nt = getattr(self.a, "notifier", None)
        title = "Hangjegyzet (Telegram) – " + " ".join(text.split()[:8]) + ("…" if len(text.split()) > 8 else "")
        if nt is not None:
            nt.notify("normal", "herald", title[:120], text[:4000], dedupe_key="tgvoice:" + str(v.get("file_unique_id") or v.get("file_id"))[:40])
        self.a.store.audit("telegram_voice_note", {"words": len(text.split())}, "telegram")
        return f"Megkaptam és átírtam ({len(text.split())} szó) – a Postaládában van."

    def command(self, text: str, msg_ts: int = 0) -> str:
        if not text.startswith("/"):
            return "Telegramról csak a vezérelt parancsokat értem: /sugo"
        cmd, _, arg = text.partition(" ")
        cmd = cmd.split("@")[0].lower()
        arg = arg.strip()
        if cmd == "/stop":                                           # mindig működik (A14), módtól függetlenül
            return self.a.emergency_stop("Telegram")[:300]
        if self.mode() != "command":
            return "A parancs-mód ki van kapcsolva (Csak értesítés). Az Alfréd alkalmazásban kapcsolhatod be."
        if cmd not in COMMANDS:
            return "Ezt Telegramról nem csinálom. Az Alfréd alkalmazásban kérd. Parancsok: /sugo"
        if msg_ts and cmd == "/uj" and time.time() - msg_ts > OLD_CMD_SEC:
            return "Ez a parancs régi volt, nem futtattam le. Küldd újra, ha még kell."
        st, a = self.a.store, self.a
        now = self.clock()
        d = self.details_on()
        if cmd in ("/sugo", "/start"):
            return ("Parancsok: /ma /teendok /naptar /uj <mit> /allapot /nemit /level /stop. "
                    "Törlés, levélküldés, külső AI innen nem megy – azt az alkalmazásban kérd.")
        if cmd == "/ma":
            from datetime import timedelta
            d0 = now.replace(hour=0, minute=0, second=0, microsecond=0)
            evs = st.list_events(d0, d0 + timedelta(days=1), "event")
            tk = [t for t in st.list_tasks(active_only=True) if not t.get("agent")]
            late = [t for t in tk if t.get("due") and str(t["due"])[:10] < d0.date().isoformat()]
            head = f"Ma: {len(evs)} esemény, {len(tk)} nyitott teendő" + (f", ebből {len(late)} lejárt." if late else ".")
            if d:
                head += "\n" + "\n".join([f"• {e['due'][11:16] if e.get('has_time') else 'egész nap'} {e['title']}" for e in evs[:6]]
                                          + [f"• #{t['id']} {t['title']}" for t in tk[:6]])
            return mask_money(head)
        if cmd == "/teendok":
            tk = [t for t in st.list_tasks(active_only=True) if not t.get("agent")]
            if not d:
                return f"{len(tk)} nyitott teendő. (A címek megjelenítése: Beállítások → Telegram részletek.)"
            return mask_money("\n".join(f"#{t['id']} {t['title']}" for t in tk[:15]) or "Nincs nyitott teendő.")
        if cmd == "/naptar":
            from datetime import timedelta
            evs = [e for e in st.list_events(now, now + timedelta(days=7), "event")]
            if not d:
                return f"A következő 7 napban {len(evs)} esemény van."
            return mask_money("\n".join(f"{e['due'][:16].replace('T', ' ')} {e['title']}" for e in evs[:10]) or "Nincs esemény.")
        if cmd == "/uj":
            if not arg:
                return "Írd utána, mit vegyek fel: /uj tej venni"
            if len(arg) > 200:
                return "Túl hosszú (legfeljebb 200 karakter)."
            tid = st.add_task(arg, source="telegram")
            st.audit("task_added_telegram", {"id": tid}, "telegram")
            return f"Felvettem: #{tid}."
        if cmd == "/allapot":
            sm = a.sysmon
            if not sm:
                return "Nincs rendszerfigyelő."
            snap = sm.snapshot()
            lvl, _why = sm.level(snap)
            return f"Rendszer: {lvl}." + (f" Hő: {round(snap['temp'])}°." if snap.get("temp") is not None else "")
        if cmd == "/nemit":
            nt = getattr(a, "notifier", None)
            n = nt.unread_count() if nt else 0
            return f"{n} olvasatlan értesítésed van az Alfrédban."
        if cmd == "/level":
            ml = getattr(a.toolbox, "mail", None)
            if not ml or not ml.configured():
                return "A levelezés nincs bekötve."
            return "A leveleket az alkalmazásban nézd meg (itt csak darabszámot adnék, ha be van kötve)."
        return "Ismeretlen parancs."

    # ------------------------------------------------------------ hosszú lekérdezés
    def poll_once(self, timeout: int = 0) -> int:
        cl = self.client()
        if cl is None or self.mode() == "off":
            return 0
        off = int(self.a.store.get_setting("telegram.offset", "0") or 0)
        try:
            ups = cl.get_updates(off, timeout)
        except TelegramError as e:
            self.last_error = str(e)
            if e.code == 409:                                        # őrszem: másik példány is olvassa a botot
                self.a.store.audit("telegram_conflict", {}, "telegram")
            return 0
        self.last_error = ""
        n = 0
        for u in ups:
            uid = u.get("update_id", 0)
            reply = self.handle_update(u)
            self.a.store.set_setting("telegram.offset", str(uid + 1))   # előbb léptetünk: egy frissítés kétszer nem fut
            if reply:
                try:
                    for part in split_text(mask_money(reply)):
                        cl.send_message((u.get("message") or {}).get("chat", {}).get("id"), part)
                except TelegramError as e:
                    self.last_error = str(e)
            n += 1
        return n

    def _loop(self):
        while not self.stop.is_set():
            if not self.active():
                self.stop.wait(5)
                continue
            try:
                self.poll_once(25)
            except Exception as e:
                self.last_error = str(e)[:120]
            self.stop.wait(1)

    def start(self):
        self.attach()
        if self.thread is None:
            self.thread = threading.Thread(target=self._loop, daemon=True)
            self.thread.start()

    def close(self):
        self.stop.set()

    def status(self) -> dict:
        ids = self.allow()
        return {"mode": self.mode(), "has_token": bool(self.token()), "allow": ["…" + str(i)[-3:] for i in ids],
                "allow_ids": ids, "details": self.details_on(), "pairing": self.pairing_state(),
                "last_error": self.last_error, "running": bool(self.thread and self.thread.is_alive())}
