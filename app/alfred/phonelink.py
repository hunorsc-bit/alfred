"""Telefon csatlakoztatása egy lépésben (8.07): Tailscale → Serve (HTTPS) → futó Alfréd → telefonos elérés + friss PIN.

Az Asztal „Alfréd – telefon” ikonja (telefon.cmd, menü P) ezt futtatja. Minden lépés ELLENŐRIZ, és ha valami hiányzik,
kilépési kóddal jelzi, amit a Windows-oldal (alfred-win.ps1 TelefonKapcsolat) megold, majd újrapróbál:
  3 = nincs Tailscale telepítve, 4 = a Tailscale nincs bejelentkezve/bekapcsolva, 5 = a tailnetben nincs engedélyezve a
  HTTPS (Serve) – a kiírt linken kell bekapcsolni, 6 = nem fut az Alfréd, 7 = egyéb hiba. 0 = kész: cím + PIN.
A PIN csak a gép képernyőjére kerül (naplóba, telefonra, Telegramra nem).
"""
import json
import os
import re
import sys
import urllib.error
import urllib.request

from . import phone, spawn

PORT = 8787
OK, NO_TS, TS_OFF, NO_HTTPS, NO_CORE, ERR = 0, 3, 4, 5, 6, 7


def _run(exe, args, run=spawn.run, timeout=30):
    r = run([exe] + args, capture_output=True, text=True, timeout=timeout)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def ts_state(exe, run=spawn.run) -> str:
    code, out = _run(exe, ["status", "--json"], run, 20)
    try:
        return str(json.loads(out).get("BackendState") or "")
    except Exception:
        return ""


def ensure_serve(exe, run=spawn.run, port=PORT) -> tuple:
    """-> (ok, szöveg). Ha a Serve már a portra mutat, nem nyúl hozzá; ha a tailnetben nincs HTTPS, a linket adja vissza."""
    _, st = _run(exe, ["serve", "status"], run, 20)
    if re.search(rf"(127\.0\.0\.1|localhost):{port}\b|proxy\s+http://\S*:{port}\b", st):
        return True, "a HTTPS-továbbítás (Tailscale Serve) már fut"
    code, out = _run(exe, ["serve", "--bg", str(port)], run, 30)
    m = re.search(r"https://login\.tailscale\.com\S*", out)
    if m:
        return False, m.group(0)
    if code != 0:
        return False, ""
    return True, "a HTTPS-továbbítás (Tailscale Serve) bekapcsolva"


def _token(home=None) -> str:
    home = home or os.environ.get("ALFRED_HOME") or os.path.expanduser("~/.config/alfred")
    try:
        with open(os.path.join(home, "web.token"), encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


def link(new_pin=True, port=PORT, opener=None, token=None) -> dict:
    """A futó Alfréd bekapcsolja a telefonos elérést, és (kérésre) új PIN-t készít. Csak a gépről hívható végpont."""
    tok = token if token is not None else _token()
    if not tok:
        raise ConnectionError("nincs web.token – az Alfréd még nem indult el ezen a gépen")
    req = urllib.request.Request(f"http://127.0.0.1:{port}/api/phone/link", data=json.dumps({"new_pin": bool(new_pin)}).encode(),
                                 method="POST", headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"})
    op = opener or urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with op.open(req, timeout=15) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read().decode("utf-8")).get("error", "")
        except Exception:
            msg = ""
        raise RuntimeError(f"az Alfréd elutasította (HTTP {e.code}{': ' + msg if msg else ''})")
    except (urllib.error.URLError, OSError):
        raise ConnectionError("az Alfréd nem fut ezen a gépen")


def box(url: str, pin: str) -> str:
    w = max(len(url), 24) + 4
    line = "+" + "-" * w + "+"
    return "\n".join([line, f"|  CÍM: {url}".ljust(w + 1) + "|", f"|  PIN: {' '.join(pin)}".ljust(w + 1) + "|", line])


STEPS = """Az iPhone-on (csak egyszer kell):
  1. Tailscale app: ugyanazzal a fiókkal belépve, bekapcsolva (Connected).
  2. Safari: nyisd meg a fenti CÍMET (a Tailscale appban a gép nevére koppintva ki is másolhatod).
  3. Írd be a PIN-t -> az Alfréd megjegyzi a telefont (1 évig nem kér újra).
  4. Megosztás -> Hozzáadás a Főképernyőhöz -> „Alfréd”: kész az ikon.
Ha a telefon később nem éri el a gépet, az ikon magától kiírja, mit nézz meg (Tailscale be, gép ébren)."""


def main(argv=None, run=spawn.run, find=None, opener=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    keep = "--marad-a-pin" in argv
    exe = (find or phone.find_exe)()
    if not exe:
        print("1. Tailscale: NINCS TELEPÍTVE ezen a gépen.")
        return NO_TS
    st = ts_state(exe, run)
    if st != "Running":
        print(f"1. Tailscale: telepítve, de nincs bekapcsolva/bejelentkezve (állapot: {st or 'ismeretlen'}).")
        return TS_OFF
    print("1. Tailscale: fut, be vagy jelentkezve.")
    ok, txt = ensure_serve(exe, run)
    if not ok:
        if txt.startswith("https://"):
            print("2. HTTPS (Serve): a tailnetedben még nincs engedélyezve. Nyisd meg ezt a linket, és kapcsold be:")
            print("   " + txt)
            return NO_HTTPS
        print("2. HTTPS (Serve): nem sikerült bekapcsolni (tailscale serve --bg 8787).")
        return ERR
    print("2. " + txt[:1].upper() + txt[1:] + ".")
    try:
        r = link(new_pin=not keep, opener=opener)
    except ConnectionError as e:
        print(f"3. Alfréd: {e}.")
        return NO_CORE
    except RuntimeError as e:
        print(f"3. Alfréd: {e}.")
        return ERR
    if not r.get("enabled") or not r.get("pin"):
        print("3. Alfréd: a telefonos elérés nem kapcsolt be (a gépnek nincs Tailscale-neve?).")
        return ERR
    url = r.get("url") or "(a gép Tailscale-neve)"
    print("3. Alfréd: fut, a telefonos elérés bekapcsolva" + ("" if keep else ", ÚJ PIN készült") + ".")
    print("")
    print(box(url, str(r["pin"])))
    print("")
    print(STEPS)
    print(f"CIM={url}")
    return OK


if __name__ == "__main__":
    sys.exit(main())
