"""U7: demo-szerver az akadálymentességi méréshez (CI). Mintaadat a tesztsegédből, a valódi adatbázishoz nem nyúl.
Használat: python ../a11y/demo.py <mappa> <másodperc> [tiszta]   (az app mappából) → <mappa>/url.txt
U8: „tiszta” = üres adatbázis mintaadat nélkül, postaládával (első indítás utáni állapot)."""
import json
import sys
import tempfile
import time

sys.path.insert(0, ".")
from tests.helpers import make          # noqa: E402
from alfred.web import WebServer        # noqa: E402
from alfred.settings import Settings    # noqa: E402

a, llm, st, clock = make()
a.home = tempfile.mkdtemp()
a.settings = Settings(st)
a.settings.set("ui.onboarded", "1")
TISZTA = len(sys.argv) > 3 and sys.argv[3] == "tiszta"
if TISZTA:
    from alfred.postbox import Notifier   # noqa: E402
    a.notifier = Notifier(st, a.settings, 0, clock, getattr(a, "bus", None))
else:
    a.settings.set("ui.tiles", json.dumps([{"id": "otletek", "size": "2x1", "on": True}, {"id": "teendok", "size": "1x1", "on": True}]))
    for t in ["ötlet: helyi sajtbolt webshoppal #üzlet", "ötlet: hétvégi kerékpártúrák szervezése #szabadidő", "a 1. ötletből legyen teendő"]:
        a.handle(t)
srv = WebServer(a, "127.0.0.1", 0)
# U9: rögzített gépállapot – a képregresszió és a mérések ne a futtató gép CPU-, RAM- és lemezértékeitől függjenek
_FIX = {"cpu": 12.0, "temp": None, "mem": {"total_gb": 15.7, "used_gb": 6.2, "pct": 39.5}, "load": 0.5, "cores": 4,
        "load_pct": 12.5, "uptime_s": 3 * 3600 + 25 * 60, "disk": {"pct": 41.4, "free_gb": 300.0, "total_gb": 512.0},
        "server_s": 600}
srv.app.tele.snapshot = lambda: {"now": dict(_FIX), "series": {k: [] for k in ("cpu", "temp", "ram", "load")}, "interval": 3.0, "n": 0}
srv.start_background()
with open(sys.argv[1] + "/url.txt", "w") as f:
    f.write(f"http://127.0.0.1:{srv.port}/?t={srv.app.token}")
time.sleep(int(sys.argv[2]))
srv.close()
