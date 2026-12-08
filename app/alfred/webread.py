"""Webolvasó: egy oldal letöltése és tiszta szöveggé alakítása (Firecrawl helyett, helyben).

Biztonság (SSRF/adatszivárgás ellen):
- csak http/https, csak a 80/443-as port, felhasználónév/jelszó az URL-ben tilos;
- a kiszolgáló minden címének publikusnak kell lennie (loopback, privát, link-local, Tailscale/CGNAT tiltva);
- a kapcsolat a már ellenőrzött IP-re épül (DNS-rebinding ellen), minden átirányítás újra ellenőrzött;
- titkot tartalmazó URL-t nem kérünk le; méret- és időkorlát; csak szöveges tartalom;
- a tartalom nem megbízható (a hívó eszköz untrusted_output).
"""

import html
import http.client
import ipaddress
import re
import socket
import ssl
import urllib.parse

from .rose import html_to_text

MAX_BYTES = 1_500_000
MAX_URL = 2000
MAX_REDIRECTS = 4
OK_TYPES = ("text/html", "text/plain", "application/xhtml+xml", "text/markdown")
UA = "Alfred/2.2 (+helyi asszisztens)"


class WebReadError(Exception):
    pass


def is_public(ip: str) -> bool:
    a = ipaddress.ip_address(ip.split("%")[0])
    if isinstance(a, ipaddress.IPv6Address) and a.ipv4_mapped:
        a = a.ipv4_mapped
    return a.is_global and not a.is_multicast


class _Pinned(http.client.HTTPConnection):
    def __init__(self, host, port, ip, timeout):
        super().__init__(host, port, timeout=timeout)
        self._ip = ip

    def connect(self):
        self.sock = socket.create_connection((self._ip, self.port), self.timeout)


class _PinnedS(http.client.HTTPSConnection):
    def __init__(self, host, port, ip, timeout):
        super().__init__(host, port, timeout=timeout, context=ssl.create_default_context())
        self._ip = ip

    def connect(self):
        sock = socket.create_connection((self._ip, self.port), self.timeout)
        self.sock = self._context.wrap_socket(sock, server_hostname=self.host)


def http_fetch(scheme, host, port, ip, target, timeout, max_bytes):
    """-> (status, {fejléc: érték}, törzs bájtok). Nem követ átirányítást."""
    cls = _PinnedS if scheme == "https" else _Pinned
    conn = cls(host, port, ip, timeout)
    try:
        conn.request("GET", target, headers={"User-Agent": UA,
                                              "Accept": "text/html,text/plain;q=0.9,application/rss+xml,"
                                                        "application/atom+xml,application/xml,text/xml;q=0.8,*/*;q=0.5",
                                              "Accept-Encoding": "identity", "Connection": "close"})
        r = conn.getresponse()
        body = r.read(max_bytes + 1)
        return r.status, {k.lower(): v for k, v in r.getheaders()}, body
    finally:
        conn.close()


class WebReader:
    def __init__(self, resolver=None, fetch=None, timeout=10.0, max_bytes=MAX_BYTES):
        self.resolver = resolver or (lambda host, port: [ai[4][0] for ai in socket.getaddrinfo(
            host, port, proto=socket.IPPROTO_TCP)])
        self.fetch = fetch or http_fetch
        self.timeout, self.max_bytes = timeout, max_bytes

    # ---- ellenőrzés (a jóváhagyás ELŐTT is hívható; hálózati forgalmat nem indít a DNS-en kívül)
    def check(self, url: str) -> dict:
        from .oracle import sanitize
        url = (url or "").strip()
        if not url or len(url) > MAX_URL:
            raise WebReadError("érvénytelen vagy túl hosszú URL")
        try:
            clean, n = sanitize(url)
        except ValueError:
            raise WebReadError("az URL titkot tartalmaz – nem kérem le")
        if n:
            raise WebReadError("az URL titkot (kulcs/token/jelszó) tartalmaz – nem kérem le")
        u = urllib.parse.urlsplit(url)
        if u.scheme not in ("http", "https"):
            raise WebReadError("csak http/https link olvasható")
        if u.username or u.password:
            raise WebReadError("felhasználónév/jelszó az URL-ben nem megengedett")
        host = u.hostname
        if not host:
            raise WebReadError("hiányzik a gépnév")
        try:
            port = u.port or (443 if u.scheme == "https" else 80)
        except ValueError:
            raise WebReadError("érvénytelen port")
        if port not in (80, 443):
            raise WebReadError("csak a 80-as és 443-as port engedélyezett")
        try:
            ips = [host] if _is_ip(host) else self.resolver(host, port)
        except OSError as e:
            raise WebReadError(f"a gépnév nem oldható fel: {host}")
        if not ips:
            raise WebReadError(f"a gépnév nem oldható fel: {host}")
        bad = [i for i in ips if not is_public(i)]
        if bad:
            raise WebReadError("helyi/privát hálózati cím – ezt nem olvasom (biztonsági szabály)")
        target = (u.path or "/") + ("?" + u.query if u.query else "")
        return {"url": urllib.parse.urlunsplit((u.scheme, u.netloc, u.path, u.query, "")),
                "scheme": u.scheme, "host": host, "port": port, "ip": ips[0], "target": target}

    def read(self, url: str, max_chars: int = 6000) -> dict:
        seen = []
        for _ in range(MAX_REDIRECTS + 1):
            c = self.check(url)
            seen.append(c["url"])
            try:
                status, hdr, body = self.fetch(c["scheme"], c["host"], c["port"], c["ip"], c["target"],
                                               self.timeout, self.max_bytes)
            except (OSError, http.client.HTTPException) as e:
                raise WebReadError(f"a letöltés nem sikerült: {e}")
            if status in (301, 302, 303, 307, 308) and hdr.get("location"):
                url = urllib.parse.urljoin(c["url"], hdr["location"])
                continue
            if status != 200:
                raise WebReadError(f"a szerver HTTP {status} választ adott")
            ctype = hdr.get("content-type", "").split(";")[0].strip().lower()
            if ctype not in OK_TYPES:
                raise WebReadError(f"nem szöveges tartalom ({ctype or 'ismeretlen típus'})")
            truncated = len(body) > self.max_bytes
            body = body[:self.max_bytes]
            m = re.search(r"charset=([\w-]+)", hdr.get("content-type", ""), re.I) or \
                re.search(rb"<meta[^>]+charset=[\"']?([\w-]+)", body[:2000], re.I)
            enc = (m.group(1).decode() if m and isinstance(m.group(1), bytes) else (m.group(1) if m else "utf-8"))
            try:
                raw = body.decode(enc, "replace")
            except LookupError:
                raw = body.decode("utf-8", "replace")
            title = ""
            tm = re.search(r"(?is)<title[^>]*>(.*?)</title>", raw)
            if tm:
                title = re.sub(r"\s+", " ", html.unescape(tm.group(1))).strip()[:200]
            if ctype == "text/plain" or ctype == "text/markdown":
                text = re.sub(r"[ \t]+", " ", raw).strip()
            else:
                text = html_to_text(re.sub(r"(?is)<!--.*?-->|<head\b.*?</head>|<title\b.*?</title>", " ", raw))
            more = truncated or len(text) > max_chars
            return {"url": c["url"], "title": title, "text": text[:max_chars], "truncated": more,
                    "redirects": len(seen) - 1, "html": raw if ctype not in ("text/plain", "text/markdown") else ""}
        raise WebReadError("túl sok átirányítás")


def _is_ip(host: str) -> bool:
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False
