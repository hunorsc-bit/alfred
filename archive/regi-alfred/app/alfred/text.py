"""Szövegnormalizálás: kisbetű, ékezetmentesítés, szavakra bontás."""

import re
import unicodedata


def strip_accents(s: str) -> str:
    decomposed = unicodedata.normalize("NFD", s)
    return "".join(c for c in decomposed if unicodedata.category(c) != "Mn")


def norm(s: str) -> str:
    """Kisbetűs, ékezet nélküli alak (a Whisper és az elírások miatt)."""
    return strip_accents(s.lower())


def tokens(s: str) -> list:
    """Normalizált szavak listája."""
    return re.findall(r"[a-z0-9]+", norm(s))


def word_spans(s: str) -> list:
    """(eredeti szó, normalizált szó, kezdet, vég) az eredeti szövegből."""
    out = []
    for m in re.finditer(r"[^\W_]+", s, flags=re.UNICODE):
        out.append((m.group(0), norm(m.group(0)), m.start(), m.end()))
    return out


def fold(s: str) -> str:
    """Hosszmegtartó kisbetűs, ékezetmentes alak (pozíciók az eredetiben is érvényesek)."""
    import unicodedata as _u
    out = []
    for ch in s:
        lo = ch.lower()[:1] or ch
        base = "".join(c for c in _u.normalize("NFD", lo) if _u.category(c) != "Mn")
        out.append(base[:1] if base else " ")
    return "".join(out)
