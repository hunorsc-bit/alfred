"""Letöltéskezelő (W1.7): forrás pendrive (helyi fájl) vagy internet; folytatható; SHA-256 ellenőrzéssel.

Csak a kért célfájlba ír (`.part` → átnevezés); hash-eltérésnél a részleges fájl törlődik, és hibát jelez.
Az internetes forrás alapból csak HTTPS (a tesztekhez allow_http).
"""
import hashlib
import os
import shutil
import urllib.error
import urllib.request

from . import winport

CHUNK = 1024 * 256


class FetchError(Exception):
    pass


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(CHUNK)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def fetch(source: str, dest: str, sha256: str = None, progress=None, allow_http: bool = False,
          opener=None, timeout: int = 30) -> dict:
    """-> {"path", "bytes", "sha256", "resumed": bool}"""
    os.makedirs(os.path.dirname(os.path.abspath(dest)), exist_ok=True)
    part = dest + ".part"
    want = sha256.lower() if sha256 else None
    if os.path.exists(dest) and want and sha256_file(dest) == want:
        return {"path": dest, "bytes": os.path.getsize(dest), "sha256": want, "resumed": False, "cached": True}
    resumed = False
    start = os.path.getsize(part) if os.path.exists(part) else 0
    if source.startswith(("http://", "https://")):
        if source.startswith("http://") and not allow_http:
            raise FetchError("csak HTTPS forrás engedélyezett")
        req = urllib.request.Request(source, headers={"User-Agent": "Alfred-fetch"})
        if start:
            req.add_header("Range", f"bytes={start}-")
        try:
            resp = (opener or urllib.request.urlopen)(req, timeout=timeout)
        except urllib.error.HTTPError as e:
            if e.code == 416 and start:                   # a részleges fájl már teljes vagy hibás: újra elölről
                os.remove(part)
                return fetch(source, dest, sha256, progress, allow_http, opener, timeout)
            raise FetchError(f"HTTP {e.code}")
        except (urllib.error.URLError, OSError) as e:
            raise FetchError(f"nem érhető el: {e}")
        status = getattr(resp, "status", 200)
        mode = "ab" if (start and status == 206) else "wb"
        resumed = mode == "ab"
        total = None
        try:
            cl = resp.headers.get("Content-Length")
            total = int(cl) + (start if resumed else 0) if cl else None
        except (ValueError, AttributeError):
            pass
        done = start if resumed else 0
        with resp, open(part, mode) as out:
            while True:
                b = resp.read(CHUNK)
                if not b:
                    break
                out.write(b)
                done += len(b)
                if progress:
                    progress(done, total)
    else:
        if not os.path.isfile(source):
            raise FetchError("a forrásfájl nem található: " + source)
        total = os.path.getsize(source)
        resumed = 0 < start < total
        if not resumed:
            start = 0
        done = start
        with open(source, "rb") as src, open(part, "ab" if resumed else "wb") as out:
            src.seek(start)
            while True:
                b = src.read(CHUNK)
                if not b:
                    break
                out.write(b)
                done += len(b)
                if progress:
                    progress(done, total)
    got = sha256_file(part)
    if want and got != want:
        os.remove(part)
        raise FetchError(f"SHA-256 eltérés (várt {want[:12]}…, kapott {got[:12]}…) – a fájlt eldobtam")
    winport.get_port().retry(lambda: os.replace(part, dest))
    return {"path": dest, "bytes": os.path.getsize(dest), "sha256": got, "resumed": resumed}
