"""Telefonos elérés egyszerűen (2.9.1): Tailscale-cím és -név felderítése, rövid PIN a belépéshez.

A felület továbbra is csak a Tailscale-hálózaton (a gép Tailscale-címén) hallgat – nem a helyi hálózaton –,
és csak a token vagy a PIN után enged be. A PIN indításonként új, 6 jegyű; 5 rossz próbálkozás után az indításig zárol.
"""

import json
import secrets
import shutil
import subprocess

MAX_FAILS = 5


def new_pin() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def tailscale_info(run=subprocess.run, exe="tailscale"):
    """-> ({"ip": "100.x.y.z", "names": ["dzsarvizs", "dzsarvizs.tail1234.ts.net"]}, "") vagy (None, ok-szöveg)."""
    try:
        r = run([exe, "ip", "-4"], capture_output=True, text=True, timeout=8)
    except FileNotFoundError:
        return None, "a tailscale parancs nincs telepítve ezen a gépen"
    except Exception as e:
        return None, f"a tailscale nem érhető el: {str(e)[:80]}"
    ip = (r.stdout or "").strip().splitlines()[0].strip() if (r.stdout or "").strip() else ""
    if r.returncode != 0 or not ip:
        return None, "a Tailscale nincs bekapcsolva ezen a gépen (próbáld: sudo tailscale up)"
    names = []
    try:
        s = run([exe, "status", "--json"], capture_output=True, text=True, timeout=8)
        me = json.loads(s.stdout or "{}").get("Self") or {}
        dns = (me.get("DNSName") or "").rstrip(".")
        if dns:
            names += [dns.split(".")[0], dns]
        host = (me.get("HostName") or "").strip()
        if host and host.lower() not in [n.lower() for n in names]:
            names.append(host)
    except Exception:
        pass
    return {"ip": ip, "names": [n for n in dict.fromkeys(n for n in names if n)]}, ""


def qr_text(url: str, run=subprocess.run) -> str:
    """Terminálos QR-kód, ha a `qrencode` telepítve van (sudo apt install qrencode); különben üres."""
    if not shutil.which("qrencode"):
        return ""
    try:
        r = run(["qrencode", "-t", "ANSIUTF8", "-m", "1", url], capture_output=True, text=True, timeout=8)
        return r.stdout if r.returncode == 0 else ""
    except Exception:
        return ""


def login_page(error: str = "") -> str:
    err = f"<p class=e>{error}</p>" if error else ""
    return ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            "<title>Alfréd</title><style>body{font-family:system-ui,sans-serif;background:#111;color:#eee;margin:0;"
            "display:flex;min-height:100dvh;align-items:center;justify-content:center}main{width:min(92vw,340px);text-align:center}"
            "input,button{font-size:1.6rem;width:100%;box-sizing:border-box;padding:.6em;margin:.4em 0;border-radius:12px;border:0}"
            "input{text-align:center;letter-spacing:.3em}button{background:#e8574a;color:#fff;font-weight:700}.e{color:#ff9a8f}"
            "img{width:120px;height:120px}</style><main><img src=/brand/logo-feher.svg alt=''><h2>Alfréd</h2><p>Írd be a gépen látható PIN-kódot (tálca-ikon → Telefon: cím és PIN, a Töltőképernyő vagy a menu.cmd ablaka).</p>" + err +
            "<form method=post action=/login><input name=pin inputmode=numeric pattern='[0-9]*' maxlength=6 autocomplete=one-time-code autofocus>"
            "<button>Belépés</button></form></main>")


def find_exe():
    """A tailscale parancs helye (Windowson a PATH-ban nem mindig van benne)."""
    import os
    return shutil.which("tailscale") or next((p for p in (r"C:\\Program Files\\Tailscale\\tailscale.exe",) if os.path.exists(p)), None)
