"""Hordozható mód (M1.1): a program mellett álló `hordozhato.flag` minden írható útvonalat a meghajtóra visz.

<meghajtó>\\Alfred\\home     ALFRED_HOME (beállítások, kulcsok, hang)
<meghajtó>\\Alfred\\data     ALFRED_DATA (adatbázis, napló, ZIM)
<meghajtó>\\Alfred\\modellek OLLAMA_MODELS
<meghajtó>\\Alfred\\Kimenet  ALFRED_OUT (irodai fájlok, Steve kimenete)
<meghajtó>\\Alfred\\profil   ALFRED_PROFILE (Edge / Scout böngészőprofil)
<meghajtó>\\Alfred\\temp     TEMP, TMP (az ideiglenes fájlok se a %LOCALAPPDATA%\\Temp-be menjenek)

A flag nélkül semmi nem változik. Meghajtó nélküli útvonalon (Linux) a program mappája melletti Alfred mappa a gyökér.
"""
import ntpath
import os
import posixpath

FLAG = "hordozhato.flag"
DIRS = {"ALFRED_HOME": "home", "ALFRED_DATA": "data", "OLLAMA_MODELS": "modellek",
        "ALFRED_OUT": "Kimenet", "ALFRED_PROFILE": "profil", "TEMP": "temp", "TMP": "temp"}


def program_dir() -> str:
    """A program gyökere (ahol a menu.cmd, az app mappa és a flag van)."""
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def enabled(prog: str = None) -> bool:
    return os.path.isfile(os.path.join(prog or program_dir(), FLAG))


def base_dir(prog: str) -> str:
    """<meghajtó>\\Alfred – Windows-útvonalnál a meghajtó gyökerében, egyébként a program mappája mellett."""
    drive, _ = ntpath.splitdrive(prog)
    if drive and (":" in drive or prog.startswith("\\\\")):
        return ntpath.join(drive + "\\", "Alfred")
    return posixpath.join(posixpath.dirname(prog.rstrip("/")) or "/", "Alfred")


def paths(prog: str) -> dict:
    base = base_dir(prog)
    j = ntpath.join if ntpath.splitdrive(prog)[0] else posixpath.join
    return {k: j(base, v) for k, v in DIRS.items()}


def apply(environ=None, prog: str = None, make_dirs: bool = True):
    """Ha van flag: beállítja (felülírja) az útvonal-változókat, létrehozza a mappákat, és visszaadja őket; különben None."""
    environ = os.environ if environ is None else environ
    prog = prog or program_dir()
    if not enabled(prog):
        return None
    p = paths(prog)
    for k, v in p.items():
        environ[k] = v
        if make_dirs:
            try:
                os.makedirs(v, exist_ok=True)
            except OSError:
                pass
    environ["ALFRED_PORTABLE"] = "1"
    return p


def active(environ=None) -> bool:
    return (os.environ if environ is None else environ).get("ALFRED_PORTABLE") == "1"


def out_dir() -> str:
    """Az irodai/Steve kimenet alapmappája (hordozható módban a meghajtón)."""
    return os.environ.get("ALFRED_OUT") or os.path.join(os.path.expanduser("~"), "Documents", "Alfred", "Kimenet")


def profile_dir(name: str) -> str:
    """Böngészőprofil-mappa (Scout, Edge)."""
    base = os.environ.get("ALFRED_PROFILE")
    if base:
        return os.path.join(base, name)
    return os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "Alfred", name)
