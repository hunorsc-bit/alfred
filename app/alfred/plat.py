"""Platform-különbségek egy helyen (win-1.01).

Windowson az os.stat().st_mode nem hordoz POSIX-jogosultságot (mindig 0o666), a chmod pedig csak a csak-olvasható
jelzőt állítja. A kulcsfájlok védelmét ott az NTFS-jogosultság adja (a felhasználói profil mappa alapból privát),
ezért a „túl nyitott mód” ellenőrzések csak POSIX-on futnak.
"""
import os

POSIX_PERMS = os.name != "nt"


def too_open(path: str, mask: int) -> bool:
    """Igaz, ha a fájl módja a maszk bitjei közül bármelyiket tartalmazza (POSIX-on); Windowson soha."""
    return POSIX_PERMS and bool(os.stat(path).st_mode & mask)
