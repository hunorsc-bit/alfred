import tempfile
from datetime import datetime

from alfred.core import Alfred
from alfred.llm import FakeLLM
from alfred.registry import Registry
from alfred.store import Store
from alfred.oracle import OracleToolkit
from alfred.tools import build_toolbox

NOW = datetime(2026, 11, 20, 10, 0)  # péntek


class Clock:
    def __init__(self, t=NOW):
        self.t = t

    def __call__(self):
        return self.t


def no_oracle():
    def boom(*a, **k):
        raise AssertionError('hálózat tilos a tesztben')
    return OracleToolkit(env={}, online=lambda: False, http_post=boom)


def make(replies=None, clock=None, fail=False, agents_dir=None, oracle=None, *, kiwix=None, mcp=None,
         sysmon=None, reports_dir=None, bus=True, webreader=None, news=None, docs=None, mail=None):
    from alfred.events import EventBus
    clock = clock or Clock()
    store = Store(":memory:", clock)
    llm = FakeLLM(replies, fail=fail)
    bus = EventBus(clock=clock) if bus is True else bus
    tb = build_toolbox(store, clock, oracle or no_oracle(), llm=llm, bus=bus, sysmon=sysmon,
                       kiwix=kiwix, mcp=mcp, reports_dir=reports_dir, webreader=webreader, news=news, docs=docs, mail=mail)
    fx = getattr(tb, "fx", None)                     # 7.0-B4: tesztben az MNB-t soha nem hívjuk valóban
    if fx is not None and getattr(fx.fetch, "__name__", "") == "_soap":
        def _no_mnb(method, body=""):
            raise OSError("teszt: nincs hálózat")
        fx.fetch = _no_mnb
    d = agents_dir or tempfile.mkdtemp()
    reg = Registry(d, tb)
    a = Alfred(store, llm, tb, reg, b"s" * 32, clock, bus=bus, sysmon=sysmon)
    return a, llm, store, clock


def sleeping_agent(aid="alvo"):
    """9.0 (E1) óta nincs alvó ügynök a rosterben: a tesztekhez ideiglenesen felveszünk egyet (eszköz és modell nélkül)."""
    from contextlib import contextmanager
    from alfred import roster

    @contextmanager
    def cm():
        ag = roster.Agent(aid, "Alvó", "Alvó próba", "#999999", "teszt: alvó ügynök", [], active=False,
                          sleep_reason="tesztben alszik", wake_when="soha")
        roster.ROSTER.append(ag)
        roster.BY_ID[aid] = ag
        try:
            yield ag
        finally:
            roster.ROSTER.remove(ag)
            roster.BY_ID.pop(aid, None)
    return cm()
