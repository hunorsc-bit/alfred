"""Terminál: beszélgetés és parancsok. Az emlékeztetők külön szálon jelennek meg."""

import os
import shutil
import sys
import threading
from datetime import datetime

from . import __version__
from . import portable
from . import health
from .core import Alfred
from .events import EventBus
from .hud import render as hud_render
from .llm import OllamaLLM
from .registry import Registry
from .store import Store
from .tools import build_toolbox

PROMPT = "Alfréd> "


def _ascii_logo():
    """7.0: a medve-jel ASCII-ben a konzol indításakor (csak ASCII-karakter: cp852/cp1250 konzolon is ép)."""
    try:
        if not sys.stdout.isatty() or shutil.get_terminal_size((80, 24)).columns < 44:
            return
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "brand", "ascii.txt"), encoding="ascii") as f:
            print(f.read().rstrip("\n"))
    except (OSError, ValueError):
        pass


def home_dir() -> str:
    return os.environ.get("ALFRED_HOME", os.path.expanduser("~/.config/alfred"))


def data_dir() -> str:
    return os.environ.get("ALFRED_DATA", os.path.expanduser("~/alfred/data"))


def load_secret(directory: str) -> bytes:
    os.makedirs(directory, exist_ok=True)
    path = os.path.join(directory, "secret.key")
    if not os.path.exists(path):
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(os.urandom(32))
    with open(path, "rb") as f:
        return f.read()


def build(db_path=None, llm=None, clock=datetime.now) -> Alfred:
    os.makedirs(data_dir(), exist_ok=True)
    from . import bootcheck
    boot = []                                           # W1.2: indítási események (a felület /api/boot-on mutatja)
    real_db = db_path or os.path.join(data_dir(), "alfred.db")
    bk_dir = os.path.join(data_dir(), "backup") if db_path is None else None
    boot += bootcheck.prepare(real_db, bk_dir, clock)    # sérült adatbázis → visszaállítás a mentésből
    store = Store(real_db, clock)
    boot += bootcheck.migrate(store, bk_dir)             # verziózott séma, mentéssel és visszagörgetéssel
    from .oracle import OracleToolkit
    from .sysmon import SysMon
    from .rose import KiwixClient
    from .chronos import McpHub
    oracle = OracleToolkit(key_file=os.path.join(home_dir(), "oracle.env"))
    llm = llm or OllamaLLM(clock=clock)
    bus = EventBus(clock=clock)
    sysmon = SysMon(llm)
    books = [b for b in os.environ.get("ALFRED_KIWIX_BOOKS", "").split(",") if b.strip()]
    kiwix = KiwixClient(os.environ.get("ALFRED_KIWIX", "http://127.0.0.1:8080"), books)
    mcp = McpHub(os.path.join(home_dir(), "mcp.toml"))
    from .sherlock import Sherlock
    news = Sherlock(clock=clock, bus=bus, cache_path=os.path.join(data_dir(), "hirek.json"),
                    feeds_file=os.path.join(home_dir(), "hirforrasok.txt"))
    from .pepper import DocStore, Mail
    docs = DocStore(os.path.join(data_dir(), "docs"), clock=clock)
    mail = Mail(key_file=os.path.join(home_dir(), "mail.env"), docs=docs, clock=clock)
    toolbox = build_toolbox(store, clock, oracle, llm=llm, bus=bus, sysmon=sysmon, kiwix=kiwix, mcp=mcp,
                            reports_dir=os.path.join(data_dir(), "reports"), news=news, docs=docs, mail=mail,
                            office_dir=portable.out_dir())      # W3B
    if docs.web is None:
        docs.web = toolbox.web          # ugyanaz az SSRF-védett letöltő, mint a Rose webolvasója
    try:
        docs.purge_trash()              # 30 napnál régebbi kuka-tartalom végleges törlése
    except OSError:
        pass
    registry = Registry(os.path.join(home_dir(), "agents.d"), toolbox)
    a = Alfred(store, llm, toolbox, registry, load_secret(home_dir()), clock, bus=bus, sysmon=sysmon)
    toolbox.digest.scheduler = True      # reggeli összefoglaló: csak éles futásnál ütemezett
    a.home, a.data = home_dir(), data_dir()
    if db_path is None:
        a.backup_dir = os.path.join(data_dir(), "backup")
    if getattr(toolbox, "modules", None) is not None:
        toolbox.modules.backup_dir = a.backup_dir                # M2.2: telepítés / adattörlés előtt mentés
    # W1: beállítások, titkok, értesítő, Power Manager
    from . import winport
    from .settings import Settings, Secrets
    from .postbox import Notifier
    from .power import PowerManager
    port = winport.get_port()
    if portable.active():                                     # M1.4: DPAPI helyett jelszóval védett, gépfüggetlen kulcs
        from .passport import PasswordPort
        port = PasswordPort(port, home_dir())
    a.portport = port if portable.active() else None
    a.settings = Settings(store)
    a.secrets = Secrets(home_dir(), port)
    a.notifier = Notifier(store, a.settings, port, clock, bus)
    from .cryptobox import CryptoBox
    store.box = CryptoBox(home_dir(), port)
    toolbox.knowledge.dir = os.path.join(data_dir(), "zim")                    # W3.4: Tudásbázisok
    toolbox.knowledge.kiwix_dir = os.path.join(home_dir(), "kiwix")
    toolbox.integrations.secrets = a.secrets                  # W5.9: a felületen megadott titkok (DPAPI)
    try:
        toolbox.integrations.apply_mail()                      # a Gépházban beállított fiók felülírja a mail.env-et
    except Exception:
        pass          # W1.12 (A47): mezőszintű titkosítás (bekapcsolás a Gépházban)
    toolbox.voice.base = os.path.join(home_dir(), "hang")                                      # W6: hang-összetevők
    toolbox.coder.dir = os.path.join(home_dir(), "steve")                                      # W11: Steve munkamappája
    if getattr(toolbox, "selfdev", None) is not None:
        toolbox.selfdev.work = data_dir()                                                        # M4: <adat>/onfejlesztes
    toolbox.flows.dir = os.path.join(home_dir(), "flows.d")                                     # W3B.12: saját láncok
    toolbox.flows.invoice_dir = os.path.join(os.path.expanduser("~"), "Documents", "Alfred", "Bejövő számlák")
    toolbox.filesort.notify = lambda lv, src, title, body: a.notifier.notify(lv, src, title, body, channels=())   # W3B.7
    a.power = PowerManager(port, a.settings, llm, bus)
    toolbox.power = a.power                                      # E3: a figyelők akkun 60 percenként
    br = toolbox.brief                    # W2.9/W2.11: brief + esti zárás a postaládába kézbesít (érzékeny: külsőleg csak általános szöveg)
    br.scheduler = True
    br.inbox_unread = a.notifier.unread_count
    toolbox.digest.scheduler = False      # a Brief veszi át az ütemezést (nincs dupla kézbesítés)

    def _deliver(kind, title, text, _n=a.notifier):
        _n.notify("normal", "brief", title, text, dedupe_key=f"brief:{kind}:{a.clock():%Y%m%d}",
                  ttl_min=720, sensitive=True)
    br.deliver = _deliver
    a.boot = boot
    from .roster import Team
    from .sharedmem import SharedMemory
    from .modelroute import ModelRouter
    from .world import World
    a.world = World(os.path.join(data_dir(), "world.json"), clock, allowed=lambda: not a.settings.flag("world.offline"))
    from .telegram import TelegramBridge
    a.telegram = TelegramBridge(a, clock=clock)
    a.team = Team(a)
    a.sharedmem = SharedMemory(store, clock)
    a.modelroute = ModelRouter(a.settings, a.power, llm, installed=llm.models)
    a.power.apply()
    ms = getattr(a.toolbox, "measure", None)                  # 5.0: mérések – akkuport + mért modellválasztás (ha be van kapcsolva)
    if ms is not None:
        ms.power_port, ms.user_state = port.power, port.user_state
        try:
            ms.apply_choice(llm, llm.models)
        except Exception:
            pass
    attach_ultron(a)
    return a


def attach_ultron(a):
    """5.0: Ultron + távfrissítő bekötése (titoktár, értesítő, mentési mappa kell hozzá)."""
    ul = getattr(a.toolbox, "ultron", None)
    if ul is None:
        return
    from . import __build__
    from .updater import Updater
    ul.secrets = getattr(a, "secrets", None)
    dt = getattr(a.toolbox, "devtasks", None)
    if dt is not None:                                   # 8.05: Steve-feladat → GitHub-issue (titoktár + repó-beállítás)
        dt.secrets = ul.secrets
        dt.sget = getattr(a, "_sget", dt.sget)
    ul.backup_dir = getattr(a, "backup_dir", "") or ""
    ul.home = getattr(a, "home", "") or ""
    sget = getattr(a, "_sget", lambda k: "")
    ul.updater = Updater(sget, ul.secrets, __build__, clock=a.clock,
                         audit=lambda k, d, actor: a.store.audit(k, d, actor))

    def notify(level, title, body="", key=None, external=False, _a=a):
        nt = getattr(_a, "notifier", None)
        if nt is not None:
            nt.notify(level, "ultron", title[:200], body[:1500], dedupe_key=key, ttl_min=1440,
                      channels=("windows", "telegram") if external else ("windows",))
    ul.notify = notify


def autofollow(alfred: Alfred) -> str:
    """ALFRED_NEWS_AUTOFOLLOW=1: a hírkövetés induláskor magától bekapcsol (a beállítás a felhasználó előzetes
    jóváhagyása; az indítás naplózódik). Alapból KI: a követéshez jóváhagyás kell."""
    news = getattr(alfred.toolbox, "news", None)
    if news and os.environ.get("ALFRED_NEWS_AUTOFOLLOW", "").strip() == "1":
        return news.follow()
    return ""


def run(alfred: Alfred, once: str = None, quick: bool = False) -> int:
    if once is not None:
        r = alfred.handle(once)
        print(r.text)
        return 0
    try:
        import readline  # noqa: F401  (nyílbillentyűk, előzmények)
    except ImportError:
        pass
    lock = threading.Lock()
    stop = threading.Event()
    color = sys.stdout.isatty()

    def show(ev):                       # HUD: a bus eseményei (a PWA később ugyanezekre iratkozik fel)
        line = hud_render(ev, color)
        if line:
            print("\n" + line + ("" if ev["topic"] == "banner.emergency_stop" else ""), flush=True)

    if alfred.bus:
        alfred.bus.subscribe(show)

    def watcher():
        n = 0
        while not stop.wait(5):
            if alfred.closed:
                return
            n += 5
            for msg in alfred.poll_reminders():
                with lock:
                    print("\n" + msg + "\n" + PROMPT, end="", flush=True)
            if n % 30 == 0:             # BANNER: 30 mp-enként
                try:
                    alfred.banner_tick()
                except Exception:
                    pass

    threading.Thread(target=watcher, daemon=True).start()
    _ascii_logo()
    print(f"Alfréd {__version__} – ébredek, rendszerellenőrzés…")
    af = autofollow(alfred)
    if af:
        print("Sherlock: " + af)
    checks = health.run_checks(alfred, deep=not quick)
    print(health.format_report(checks))
    print("Írd: /sugo   |   bezárás (mentéssel): end")
    for m in alfred.poll_reminders():
        print(m)
    try:
        while True:
            try:
                text = input(PROMPT)
            except (EOFError, KeyboardInterrupt):
                print()
                break
            streamed = []

            def on_token(t):
                streamed.append(t)
                print(t, end="", flush=True)

            try:
                with lock:
                    r = alfred.handle(text, on_token=on_token)
                    if r.streamed and streamed:
                        print()
                    else:
                        print(r.text)
            except KeyboardInterrupt:   # Ctrl-C generálás közben = vészleállítás
                print()
                print(alfred.emergency_stop("Ctrl-C"))
                continue
            if r.kind == "exit":
                break
    finally:
        stop.set()
        with lock:
            msg = alfred.shutdown()
        if msg:
            print(msg)
    return 0
