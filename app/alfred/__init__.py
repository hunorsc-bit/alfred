"""Alfréd – helyben futó személyi asszisztens (szöveges mag)."""

# Verziózás: nagy frissítés -> az első szám nő (2.0), kisebb -> a második (1.2).
__version__ = "10.00"
__build__ = "win-10.00"      # A54: a Windows-előzetes csomag verziója (1.xx)

# Windows-előzetes (win-1.00): ami POSIX-specifikus, de nem kritikus, ne dobjon hibát.
import os as _os
if not hasattr(_os, "getloadavg"):
    _os.getloadavg = lambda: (0.0, 0.0, 0.0)
