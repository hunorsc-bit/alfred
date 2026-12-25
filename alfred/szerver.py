"""Webes felület és belépés. Csak a gépen belül figyel; a telefon a Tailscale titkosított címén éri el."""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import re
import secrets
import socket
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlsplit

from . import __version__, ceg, fejlesztes, iratok, magan, napi, projekt, szakertok, szamla
from .agy import AgyHiba
from .ertelmezo import kimondott
from .eszkozok import ESZKOZOK, EszkozHiba
from .hang import MODELLEK, HangHiba
from .mag import Mag
from .naptar import NaptarHiba
from .posta import PostaHiba, jo_cim

naplo = logging.getLogger("alfred")
FELULET = Path(__file__).parent / "felulet"
TIPUS = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".png": "image/png", ".webp": "image/webp", ".woff2": "font/woff2", ".webmanifest": "application/manifest+json", ".txt": "text/plain; charset=utf-8"}
MUNKAMENET_NAP = 30
SUTI = "alfred"
LEALLITO = "leallitas.jel"
PROBA = 5              # ennyi rossz PIN után zár
HELYI = {"localhost", "127.0.0.1"}


class ApiHiba(Exception):
    def __init__(self, kod: int, szoveg: str):
        super().__init__(szoveg)
        self.kod = kod


class Belepes:
    def __init__(self, tar):
        self.tar = tar

    @staticmethod
    def _lenyomat(pin: str, so: bytes) -> str:
        return hashlib.scrypt(pin.encode(), salt=so, n=2**14, r=8, p=1).hex()

    @staticmethod
    def _sha(token: str) -> str:
        return hashlib.sha256(token.encode()).hexdigest()

    def van_pin(self) -> bool:
        return self.tar.ertek("pin") is not None

    def pin_be(self, pin: str) -> None:
        if not re.fullmatch(r"\d{6,12}", pin):
            raise ApiHiba(400, "A PIN 6–12 számjegy legyen.")
        if len(set(pin)) == 1 or pin in "0123456789012" or pin in "9876543210987":
            raise ApiHiba(400, "Ez a PIN könnyen kitalálható. Válassz másikat.")
        so = secrets.token_bytes(16)
        self.tar.ertek_be("pin", {"so": so.hex(), "lenyomat": self._lenyomat(pin, so)})
        self.tar.ir("DELETE FROM munkamenet")
        self.tar.naploz("pin_beallitva")

    def belep(self, pin: str, eszkoz: str) -> str:
        z = self.tar.ertek("belepes_zar", {"rossz": 0, "eddig": 0})
        hatra = z["eddig"] - self.tar.ora()
        if hatra > 0:
            raise ApiHiba(429, f"Túl sok hibás próba. Várj {int(hatra) + 1} másodpercet.")
        mentett = self.tar.ertek("pin")
        if not mentett or not hmac.compare_digest(self._lenyomat(pin, bytes.fromhex(mentett["so"])), mentett["lenyomat"]):
            rossz = z["rossz"] + 1
            var = min(3600, 60 * 2 ** (rossz - PROBA)) if rossz >= PROBA else 0
            self.tar.ertek_be("belepes_zar", {"rossz": rossz, "eddig": self.tar.ora() + var})
            self.tar.naploz("hibas_pin", proba=rossz)
            raise ApiHiba(401, "Hibás PIN.")
        self.tar.ertek_be("belepes_zar", {"rossz": 0, "eddig": 0})
        token, most = secrets.token_urlsafe(32), self.tar.ora()
        self.tar.ir("INSERT INTO munkamenet VALUES(?,?,?,?,?)", self._sha(token), most, most,
                    most + MUNKAMENET_NAP * 86400, eszkoz)
        self.tar.naploz("belepes", eszkoz=eszkoz)
        return token

    def ervenyes(self, token: str | None) -> bool:
        if not token:
            return False
        most = self.tar.ora()
        s = self.tar.sor("SELECT * FROM munkamenet WHERE kulcs=? AND lejar>?", self._sha(token), most)
        if s and most - s["utoljara"] > 3600:
            self.tar.ir("UPDATE munkamenet SET utoljara=?, lejar=? WHERE kulcs=?", most, most + MUNKAMENET_NAP * 86400, s["kulcs"])
        return s is not None

    def kilep(self, token: str | None, mind: bool = False) -> None:
        if mind:
            self.tar.ir("DELETE FROM munkamenet")
        elif token:
            self.tar.ir("DELETE FROM munkamenet WHERE kulcs=?", self._sha(token))


class Kiszolgalo(ThreadingHTTPServer):
    daemon_threads = True
    # Windowson a cím-újrahasználat két példányt is engedne ugyanarra a portra.
    allow_reuse_address = sys.platform != "win32"

    def server_bind(self):
        if sys.platform == "win32":
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

    def __init__(self, mag: Mag, port: int):
        self.mag, self.belepes = mag, Belepes(mag.tar)
        super().__init__(("127.0.0.1", port), Kezelo)

    def service_actions(self):
        """Fél másodpercenként fut: a leállító parancs egy jelfájllal kéri a szabályos leállást."""
        jel = self.mag.mappa / LEALLITO
        if jel.exists():
            try:
                jel.unlink(missing_ok=True)
            except OSError:
                return  # Windowson a létrehozó még foghatja; fél másodperc múlva újra
            threading.Thread(target=self.shutdown, daemon=True).start()

    def handle_error(self, request, client_address):
        # A félbeszakadt telefonos kapcsolat nem hiba.
        if not isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError)):
            naplo.exception("kapcsolati hiba")


class Kezelo(BaseHTTPRequestHandler):
    server: Kiszolgalo
    server_version, sys_version = "Alfred", ""
    protocol_version = "HTTP/1.1"
    timeout = 60

    def log_message(self, *_):
        pass

    # --- segédek
    def _gazda(self) -> str:
        return (self.headers.get("Host") or "").rsplit(":", 1)[0].lower()

    def _kozvetlen(self) -> bool:
        """Igaz, ha a kérés a gép saját böngészőjéből jön, nem a Tailscale továbbításából."""
        tovabbitott = any(f.lower().startswith(("x-forwarded-", "tailscale-", "forwarded")) for f in self.headers)
        return self._gazda() in HELYI and not tovabbitott

    def _token(self) -> str | None:
        for resz in (self.headers.get("Cookie") or "").split(";"):
            nev, _, ertek = resz.strip().partition("=")
            if nev == SUTI:
                return ertek
        return None

    def _kuld(self, kod: int, torzs: bytes, tipus: str, suti: str | None = None, tarol: bool = False, fajlnev: str = "") -> None:
        self.send_response(kod)
        for k, v in {
            "Content-Type": tipus, "Content-Length": str(len(torzs)),
            "Cache-Control": "public, max-age=86400" if tarol else "no-store",
            "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY",
            "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; font-src 'self'; "
                                       "connect-src 'self'; manifest-src 'self'; worker-src 'self'; base-uri 'none'; "
                                       "form-action 'none'; frame-ancestors 'none'",
        }.items():
            self.send_header(k, v)
        if fajlnev:
            self.send_header("Content-Disposition", "attachment; filename*=UTF-8''" + quote(fajlnev))
        if suti is not None:
            self.send_header("Set-Cookie", suti)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(torzs)

    def _json(self, adat, kod: int = 200, suti: str | None = None) -> None:
        self._kuld(kod, json.dumps(adat, ensure_ascii=False).encode(), "application/json; charset=utf-8", suti)

    def _suti(self, token: str, mp: int) -> str:
        biztos = "; Secure" if self.headers.get("X-Forwarded-Proto") == "https" else ""
        return f"{SUTI}={token}; Path=/; HttpOnly; SameSite=Strict; Max-Age={mp}{biztos}"

    def _torzs(self, legfeljebb: int = 200_000) -> dict:
        try:
            hossz = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            hossz = -1
        if not 0 <= hossz <= legfeljebb:
            self.close_connection = True
            raise ApiHiba(413, "Túl nagy kérés.")
        try:
            adat = json.loads(self.rfile.read(hossz) or b"{}")
        except ValueError as h:
            raise ApiHiba(400, "Hibás kérés.") from h
        if not isinstance(adat, dict):
            raise ApiHiba(400, "Hibás kérés.")
        return adat

    # --- kérések
    def do_GET(self):
        self._keres(self._get)

    do_HEAD = do_GET

    def do_POST(self):
        self._keres(self._post)

    def _keres(self, kezel) -> None:
        try:
            # Idegen név alatt érkező kérést nem szolgálunk ki (DNS-átirányításos támadás ellen).
            if self._gazda() not in HELYI and not self._gazda().endswith(".ts.net"):
                raise ApiHiba(403, "Ismeretlen cím.")
            kezel(urlsplit(self.path))
        except ApiHiba as h:
            self._json({"hiba": str(h)}, h.kod)
        except (NaptarHiba, PostaHiba, AgyHiba) as h:
            self._json({"hiba": str(h)}, 502)
        except (ConnectionError, TimeoutError):
            self.close_connection = True
        except Exception:
            naplo.exception("kérés hibája: %s", self.path.split("?")[0])
            self._json({"hiba": "Váratlan hiba történt."}, 500)

    def _get(self, ut) -> None:
        if not ut.path.startswith("/api/"):
            return self._fajl(ut.path)
        b, mag = self.server.belepes, self.server.mag
        bent = b.ervenyes(self._token())
        if ut.path == "/api/en":
            return self._json({"bent": bent, "van_pin": b.van_pin(), "helyi": self._kozvetlen(), "verzio": __version__,
                               "nev": self.server.mag.b.nev if bent else ""})
        if not bent:
            raise ApiHiba(401, "Lépj be.")
        if ut.path == "/api/uzenetek":
            utan = parse_qs(ut.query).get("utan", ["0"])[0]
            utan = int(utan) if utan.isdigit() else 0
            sorok = mag.tar.sorok("SELECT id,ido,ki,szoveg,forras,allapot,engedely,szakerto FROM uzenet WHERE id>? ORDER BY id DESC LIMIT 100", utan)
            for s in sorok:
                s["szakerto"] = szakertok.NEVEK.get(s["szakerto"], "") if s["szakerto"] != szakertok.FOSZERVEZO else ""
            return self._json({"uzenetek": sorok[::-1], "engedelyek": mag.kapu.varok(), "dolgozik": getattr(mag.agy, "most", "")})
        if ut.path == "/api/hud":
            return self._json(mag.hud())
        if ut.path == "/api/teendok":
            return self._json({"teendok": mag.tar.sorok(
                "SELECT id,szoveg,letrehozva,kesz FROM teendo WHERE torolve IS NULL AND (kesz IS NULL OR kesz>?) "
                "ORDER BY kesz IS NOT NULL, id", mag.tar.ora() - 7 * 86400)})
        if ut.path == "/api/ma":
            return self._json(napi.lap(mag))
        if (m := re.fullmatch(r"/api/magan/([a-z]+)", ut.path)) and m[1] in magan.LAPOK:
            try:
                return self._json(magan.lap(mag, m[1], parse_qs(ut.query).get("nap", [""])[0]))
            except EszkozHiba as h:
                raise ApiHiba(400, str(h)) from h
        if (m := re.fullmatch(r"/api/ceg/([a-z]+)", ut.path)) and m[1] in ceg.LAPOK:
            return self._json(ceg.lap(mag, m[1]))
        if (m := re.fullmatch(r"/api/projekt/([a-z]+)", ut.path)) and m[1] in projekt.LAPOK:
            return self._json(projekt.lap(mag, m[1]))
        if m := re.fullmatch(r"/api/(ceg|irat)/(\d{1,9})/fajl", ut.path):
            try:
                if m[1] == "ceg":
                    nev, tartalom = ceg.fajl(mag, int(m[2]))
                else:
                    cel = mag.iratok.ut(int(m[2]))
                    nev, tartalom = cel.name, cel.read_bytes()
            except (EszkozHiba, OSError) as h:
                raise ApiHiba(404, str(h) if isinstance(h, EszkozHiba) else "Ezt a fájlt most nem tudom megnyitni.") from h
            return self._kuld(200, tartalom, iratok.MIME.get(Path(nev).suffix.lower(), "application/octet-stream"), fajlnev=nev)
        if ut.path == "/api/iratok":
            q = parse_qs(ut.query)
            return self._json({**mag.iratok.allapot(), "iratok": mag.iratok.lista(q.get("szo", [""])[0][:100], q.get("tipus", [""])[0]), "javaslat": mag.iratok.javaslat()})
        if ut.path == "/api/iratok/keres":
            return self._json({"talalatok": mag.iratok.keres(parse_qs(ut.query).get("mit", [""])[0][:500]), "db": mag.iratok.allapot()["db"]})
        if ut.path == "/api/munkak":
            return self._json({"munkak": mag.munkas.lista(), "szakertok": [
                {"kulcs": s.kulcs, "nev": s.nev, "terulet": s.terulet, "korlat": s.korlat, "agy": "helyi" if s.adat else s.agy} for s in szakertok.SZAKERTOK.values()]})
        if m := re.fullmatch(r"/api/munka/(\d{1,9})/jelentes", ut.path):
            try:
                nev, tartalom = mag.munkas.fajl(int(m[1]))
            except EszkozHiba as h:
                raise ApiHiba(404, str(h)) from h
            return self._kuld(200, tartalom, "application/vnd.openxmlformats-officedocument.wordprocessingml.document", fajlnev=nev)
        if ut.path == "/api/fejlesztes":
            return self._json(fejlesztes.allapot(mag))
        if ut.path == "/api/levelek":
            f = mag.tar.ertek("gmail")
            return self._json({"bekotve": bool(f), "hiba": f["hiba"] if f else "", "ido": f["ido"] if f else 0, "levelek": mag.posta.levelek()})
        if m := re.fullmatch(r"/api/level/(\d{1,12})", ut.path):
            return self._json(mag.posta.level(m[1]))
        if ut.path == "/api/frissites":
            a = mag.frissito.allapot()
            return self._json({**{k: a.get(k) for k in ("most", "elerheto", "legujabb", "ellenorizve", "kesz", "tesztek", "teszt_osszeg", "hiba",
                                                         "dolgozik", "telepitheto", "elozo", "megjegyzes")},
                               "kereses": mag.b.frissites_kereses, "auto": mag.b.frissites_auto})
        if ut.path == "/api/admin":
            g, i, sajat = mag.tar.ertek("gmail"), mag.tar.ertek("icloud"), b._sha(self._token() or "")
            return self._json({"sorok": mag.allapot(), "verzio": __version__,
                               "modellek": mag.agy.ollama.modellek(),
                               "gmail": g, "icloud": i, "kulcsok": mag.titkok.lista("kulcs:"),
                               "hang": {"kesz": mag.hang.kesz(), "modell": mag.hang.modell(), "modellek": [[n, MODELLEK[n][0]] for n in mag.hang.modellek()]},
                               "eszkozok": [{"az": s["kulcs"][:16], "eszkoz": s["eszkoz"], "belepett": s["letrehozva"], "utoljara": s["utoljara"],
                                             "ez": s["kulcs"] == sajat} for s in mag.tar.sorok("SELECT * FROM munkamenet WHERE lejar>? ORDER BY utoljara DESC", mag.tar.ora())],
                               "beallitas": {k: getattr(mag.b, k) for k in ("nev", "claude_be", "helyi_modell", "vedett_nevek", "reggeli_ora", "napzaro_ora",
                                                                            "emlekezteto_naptarba", "rolam")},
                               "kimeno": mag.tar.sorok("SELECT id,ido,szoveg,kitakart,eredmeny FROM kimeno ORDER BY id DESC LIMIT 20"),
                               "naplo": mag.tar.sorok("SELECT id,ido,esemeny,reszlet FROM naplo ORDER BY id DESC LIMIT 40")})
        raise ApiHiba(404, "Nincs ilyen oldal.")

    def _post(self, ut) -> None:
        hang = ut.path == "/api/hang"  # ennek a törzse hangfelvétel; csak az ellenőrzések után olvassuk be
        irat = ut.path in ("/api/iratok/uj", "/api/ceg/szamlabe")  # ennek pedig egy fájl
        self.close_connection = self.close_connection or hang or irat
        adat = {} if hang or irat else self._torzs(1_500_000 if ut.path == "/api/magan/modosit" else 200_000)  # a jegyzet rajza nagyobb lehet
        # Más weboldal ezt a fejlécet nem tudja elküldeni a nevedben.
        if self.headers.get("X-Alfred") != "1":
            raise ApiHiba(403, "Tiltott kérés.")
        honnan = self.headers.get("Origin")
        if honnan and urlsplit(honnan).netloc.lower() != (self.headers.get("Host") or "").lower():
            raise ApiHiba(403, "Tiltott kérés.")
        b, mag = self.server.belepes, self.server.mag
        eszkoz = "telefon" if re.search(r"iPhone|Android|Mobile", self.headers.get("User-Agent") or "") else "gep"
        if ut.path == "/api/kezdo":
            if b.van_pin() or not self._kozvetlen():
                raise ApiHiba(403, "Az első PIN-t csak a gépen, a Legion Go böngészőjében lehet megadni.")
            b.pin_be(str(adat.get("pin", "")))
        if ut.path in ("/api/kezdo", "/api/belepes"):
            token = b.belep(str(adat.get("pin", "")), eszkoz)
            return self._json({"jo": True}, suti=self._suti(token, MUNKAMENET_NAP * 86400))
        if not b.ervenyes(self._token()):
            raise ApiHiba(401, "Lépj be.")
        if ut.path == "/api/kilepes":
            b.kilep(self._token(), bool(adat.get("mind")))
            return self._json({"jo": True}, suti=self._suti("", 0))
        if hang:
            return self._json(self._hang(mag))
        if irat:
            return self._json(self._irat(mag, ut.path.endswith("szamlabe")))
        if ut.path == "/api/uzenet":
            kulcs = adat.get("kulcs")
            try:
                az = mag.fogad(str(adat.get("szoveg", "")), eszkoz, str(adat.get("agy", "auto")), str(kulcs)[:64] if kulcs else None)
            except ValueError as h:
                raise ApiHiba(400, str(h)) from h
            return self._json({"valasz": az})
        if m := re.fullmatch(r"/api/engedely/([0-9a-f]{16})", ut.path):
            if adat.get("dontes") == "igen":
                jo, szoveg = mag.engedelyez(m[1])
                return self._json({"jo": jo, "szoveg": szoveg})
            if adat.get("dontes") == "nem":
                return self._json({"jo": mag.elutasit(m[1])})
            raise ApiHiba(400, "Hibás döntés.")
        if ut.path == "/api/teendo":
            nev = f"teendo.{adat.get('muvelet')}"
            if nev == "teendo.uj":
                p = {k: adat.get(k) for k in ("szoveg", "nap", "ora", "fontos")}
                p["szoveg"] = str(p["szoveg"] or "")
            elif nev == "teendo.modosit" and type(adat.get("szam")) is int:
                p = {k: adat.get(k) for k in ("szam", "szoveg", "nap", "ora", "fontos")}
            elif nev == "teendo.mara":
                p = {}
            elif nev in ("teendo.kesz", "teendo.torol", "teendo.visszahoz") and type(adat.get("szam")) is int:
                p = {"szam": adat["szam"]}
            else:
                raise ApiHiba(400, "Hibás kérés.")
            return self._json(mag.gombbol(nev, p, eszkoz))
        if m := re.fullmatch(r"/api/(magan|ceg|projekt|irat|munka|fejlesztes)/([a-z]+)", ut.path):
            nev = f"{m[1]}.{m[2]}"
            if nev not in ESZKOZOK or any(type(adat.get(k, 0)) is not int for k in ("id", "szulo", "lepes")) or type(adat.get("szoveg", "")) is not str:
                raise ApiHiba(400, "Hibás kérés.")
            return self._json(mag.gombbol(nev, adat, eszkoz))
        if ut.path == "/api/level/vazlat":
            if adat.get("agy") not in ("auto", "helyi", "claude"):
                raise ApiHiba(400, "Hibás kérés.")
            return self._json(napi.vazlat(mag, str(adat.get("uid", "")), str(adat.get("keres", "")), adat["agy"]))
        if ut.path == "/api/level/kuld":
            return self._json(mag.gombbol("level.kuld", {k: str(adat.get(k, "")) for k in ("cimzett", "targy", "szoveg", "valasz", "hivatkozas")}, eszkoz))
        if ut.path == "/api/emlekezteto/torol" and type(adat.get("szam")) is int:
            return self._json(mag.gombbol("emlekezteto.torol", {"szam": adat["szam"]}, eszkoz))
        if m := re.fullmatch(r"/api/frissites/(keres|telepit|vissza)", ut.path):
            return self._json(mag.gombbol(f"frissites.{m[1]}", {}, eszkoz))
        if ut.path == "/api/frissit":
            mag.szinkron()
            return self._json({"jo": True})
        if ut.path.startswith("/api/admin/"):
            return self._json(self._admin(ut.path.removeprefix("/api/admin/"), adat, mag, b))
        if ut.path == "/api/beallitas":
            valtozott = mag.b.modosit(adat)
            if valtozott:
                mag.b.ment(mag.mappa)
                mag.hang.valasztott = mag.b.hang_modell
                mag.tar.naploz("beallitas", mezok=valtozott)
            return self._json({"jo": True, "valtozott": valtozott})
        raise ApiHiba(404, "Nincs ilyen oldal.")

    def _irat(self, mag: Mag, szamlanak: bool) -> dict:
        """Feltöltött irat; számlánál a kiolvasott adatok is, a bizonytalanok megjelölve. Rögzíteni csak a felhasználó fogja."""
        hossz = self.headers.get("Content-Length") or ""
        if not hossz.isdigit() or not 0 < int(hossz) <= iratok.FELTOLT_MB * 1_000_000:
            raise ApiHiba(413, f"A fájl legfeljebb {iratok.FELTOLT_MB} MB lehet.")
        try:
            v = mag.iratok.feltolt(unquote(self.headers.get("X-Fajlnev") or "")[:300], self.rfile.read(int(hossz)))
        except EszkozHiba as h:
            raise ApiHiba(400, str(h)) from h
        ki = {"id": v["id"], "nev": v["nev"], "gond": v["gond"], "kep": v["kep"], "olvashato": any(s.strip() for s in v["oldalak"])}
        if szamlanak and ki["olvashato"]:
            c = ceg.cegem(mag)
            ki |= szamla.olvas("\n".join(v["oldalak"][:8]), v["kep"], c["nev"], c["adoszam"], magan.ma(mag))
        return ki

    def _hang(self, mag: Mag) -> dict:
        """Felvételből szöveg, szövegből kérés. A „hang” csatornán érkező kérés törölni nem tud."""
        hossz, agy = self.headers.get("Content-Length") or "", self.headers.get("X-Agy") or "auto"
        if not hossz.isdigit() or not 44 < int(hossz) <= 1_000_000 or agy not in ("auto", "helyi", "claude"):
            raise ApiHiba(400, "Hibás vagy túl hosszú hangfelvétel.")
        try:
            szoveg = kimondott(mag.hang.atir(self.rfile.read(int(hossz))))
        except HangHiba as h:
            raise ApiHiba(422, str(h)) from h
        return {"szoveg": szoveg, "valasz": mag.fogad(szoveg, "hang", agy)}

    def _admin(self, mit: str, adat: dict, mag: Mag, b: Belepes) -> dict:
        """Fiókok, kulcsok és eszközök. A titok csak befelé jön; kifelé legfeljebb az utolsó négy karaktere megy."""
        if mit in ("gmail", "icloud"):
            cim, jelszo = str(adat.get("cim", "")).strip(), str(adat.get("jelszo", "")).strip()
            if not jo_cim(cim) or not 8 <= len(jelszo) <= 100:
                raise ApiHiba(400, "Add meg az e-mail-címet és az alkalmazásjelszót.")
            (mag.posta if mit == "gmail" else mag.naptar).bekot(cim, jelszo)
            mag.frissit_most()
        elif mit in ("gmail/le", "icloud/le"):
            (mag.posta if mit == "gmail/le" else mag.naptar).levalaszt()
        elif mit == "naptar":
            f = mag.tar.ertek("icloud") or {}
            if adat.get("cel") not in [n["url"] for n in f.get("naptarak", []) if n["ir"]]:
                raise ApiHiba(400, "Ebbe a naptárba nem tudok írni.")
            mag.tar.ertek_be("icloud", {**f, "cel": adat["cel"]})
        elif mit == "kulcs":
            nev, ertek = " ".join(str(adat.get("nev", "")).split()), str(adat.get("ertek", "")).strip()
            if not 2 <= len(nev) <= 40 or not 8 <= len(ertek) <= 4000:
                raise ApiHiba(400, "Adj nevet a kulcsnak, és illeszd be a teljes kulcsot.")
            mag.titkok.be("kulcs:" + nev, ertek)
            mag.tar.naploz("kulcs_mentve", nev=nev)
        elif mit == "kulcs/torol":
            if mag.titkok.torol("kulcs:" + str(adat.get("nev", ""))):
                mag.tar.naploz("kulcs_torolve", nev=adat["nev"])
        elif mit == "eszkoz/ki" and re.fullmatch(r"[0-9a-f]{16}", str(adat.get("az", ""))):
            mag.tar.ir("DELETE FROM munkamenet WHERE substr(kulcs,1,16)=?", adat["az"])
            mag.tar.naploz("eszkoz_kileptetve")
        else:
            raise ApiHiba(404, "Nincs ilyen oldal.")
        return {"jo": True}

    def _fajl(self, ut: str) -> None:
        nev = "index.html" if ut == "/" else ut.lstrip("/")
        cel = (FELULET / nev).resolve()
        if not cel.is_relative_to(FELULET.resolve()) or not cel.is_file() or cel.suffix not in TIPUS:
            raise ApiHiba(404, "Nincs ilyen oldal.")
        self._kuld(200, cel.read_bytes(), TIPUS[cel.suffix], tarol=cel.suffix in (".woff2", ".png", ".webp"))
