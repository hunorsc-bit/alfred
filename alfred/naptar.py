"""Az iPhone naptára az iCloudon át (CalDAV), alkalmazásjelszóval."""

from __future__ import annotations

import base64
import secrets
import ssl
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from urllib.parse import urljoin, urlsplit

from . import ics
from .tar import Tar
from .titok import Titkok

D, C = "{DAV:}", "{urn:ietf:params:xml:ns:caldav}"


class NaptarHiba(Exception):
    """Emberi nyelvű hiba, a felületen is megjelenik."""


class _NeKovesse(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_):
        return None


class Naptar:
    def __init__(self, tar: Tar, titkok: Titkok, cim: str = "https://caldav.icloud.com"):
        self.tar, self.titkok, self.cim = tar, titkok, cim

    # --- hálózat
    def _szabad(self, url: str) -> bool:
        """A jelszó csak az Apple naptárkiszolgálójához mehet, akkor is, ha máshová irányítanának."""
        u, alap = urlsplit(url), urlsplit(self.cim)
        if alap.hostname == "caldav.icloud.com":
            return u.scheme == "https" and (u.hostname or "").endswith(".icloud.com")
        return (u.scheme, u.netloc) == (alap.scheme, alap.netloc)

    def _hiv(self, mod: str, url: str, test: str = "", melyseg: str | None = None, fej: dict | None = None,
             fiok: tuple[str, str] | None = None) -> tuple[bytes, str]:
        nev, jelszo = fiok or (self.tar.ertek("icloud", {}).get("cim", ""), self.titkok.ki("icloud") or "")
        if not nev or not jelszo:
            raise NaptarHiba("Az iPhone-naptár még nincs bekötve. Az Adminisztráció, Fiókok résznél tudod megadni.")
        nyito = urllib.request.build_opener(_NeKovesse, urllib.request.HTTPSHandler(context=ssl.create_default_context()))
        for _ in range(4):
            if not self._szabad(url):
                raise NaptarHiba("A naptár ismeretlen címre irányított, ezért megálltam.")
            k = urllib.request.Request(url, data=test.encode() if test else None, method=mod, headers={
                "Authorization": "Basic " + base64.b64encode(f"{nev}:{jelszo}".encode()).decode(), "User-Agent": "Alfred",
                "Content-Type": "application/xml; charset=utf-8", **({"Depth": melyseg} if melyseg else {}), **(fej or {})})
            try:
                with nyito.open(k, timeout=20) as v:
                    return v.read(20_000_000), url
            except urllib.error.HTTPError as h:
                if h.code in (301, 302, 307, 308) and h.headers.get("Location"):
                    url = urljoin(url, h.headers["Location"])
                    continue
                if h.code in (401, 403):
                    raise NaptarHiba("Az Apple elutasította a belépést. Alkalmazásjelszó kell, nem az Apple-fiókod jelszava.") from h
                if h.code == 404 and mod == "DELETE":
                    return b"", url
                raise NaptarHiba(f"A naptárkiszolgáló hibát jelzett ({h.code}).") from h
            except (OSError, ValueError) as h:
                raise NaptarHiba("Az iCloud most nem érhető el.") from h
        raise NaptarHiba("A naptár túl sokszor irányított tovább.")

    @staticmethod
    def _xml(be: bytes) -> ET.Element:
        if b"<!DOCTYPE" in be[:2000]:
            raise NaptarHiba("A naptárkiszolgáló váratlan választ adott.")
        try:
            return ET.fromstring(be)
        except ET.ParseError as h:
            raise NaptarHiba("A naptárkiszolgáló váratlan választ adott.") from h

    # --- bekötés
    def bekot(self, cim: str, jelszo: str) -> int:
        """Belép, és megkeresi a naptárakat. Csak sikeres próba után tárol bármit."""
        fiok = (cim, jelszo)

        def keres(url: str, mezo: str, melyseg: str = "0") -> tuple[ET.Element, str]:
            be, hol = self._hiv("PROPFIND", url, f'<?xml version="1.0"?><d:propfind xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">'
                                f'<d:prop>{mezo}</d:prop></d:propfind>', melyseg, fiok=fiok)
            return self._xml(be), hol

        x, hol = keres(self.cim + "/", "<d:current-user-principal/>")
        h = x.find(f".//{D}current-user-principal/{D}href")
        if h is None:
            raise NaptarHiba("Az Apple elutasította a belépést. Alkalmazásjelszó kell, nem az Apple-fiókod jelszava.")
        x, hol = keres(urljoin(hol, h.text), "<c:calendar-home-set/>")
        h = x.find(f".//{C}calendar-home-set/{D}href")
        if h is None:
            raise NaptarHiba("Nem találtam naptárat ebben a fiókban.")
        x, hol = keres(urljoin(hol, h.text), "<d:resourcetype/><d:displayname/><c:supported-calendar-component-set/><d:current-user-privilege-set/>", "1")
        naptarak = []
        for r in x.iter(f"{D}response"):
            if r.find(f".//{D}resourcetype/{C}calendar") is None:
                continue
            fajtak = [k.get("name") for k in r.iter(f"{C}comp")]
            if fajtak and "VEVENT" not in fajtak:
                continue
            jogok = {j.tag for p in r.iter(f"{D}privilege") for j in p}
            naptarak.append({"url": urljoin(hol, r.find(f"{D}href").text), "nev": r.findtext(f".//{D}displayname") or "Naptár",
                             "ir": not jogok or bool(jogok & {f"{D}write", f"{D}write-content", f"{D}all"})})
        if not naptarak:
            raise NaptarHiba("Nem találtam naptárat ebben a fiókban.")
        self.titkok.be("icloud", jelszo)
        ir = next((n["url"] for n in naptarak if n["ir"]), "")
        self.tar.ertek_be("icloud", {"cim": cim, "naptarak": naptarak, "cel": ir, "hiba": "", "ido": self.tar.ora()})
        self.tar.naploz("fiok_bekotve", fiok="icloud", naptarak=len(naptarak))
        return len(naptarak)

    def levalaszt(self) -> None:
        self.titkok.torol("icloud")
        self.tar.ir("DELETE FROM ertek WHERE kulcs IN ('icloud','naptar_tar')")
        self.tar.naploz("fiok_levalasztva", fiok="icloud")

    def bekotve(self) -> bool:
        return bool(self.tar.ertek("icloud"))

    # --- olvasás
    def frissit(self, tol: float, ig: float) -> None:
        """Letölti az időszakot a helyi gyorstárba; hiba esetén a régi adat marad, a hiba látszik."""
        f = self.tar.ertek("icloud")
        if not f:
            return

        def u(t: float) -> str:
            return datetime.fromtimestamp(t, timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        ki = []
        try:
            for n in f["naptarak"]:
                be, _ = self._hiv("REPORT", n["url"], '<?xml version="1.0"?><c:calendar-query xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">'
                                  '<d:prop><c:calendar-data/></d:prop><c:filter><c:comp-filter name="VCALENDAR"><c:comp-filter name="VEVENT">'
                                  f'<c:time-range start="{u(tol)}" end="{u(ig)}"/></c:comp-filter></c:comp-filter></c:filter></c:calendar-query>', "1")
                for adat in self._xml(be).iter(f"{C}calendar-data"):
                    ki += [{**e, "naptar": n["nev"]} for e in ics.esemenyek(adat.text or "", tol, ig)]
        except NaptarHiba as h:
            self.tar.ertek_be("icloud", {**f, "hiba": str(h)})
            raise
        self.tar.ertek_be("icloud", {**f, "hiba": "", "ido": self.tar.ora()})
        self.tar.ertek_be("naptar_tar", {"tol": tol, "ig": ig, "esemenyek": sorted(ki, key=lambda e: (e["kezd"], e["cim"]))})

    def esemenyek(self, tol: float, ig: float) -> list[dict]:
        return [e for e in self.tar.ertek("naptar_tar", {"esemenyek": []})["esemenyek"] if e["kezd"] < ig and max(e["veg"], e["kezd"] + 1) > tol]

    # --- írás
    def felvesz(self, cim: str, kezd: float, perc: int = 60, riaszt: int | None = 0, hely: str = "") -> str:
        f = self.tar.ertek("icloud")
        if not f or not f.get("cel"):
            raise NaptarHiba("Nincs írható naptár. Az Adminisztráció, Fiókok résznél kösd be, vagy válassz egyet.")
        uid = secrets.token_hex(16)
        url = urljoin(f["cel"], f"{uid}.ics")
        self._hiv("PUT", url, ics.keszit(uid, cim, kezd, kezd + perc * 60, self.tar.ora(), riaszt, hely),
                  fej={"Content-Type": "text/calendar; charset=utf-8", "If-None-Match": "*"})
        return url

    def torol(self, url: str) -> None:
        self._hiv("DELETE", url)
