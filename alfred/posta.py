"""Gmail alkalmazásjelszóval: olvasás IMAP-on, küldés SMTP-n. Olvasáskor semmit nem jelöl olvasottnak."""

from __future__ import annotations

import email
import email.policy
import imaplib
import re
import smtplib
import ssl
import time
from contextlib import contextmanager
from email.message import EmailMessage
from email.utils import formataddr, getaddresses, make_msgid, parseaddr, parsedate_to_datetime
from html.parser import HTMLParser

from .tar import Tar
from .titok import Titkok

GEPI = re.compile(r"(?i)\b(no-?reply|do-?not-?reply|noreply|newsletter|hirlevel|marketing|notifications?|mailer-daemon)\b")
HONAP = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


class PostaHiba(Exception):
    """Emberi nyelvű hiba, a felületen is megjelenik."""


class _Szoveg(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ki, self.rejt = [], 0

    def handle_starttag(self, t, _):
        if t in ("style", "script", "head", "title"):
            self.rejt += 1
        elif t in ("br", "p", "div", "tr", "li", "h1", "h2", "h3"):
            self.ki.append("\n")

    def handle_endtag(self, t):
        if t in ("style", "script", "head", "title") and self.rejt:
            self.rejt -= 1

    def handle_data(self, d):
        if not self.rejt:
            self.ki.append(d)


def _tiszta(s: str) -> str:
    s = re.sub(r"[ \t\u00a0\u200b-\u200f\u034f]+", " ", s.replace("\r", ""))
    return re.sub(r"\n\s*\n\s*\n+", "\n\n", re.sub(r" ?\n ?", "\n", s)).strip()


def szovege(m) -> str:
    try:
        r = m.get_body(preferencelist=("plain", "html"))
        nyers = r.get_content() if r else ""
    except (LookupError, ValueError, KeyError, AttributeError):
        return ""
    if r is not None and r.get_content_type() == "text/html":
        p = _Szoveg()
        p.feed(nyers)
        nyers = "".join(p.ki)
    return _tiszta(nyers)[:20000]


def _egysor(s: object) -> str:
    return " ".join(str(s or "").split())


class Posta:
    imap = staticmethod(lambda: imaplib.IMAP4_SSL("imap.gmail.com", 993, ssl_context=ssl.create_default_context(), timeout=20))
    smtp = staticmethod(lambda: smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ssl.create_default_context(), timeout=30))

    def __init__(self, tar: Tar, titkok: Titkok):
        self.tar, self.titkok = tar, titkok

    def bekotve(self) -> bool:
        return bool(self.tar.ertek("gmail"))

    def _fiok(self) -> tuple[str, str]:
        cim, jelszo = self.tar.ertek("gmail", {}).get("cim", ""), self.titkok.ki("gmail")
        if not cim or not jelszo:
            raise PostaHiba("A Gmail még nincs bekötve. Az Adminisztráció, Fiókok résznél tudod megadni.")
        return cim, jelszo

    @contextmanager
    def _nyit(self, fiok: tuple[str, str] | None = None):
        cim, jelszo = fiok or self._fiok()
        try:
            k = self.imap()
        except OSError as h:
            raise PostaHiba("A Gmail most nem érhető el.") from h
        try:
            try:
                k.login(cim, jelszo)
            except imaplib.IMAP4.error as h:
                raise PostaHiba("A Google elutasította a belépést. Alkalmazásjelszó kell, nem a Google-jelszavad.") from h
            k.select("INBOX", readonly=True)
            yield k
        except (OSError, imaplib.IMAP4.error) as h:
            raise PostaHiba("Megszakadt a kapcsolat a Gmaillel.") from h
        finally:
            try:
                k.logout()
            except (OSError, imaplib.IMAP4.error):
                pass

    def bekot(self, cim: str, jelszo: str) -> None:
        jelszo = jelszo.replace(" ", "")  # a Google négyes csoportokban mutatja
        with self._nyit((cim, jelszo)):
            pass
        self.titkok.be("gmail", jelszo)
        self.tar.ertek_be("gmail", {"cim": cim, "hiba": "", "ido": self.tar.ora()})
        self.tar.naploz("fiok_bekotve", fiok="gmail")

    def levalaszt(self) -> None:
        self.titkok.torol("gmail")
        self.tar.ir("DELETE FROM ertek WHERE kulcs IN ('gmail','levelek')")
        self.tar.naploz("fiok_levalasztva", fiok="gmail")

    # --- olvasás
    @staticmethod
    def _fejlec(uid: str, m, sajat: str) -> dict:
        nev, cim = parseaddr(_egysor(m["From"]))
        try:
            ido = parsedate_to_datetime(str(m["Date"])).timestamp()
        except (TypeError, ValueError):
            ido = 0
        gepi = bool(m["List-Unsubscribe"] or m["List-Id"] or GEPI.search(cim) or _egysor(m["Precedence"]).lower() in ("bulk", "list"))
        return {"uid": uid, "felado": nev or cim, "cim": cim, "targy": _egysor(m["Subject"])[:300] or "(nincs tárgy)", "ido": ido,
                "fontos": not gepi and cim.lower() != sajat.lower()}

    @staticmethod
    def _darabok(valasz) -> dict[str, bytes]:
        ki = {}
        for d in valasz or []:
            if isinstance(d, tuple) and (u := re.search(rb"UID (\d+)", d[0])):
                ki[u[1].decode()] = d[1]
        return ki

    def frissit(self, db: int = 25) -> list[dict]:
        """Az olvasatlan levelek fejléce a gyorstárba. Hiba esetén a régi lista marad, a hiba látszik."""
        f = self.tar.ertek("gmail")
        if not f:
            return []
        try:
            with self._nyit() as k:
                t = time.gmtime(self.tar.ora() - 14 * 86400)
                _, v = k.uid("SEARCH", None, "UNSEEN", "SINCE", f"{t.tm_mday:02d}-{HONAP[t.tm_mon - 1]}-{t.tm_year}")
                uidk = (v[0] or b"").split()[-db:]
                ki = []
                if uidk:
                    _, v = k.uid("FETCH", b",".join(uidk).decode(),
                                 "(UID BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE LIST-UNSUBSCRIBE LIST-ID PRECEDENCE)])")
                    ki = [self._fejlec(u, email.message_from_bytes(b, policy=email.policy.default), f["cim"]) for u, b in self._darabok(v).items()]
        except PostaHiba as h:
            self.tar.ertek_be("gmail", {**f, "hiba": str(h)})
            raise
        ki.sort(key=lambda x: (not x["fontos"], -x["ido"]))
        self.tar.ertek_be("gmail", {**f, "hiba": "", "ido": self.tar.ora()})
        self.tar.ertek_be("levelek", ki)
        return ki

    def levelek(self) -> list[dict]:
        return self.tar.ertek("levelek", [])

    def level(self, uid: str) -> dict:
        if not re.fullmatch(r"\d{1,12}", uid):
            raise PostaHiba("Nincs ilyen levél.")
        with self._nyit() as k:
            _, v = k.uid("FETCH", uid, "(UID BODY.PEEK[]<0.3000000>)")
        be = self._darabok(v).get(uid)
        if be is None:
            raise PostaHiba("Ezt a levelet már nem találom.")
        m = email.message_from_bytes(be, policy=email.policy.default)
        return {**self._fejlec(uid, m, self.tar.ertek("gmail", {}).get("cim", "")), "szoveg": szovege(m),
                "valaszcim": parseaddr(_egysor(m["Reply-To"] or m["From"]))[1], "azonosito": _egysor(m["Message-ID"]),
                "hivatkozas": _egysor(m["References"]), "mellekletek": [_egysor(a.get_filename() or "névtelen") for a in m.iter_attachments()]}

    # --- küldés: csak a jóváhagyó kapun át hívható
    def kuld(self, cimzett: str, targy: str, szoveg: str, valasz: str = "", hivatkozas: str = "", nev: str = "") -> None:
        cim, jelszo = self._fiok()
        m = EmailMessage()
        m["From"], m["To"], m["Subject"] = formataddr((nev, cim)), cimzett, _egysor(targy)
        m["Message-ID"] = make_msgid(domain="alfred.local")
        if valasz:
            m["In-Reply-To"], m["References"] = valasz, _egysor(f"{hivatkozas} {valasz}")
        m.set_content(szoveg)
        try:
            with self.smtp() as s:
                s.login(cim, jelszo)
                s.send_message(m)
        except smtplib.SMTPAuthenticationError as h:
            raise PostaHiba("A Google elutasította a belépést, a levél nem ment el.") from h
        except (OSError, smtplib.SMTPException) as h:
            raise PostaHiba("Nem sikerült elküldeni a levelet. Nézd meg az Elküldött mappát, mielőtt újra próbálod.") from h


def jo_cim(s: str) -> bool:
    c = getaddresses([s])
    return len(c) == 1 and re.fullmatch(r"[^@\s,;<>]+@[^@\s,;<>]+\.[^@\s,;<>]+", c[0][1]) is not None and c[0][1] == s.strip()
