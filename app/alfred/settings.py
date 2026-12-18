"""Sémázott beállítások és titokkezelés (W1.3).

- Settings: kulcs → típus/alapérték/ellenőrzés; ismeretlen kulcs vagy rossz érték elutasítva; a tár a store `settings` táblája.
- Secrets: írható, de SOHA nem megjeleníthető (a felület csak azt látja, hogy van-e); a fájl a winport védelmével
  (Windows: DPAPI) tárolt, Linuxon 0600.
"""
import os
import re

from . import winport

HHMM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


class SettingError(ValueError):
    pass


def _bool(v):
    s = str(v).strip().lower()
    if s in ("1", "true", "igen", "be", "on"):
        return "1"
    if s in ("0", "false", "nem", "ki", "off"):
        return "0"
    raise SettingError("igen/nem érték kell")


def _repo(v):
    v = str(v).strip()
    if v and not re.match(r"^[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9._-]{1,100}$", v):
        raise SettingError("tulajdonos/név alak kell (pl. valaki/alfred)")
    return v


def _hhmm(v):
    v = str(v).strip()
    if not HHMM.match(v):
        raise SettingError("óra:perc kell (pl. 08:00)")
    return v


def _int(lo, hi):
    def f(v):
        try:
            n = int(str(v).strip())
        except ValueError:
            raise SettingError("egész szám kell")
        if not lo <= n <= hi:
            raise SettingError(f"{lo} és {hi} között")
        return str(n)
    return f


def _choice(*opts):
    def f(v):
        v = str(v).strip().lower()
        if v not in opts:
            raise SettingError("ezek egyike: " + ", ".join(opts))
        return v
    return f


def _upchoice(*opts):
    def f(v):
        v = str(v).strip().upper()
        if v not in opts:
            raise SettingError("ezek egyike: " + ", ".join(o or "(üres)" for o in opts))
        return v
    return f


def _dirpath(n=300):
    """Mappa útvonala – Windows-os „\\” is (a _text tiltotta, így Windowson nem lehetett beállítani)."""
    def f(v):
        v = str(v).strip().strip('"')
        if len(v) > n or re.search(r"[<>{}|?*\x00-\x1f]", v):
            raise SettingError(f"legfeljebb {n} karakteres mappaútvonal, tiltott jelek nélkül")
        return v
    return f


def _text(n):
    def f(v):
        v = " ".join(str(v).split())
        if len(v) > n or re.search(r"[<>{}\\]", v):
            raise SettingError(f"legfeljebb {n} karakter, jelek nélkül")
        return v
    return f


def _model(v):
    v = str(v).strip()
    if not re.fullmatch(r"[A-Za-z0-9._:/-]{1,60}", v):
        raise SettingError("modellnév (pl. qwen3:4b)")
    return v


def _idlist(v):
    ids = [x.strip() for x in str(v).replace(";", ",").split(",") if x.strip()]
    if len(ids) > 5 or not all(re.fullmatch(r"\d{5,15}", x) for x in ids):
        raise SettingError("legfeljebb 5 numerikus Telegram-azonosító, vesszővel")
    return ",".join(ids)


def _name(v):
    v = " ".join(str(v).split())
    if len(v) > 40 or re.search(r"[<>{}\[\]\\/]", v):
        raise SettingError("megszólítás: legfeljebb 40 karakter, jelek nélkül")
    return v


def _quick80(v):
    """A főoldal gyorsgombjai (UI-80 F5): legfeljebb 8 különböző azonosító a zárt katalógusból; üres = alap."""
    import json as _j
    from .ui80_home import parse_quick
    try:
        lst = parse_quick(v)
    except ValueError as e:
        raise SettingError(str(e))
    return _j.dumps(lst, ensure_ascii=False) if lst else ""


def _favs(v):
    """{"ügynök": ["mondat", …]} – ügynökönként legfeljebb 5, mondatonként legfeljebb 200 karakter (A36)."""
    import json as _j
    try:
        d = _j.loads(str(v or "{}"))
    except ValueError:
        raise SettingError("kedvencek: érvénytelen formátum")
    if not isinstance(d, dict) or len(d) > 40:
        raise SettingError("kedvencek: érvénytelen formátum")
    out = {}
    for k, lst in d.items():
        if not re.fullmatch(r"[a-z0-9_-]{2,30}", str(k)) or not isinstance(lst, list):
            raise SettingError("kedvencek: érvénytelen ügynök")
        lst = [" ".join(str(x).split())[:200] for x in lst if str(x).strip()]
        if len(lst) > 5:
            raise SettingError("ügynökönként legfeljebb 5 kedvenc")
        if lst:
            out[k] = lst
    return _j.dumps(out, ensure_ascii=False)


def _iso_ts(v):
    v = str(v).strip()
    if v and not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}", v):
        raise SettingError("időbélyeg: ÉÉÉÉ-HH-NNTÓÓ:PP:MM")
    return v


def _tiles(v):
    """7.0-A: az Áttekintés csempéinek elrendezése – [{"id", "size", "on"}, …]; a valós csempékre a TileHub igazítja."""
    import json as _j
    from .tiles import parse_layout
    try:
        return _j.dumps(parse_layout(v if v not in (None, "") else "[]"), ensure_ascii=False)
    except ValueError as e:
        raise SettingError(str(e))



def _fxlist(v):
    xs = [x.strip().upper() for x in str(v).split(",") if x.strip()]
    if not xs or len(xs) > 6 or any(not re.fullmatch(r"[A-Z]{3}", x) for x in xs):
        raise SettingError("devizakódok vesszővel, pl. EUR,USD (legfeljebb 6)")
    return ",".join(xs)


def _pct(v):
    try:
        f = float(str(v).replace(",", "."))
    except ValueError:
        raise SettingError("szám kell, pl. 1 vagy 0,5")
    if not 0.1 <= f <= 20:
        raise SettingError("0,1 és 20 közötti szám")
    return f"{f:g}"

# kulcs: (alapérték, ellenőrző, leírás)
SCHEMA = {
    "ui.lang": ("hu", _choice("hu", "en"), "felület nyelve"),
    "ui.scale": ("100", _int(85, 140), "szövegméret %"),
    "ui.view": ("team", _choice("team", "brain", "admin", "world"), "alapnézet induláskor"),
    "user.name": ("", _name, "megszólítás (az Univerzum üdvözlésében)"),
    "ui.onboarded": ("0", _bool, "az első indítási varázsló lefutott"),
    "ui.theme": ("alap", _choice("alap", "jarvis", "fekete"), "az Áttekintés témája: alap (zöld) / jarvis / fekete (fekete lyuk)"),
    "weather.city": ("", _text(60), "időjárás városa az Áttekintésen (üres = nincs; a név és a koordináta az Open-Meteo-hoz megy)"),
    "ui.tiles": ("[]", _tiles, "az Áttekintés csempéinek sorrendje, mérete, be/ki (7.0)"),
    "ui.quick80": ("", _quick80, "a főoldal 8 gyorsgombja a zárt katalógusból (UI-80 F5); üres = alap"),
    "ui.favs": ("{}", _favs, "kedvenc gyorsparancsok ügynökönként (legfeljebb 5)"),
    "ui.last_seen": ("", _iso_ts, "az Univerzum utolsó megnyitása (belső)"),
    "notify.quiet.enabled": ("1", _bool, "csendes órák"),
    "notify.quiet.from": ("22:00", _hhmm, "csendes órák kezdete"),
    "notify.quiet.to": ("07:00", _hhmm, "csendes órák vége"),
    "notify.dnd": ("0", _bool, "ne zavarj"),
    "mail.vip": ("", _text(600), "VIP-feladók a levél-triázshoz: címek vagy domainek vesszővel (pl. fonok@ceg.hu, ugyfel.hu)"),
    "notify.game": ("1", _bool, "játék mód: játék közben nincs felugró"),
    "notify.windows": ("1", _bool, "Windows-értesítés"),
    "power.keepalive.ac": ("10", _int(0, 120), "modell memóriában tartása töltőn (perc)"),
    "power.keepalive.battery": ("2", _int(0, 60), "modell memóriában tartása akkun (perc)"),
    "power.low_battery": ("20", _int(5, 50), "alacsony akku küszöb %"),
    "power.allow_big_model": ("0", _bool, "nagy (8B) modell engedélyezése"),
    "company.name": ("", _text(80), "cégnév (megrendelésen, levélben)"),
    "company.currency": ("HUF", _upchoice("HUF", "EUR", "USD"), "alap pénznem a beszerzésben"),
    "company.incoterm": ("", _upchoice("", "EXW", "FCA", "CPT", "CIP", "DAP", "DPU", "DDP", "FAS", "FOB", "CFR", "CIF"), "alapértelmezett Incoterms"),
    "company.payment_days": ("", _text(10), "alap fizetési határidő (nap) a megrendelésen"),
    "company.lead_days": ("", _text(10), "szokásos szállítási idő (munkanap)"),
    "company.unit": ("db", _text(20), "leggyakoribb mértékegység"),
    "procurement.reply_days": ("5", _int(1, 30), "ajánlatkérésre várt válaszidő (nap)"),
    "report.daily_at": ("", lambda v: _hhmm(v) if str(v).strip() else "", "napi beszámoló időpontja (üres: csak kérésre)"),
    "assistant.style": ("formalis", _choice("formalis", "barati", "tomor"), "az Alfréd stílusa: formális inas / barátságos társ / tömör munkatárs"),
    "user.address": ("", _name, "megszólítás a válaszokban és a beszámolóban (pl. Péter)"),
    "reply.auto_short": ("1", _bool, "rövid válasz mód magától: akkun, hangnál, Telegramon"),
    "text.autopolish": ("1", _bool, "a modell válaszainak szabály-alapú magyar csiszolása"),
    "startup.mode": ("light", _choice("light", "full"), "indulás bejelentkezéskor: light = csak a mag, a „megjött apu” indít mindent; full = minden azonnal"),
    "wake.open": ("kiosk", _choice("kiosk", "window", "none"), "ébresztés után: Kijelző mód / Alfréd-ablak / semmi"),
    "wake.greet": ("1", _bool, "ébresztéskor hangos köszöntés és napi beszámoló"),
    "voice.device": ("AirPods", _text(80), "a hangmód fülhallgatója (a Windows-eszköznév része)"),
    "voice.button": ("1", _bool, "a fülhallgató lejátszás/szünet gombja = kérdezés (közben a zenét nem állítja meg)"),
    "voice.listen": ("0", _bool, "folyamatos ébresztőszó: „Alfréd, …” vagy „megjött apu” (a mikrofon nyitva marad, több áramot fogyaszt)"),
    "voice.wake_word": ("Alfréd", _text(30), "az ébresztőszó (a mondat elején: „Alfréd, mi van a naptáramban?”)"),
    "voice.listen_any_mic": ("1", _bool, "ébresztőszó a gép saját mikrofonján is, ha nincs csatlakoztatott fülhallgató"),
    "voice.listen_battery": ("0", _bool, "ébresztőszó akkuról is (alapból csak töltőn figyel)"),
    "voice.idle_min": ("30", _int(5, 240), "a hangmód ennyi perc csend után kikapcsol"),
    "voice.piper_voice": ("", _text(80), "a felolvasás Piper-hangja (üres: az első telepített)"),
    "focus.guard": ("0", _bool, "fókuszőr: a fókuszblokk alatt szól a zavarónak jelölt programnál"),
    "focus.apps": ("tiktok,instagram,facebook,youtube,netflix,steam", _text(300), "zavarónak jelölt programok/oldalak (vesszővel)"),
    "steve.model": ("qwen2.5-coder:3b", _model, "Steve (kódolás) helyi kódmodellje"),
    "kb.embed_model": ("bge-m3", _model, "a tudástár szemantikus keresésének helyi beágyazó modellje (menu E telepíti)"),
    "kb.watch": ("1", _bool, "a tudástár figyelt mappáinak újraindexelése óránként (csak teljes indításban)"),
    "scout.domains": ("", _text(400), "Scout ezeket a domaineket olvashatja (vesszővel; üres = minden publikus oldal)"),
    "update.repo": ("", _repo, "a távfrissítés forrása: GitHub-repó tulajdonos/név alakban (csak olvasó tokennel)"),
    "update.auto_download": ("1", _bool, "Ultron magától letölti (de NEM telepíti) az újabb kiadást"),
    "ultron.enabled": ("1", _bool, "Ultron háttérfelügyelet (engedélylista: figyel, javít, letölt)"),
    "jerome.music_dir": ("", _dirpath(), "Jerome helyi zenemappája (üres = a Windows Zene mappa)"),
    "invoice.watch_dir": ("", _dirpath(), "számlák figyelt mappája: az ide kerülő számla az ellenőrzési sorba megy (6.0)"),
    "invoice.mail_folder": ("", _text(120), "levélmappa, amelynek számla-mellékletei az ellenőrzési sorba mennek (pl. Szamlak)"),
    "invoice.model": ("1", _bool, "hiányzó számlamezőnél a helyi modell karanténban próbálkozhat (eszköz nélkül, kóddal ellenőrizve)"),
    "eval.auto": ("1", _bool, "új verzió első indulásakor lefut az Alfréd-mérleg (kódos csoportok, modell nélkül)"),
    "forge.enabled": ("1", _bool, "ütemezett (csak olvasó) feladatok futtatása (csak teljes indításban)"),
    "calendar.workday_swaps": ("", _text(400), "áthelyezett munkanapok: +ÉÉÉÉ-HH-NN munkanap, -ÉÉÉÉ-HH-NN pihenőnap"),
    "knowledge.quota_gb": ("60", _int(5, 500), "a letöltött tudásbázisok összmérete legfeljebb (GB)"),
    "mode.readonly": ("0", _bool, "csak olvasás mód: nem olvasó eszköz tiltva"),
    "gcal.enabled": ("0", _bool, "Google Naptár olvasása a mcp.toml gcal_list eszközével (Tervező, szabad időpont, ütközések)"),
    "plan.mode": ("1", _bool, "terv mód: többlépéses kérésnél előbb terv, elfogadás után végrehajtás"),
    "telegram.mode": ("off", _choice("off", "notify", "command"), "Telegram: ki / csak értesítés / parancs-mód"),
    "telegram.allow": ("", _idlist, "engedélyezett numerikus Telegram-azonosítók"),
    "telegram.details": ("0", _bool, "Telegramon részletek (címek) is – alapból csak számok"),
    "notify.telegram": ("1", _bool, "értesítés Telegramra (ha be van kötve)"),
    "watch.quicksilver.enabled": ("1", _bool, "Quicksilver levélfigyelő (30 perc, akkun 60; csendes órákban szünetel) – E3"),
    "watch.quicksilver.consent": ("0", _bool, "Quicksilver: jóváhagyva, hogy a postafiókot figyelje (egyszeri)"),
    "watch.falcon.enabled": ("1", _bool, "Falcon árfolyamfigyelő (MNB) – E3"),
    "watch.falcon.consent": ("0", _bool, "Falcon: jóváhagyva az MNB-lekérés a háttérben (egyszeri)"),
    "watch.falcon.currencies": ("EUR,USD,CHF", _fxlist, "Falcon: figyelt devizák vesszővel (legfeljebb 6)"),
    "watch.falcon.pct": ("1", _pct, "Falcon: napi változás küszöbe %-ban – fölötte kártya a Rád vár sorba"),
    "watch.wong.enabled": ("1", _bool, "Wong naptár-szinkron – E3"),
    "watch.wong.consent": ("0", _bool, "Wong: jóváhagyva a külső naptárak háttér-beolvasása (egyszeri)"),
    "watch.antman.enabled": ("1", _bool, "Ant-Man beérkező-figyelő: számlamappa és számla-levélmappa – E3"),
    "world.offline": ("0", _bool, "Világ: offline mód (nincs hálózati lekérdezés, csak a gyorsítótár)"),
    "world.auto": ("0", _bool, "Világ: automatikus frissítés 30 percenként (alapból kézi)"),
    "model.quick": ("qwen3:4b", _model, "gyors modell (útválasztás, brief)"),
    "model.normal": ("qwen3:4b", _model, "normál modell (beszélgetés, átírás)"),
    "model.big": ("qwen3:8b", _model, "nagy modell (kutatás, kód) – csak ha engedett"),
    "model.vision": ("qwen2.5vl:7b", _model, "képmodell (5.0: kép leírása, szöveg a képről) – menu.cmd → képmodell letöltése"),
    "model.auto": ("0", _bool, "csevegőmodell a mérés alapján: a „mérd meg a modelleket” legjobb eredménye (5.0; alapból ki)"),
    "mcp.readonly": ("1", _bool, "külső MCP-szerverek: csak az olvasó (risk = read) eszközök futhatnak; 0 = az írók is, jóváhagyással (5.0)"),
    "model.online": ("0", _bool, "online AI engedélyezése (pénzügyi adat nélkül, jóváhagyással)"),
    "digest.time": ("08:00", _hhmm, "napi vezetői brief ideje"),
    "digest.enabled": ("1", _bool, "napi vezetői brief"),
    "evening.time": ("17:00", _hhmm, "esti zárás ideje"),
    "evening.enabled": ("1", _bool, "esti zárás"),
}

SECRET_NAMES = ("github.token", "backup.password", "telegram.token", "ntfy.topic", "oracle.key", "mail.password", "google.token",
                "ical.urls", "caldav.password", "todoist.token", "trello.key", "trello.token",     # W5.9–10
                "brave.key",                                                                        # 6.0 (G4)
                "github.issues_token")                                                              # 8.05: Steve-feladat → issue


class Settings:
    def __init__(self, store):
        self.store = store

    def get(self, key: str) -> str:
        if key not in SCHEMA:
            raise SettingError("ismeretlen beállítás: " + key)
        return self.store.get_setting(key, SCHEMA[key][0])

    def flag(self, key: str) -> bool:
        return self.get(key) == "1"

    def set(self, key: str, value) -> str:
        if key not in SCHEMA:
            raise SettingError("ismeretlen beállítás: " + key)
        v = SCHEMA[key][1](value)
        self.store.set_setting(key, v)
        return v

    def all(self) -> dict:
        return {k: {"value": self.get(k), "default": d[0], "label": d[2]} for k, d in SCHEMA.items()}


class Secrets:
    def __init__(self, directory: str, port=None):
        self.dir = os.path.join(directory, "secrets")
        self.port = port or winport.get_port()

    def _path(self, name: str) -> str:
        if name not in SECRET_NAMES:
            raise SettingError("ismeretlen titok: " + name)
        return os.path.join(self.dir, name + ".bin")

    def set(self, name: str, value: str) -> None:
        p = self._path(name)
        os.makedirs(self.dir, exist_ok=True)
        tmp = p + ".tmp"
        try:
            blob = self.port.protect(value.encode("utf-8"))
        except Exception as e:
            if type(e).__name__ == "PortLocked":              # M1.4: hordozható mód, még nincs feloldva
                raise SettingError(str(e))
            raise
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(blob)
        self.port.retry(lambda: os.replace(tmp, p))

    def get(self, name: str):
        """Csak a mag belső használatára (pl. Telegram-híd); a webes API soha nem adja ki."""
        p = self._path(name)
        if not os.path.exists(p):
            return None
        with open(p, "rb") as f:
            raw = f.read()
        try:
            return self.port.unprotect(raw).decode("utf-8")
        except Exception as e:
            if type(e).__name__ == "PortLocked":        # M1.4: hordozható mód, még nincs feloldva
                return None
            raise

    def has(self, name: str) -> bool:
        return os.path.exists(self._path(name))

    def delete(self, name: str) -> bool:
        p = self._path(name)
        if os.path.exists(p):
            os.remove(p)
            return True
        return False

    def status(self) -> dict:
        """Mi van beállítva – érték nélkül."""
        return {n: self.has(n) for n in SECRET_NAMES}
