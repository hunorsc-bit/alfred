"""U7: demo-szerver az akadálymentességi méréshez (CI). Mintaadat a tesztsegédből, a valódi adatbázishoz nem nyúl.
Használat: python ../a11y/demo.py <mappa> <másodperc>   (az app mappából) → <mappa>/url.txt"""
import json
import sys
import tempfile
import time

sys.path.insert(0, ".")
from tests.helpers import make          # noqa: E402
from alfred.web import WebServer        # noqa: E402
from alfred.settings import Settings    # noqa: E402

a, llm, st, _ = make()
a.home = tempfile.mkdtemp()
a.settings = Settings(st)
a.settings.set("ui.onboarded", "1")
a.settings.set("ui.tiles", json.dumps([{"id": "otletek", "size": "2x1", "on": True}, {"id": "teendok", "size": "1x1", "on": True}]))
for t in ["ötlet: helyi sajtbolt webshoppal #üzlet", "ötlet: hétvégi kerékpártúrák szervezése #szabadidő", "a 1. ötletből legyen teendő"]:
    a.handle(t)
srv = WebServer(a, "127.0.0.1", 0)
srv.start_background()
with open(sys.argv[1] + "/url.txt", "w") as f:
    f.write(f"http://127.0.0.1:{srv.port}/?t={srv.app.token}")
time.sleep(int(sys.argv[2]))
srv.close()
