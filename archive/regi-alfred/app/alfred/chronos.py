"""CHRONOS: idő és dokumentumok. Helyi teendők + külső MCP-szerverek (Google Naptár/Drive).

Biztonság (Sentinel-elvek):
- csak a mcp.toml-ban kifejezetten engedélyezett eszközök érhetők el (allow-list);
- minden nem-olvasó hívás jóváhagyáshoz kötött (alapértelmezés: external);
- az MCP-folyamat nem kapja meg az Alfréd titkait (szűrt környezet);
- a visszakapott tartalom nem megbízható (untrusted), és személyes adatnak számít:
  külső LLM-nek (Oracle) nem küldhető.
"""

import json
import os
from . import plat
import queue
import re
import subprocess
from . import spawn
import threading
import tomllib

from . import __version__

NAME_RE = re.compile(r"^[a-z][a-z0-9_]{2,31}$")
SAFE_ENV = ("PATH", "HOME", "LANG", "LC_ALL", "USER", "TMPDIR", "XDG_CONFIG_HOME", "XDG_DATA_HOME",
            "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "TEMP", "TMP", "USERPROFILE", "PATHEXT", "COMSPEC")   # a Windows-sor: win-1.01
RISKS = ("read", "external", "destructive")
MAX_TEXT = 4000

SAMPLE_CONFIG = '''# CHRONOS – külső MCP-szerverek (pl. Google Naptár / Drive).
# Csak az itt felsorolt eszközök érhetők el az Alfrédből. A nem-olvasó eszközök mindig jóváhagyást kérnek.
# Írd be a SAJÁT MCP-szervered indító parancsát és eszköznevét, majd vedd ki a # jeleket.
#
# [servers.google]
# command = ["/út/a/te-mcp-szervered", "--stdio"]
# agent = "chronos"                    # D1: a szerver eszközei ehhez az ügynökhöz kerülnek (eszközönként felülírható)
# env = { GOOGLE_CREDENTIALS_FILE = "/home/tom/.config/alfred/google-cred.json" }
#
# Szabványos belső nevek: gcal_list (days/date), gcal_add (title/when), drive_search (query), drive_read (id),
#   gmail_search (query), gmail_read (id), gtasks_list ()   – D3: Google Workspace, alapból csak olvasva
# Alapértelmezett gazda (ha nincs agent): gcal_* → Chronos, gmail_* → Pepper, drive_* → Dr. Strange (ha tele: Mímir, Pepper),
#   gtasks_* → Friday. Hangból külső fiókba írni soha nem lehet.
# [tools.gcal_list]
# server = "google"
# tool = "list_events"                 # a szerver saját eszköznév
# risk = "read"                        # read | external | destructive (alap: external)
# description = "Google Naptár események"
# agent = "chronos"                    # ügynök: azonosító vagy név (pl. "pepper", "Dr. Strange"); max. 15 eszköz/ügynök
# params = { days = "int?" }           # "?" = nem kötelező; típus: int | str
# fixed_args = { calendarId = "primary" }
# arg_map = { days = "maxDays" }       # a mi paraméternevünk -> a szerver paraméternév
#
# [tools.gcal_add]
# server = "google"
# tool = "create_event"
# risk = "external"
# description = "Google Naptár esemény létrehozása"
# params = { title = "str", when = "str" }
# arg_map = { title = "summary", when = "start" }
'''


class McpError(Exception):
    pass


class McpClient:
    """Minimális MCP-kliens (stdio, soronkénti JSON-RPC 2.0), csak standard könyvtár."""

    def __init__(self, command, env=None, timeout=30.0, popen=spawn.popen):
        self.command, self.timeout, self.popen = list(command), timeout, popen
        base = {k: os.environ[k] for k in SAFE_ENV if k in os.environ}
        base.update({k: str(v) for k, v in (env or {}).items()})
        self.env = base
        self.proc = None
        self._q = queue.Queue()
        self._id = 0
        self._lock = threading.Lock()

    def _reader(self, proc):
        for line in proc.stdout:
            line = line.strip()
            if line:
                self._q.put(line)
        self._q.put(None)

    def start(self):
        if self.proc and self.proc.poll() is None:
            return
        try:
            self.proc = self.popen(self.command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=subprocess.DEVNULL, text=True, env=self.env, bufsize=1)
        except OSError as e:
            raise McpError(f"az MCP-szerver nem indítható: {e}")
        self._q = queue.Queue()
        threading.Thread(target=self._reader, args=(self.proc,), daemon=True).start()
        self._request("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                                     "clientInfo": {"name": "alfred", "version": __version__}})
        self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def _send(self, obj):
        try:
            self.proc.stdin.write(json.dumps(obj) + "\n")
            self.proc.stdin.flush()
        except (OSError, ValueError):
            raise McpError("az MCP-szerver nem válaszol (a kapcsolat megszakadt)")

    def _request(self, method, params):
        with self._lock:
            self._id += 1
            rid = self._id
            self._send({"jsonrpc": "2.0", "id": rid, "method": method, "params": params})
            while True:
                try:
                    line = self._q.get(timeout=self.timeout)
                except queue.Empty:
                    raise McpError(f"az MCP-szerver {self.timeout:.0f} mp alatt nem válaszolt")
                if line is None:
                    raise McpError("az MCP-szerver leállt")
                try:
                    msg = json.loads(line)
                except ValueError:
                    continue
                if msg.get("id") != rid:          # értesítés vagy más: figyelmen kívül
                    continue
                if "error" in msg:
                    raise McpError(str(msg["error"].get("message", msg["error"]))[:300])
                return msg.get("result", {})

    def list_tools(self) -> list:
        self.start()
        return self._request("tools/list", {}).get("tools", [])

    def call(self, tool: str, args: dict) -> str:
        self.start()
        res = self._request("tools/call", {"name": tool, "arguments": args})
        text = "\n".join(c.get("text", "") for c in res.get("content", []) if c.get("type") == "text")
        if res.get("isError"):
            raise McpError(text[:300] or "a szerver hibát jelzett")
        return text[:MAX_TEXT]

    def close(self):
        p = self.proc
        if p and p.poll() is None:
            try:
                p.stdin.close()
                p.terminate()
                p.wait(timeout=3)
                for st in (p.stdout, p.stderr):
                    if st:
                        st.close()
            except Exception:
                try:
                    p.kill()
                except Exception:
                    pass


class McpHub:
    """A mcp.toml beolvasása + kliensek kezelése + allow-list."""

    def __init__(self, config_path=None, popen=spawn.popen, timeout=30.0):
        self.servers, self.specs, self.problems = {}, {}, []
        self.clients = {}
        self.popen, self.timeout = popen, timeout
        self.config_path = config_path
        if config_path and os.path.exists(config_path):
            self._load(config_path)

    def _load(self, path):
        try:
            with open(path, "rb") as f:
                d = tomllib.load(f)
        except Exception as e:
            self.problems.append(f"mcp.toml: {e}")
            return
        if plat.too_open(path, 0o022):
            self.problems.append("mcp.toml: mások által írható – nem töltöm be (chmod 600)")
            return
        for name, sv in (d.get("servers") or {}).items():
            cmd = sv.get("command")
            if not (isinstance(cmd, list) and cmd and all(isinstance(c, str) for c in cmd)):
                self.problems.append(f"szerver {name}: a command egy nem üres lista kell legyen")
                continue
            ag = sv.get("agent", "")
            if ag and not isinstance(ag, str):
                self.problems.append(f"szerver {name}: az agent egy ügynök neve (szöveg)")
                ag = ""
            self.servers[name] = {"command": cmd, "env": sv.get("env", {}), "agent": ag}
        for name, t in (d.get("tools") or {}).items():
            risk = t.get("risk", "external")
            errs = []
            if not NAME_RE.match(name):
                errs.append("érvénytelen név")
            if t.get("server") not in self.servers:
                errs.append("ismeretlen szerver")
            if not t.get("tool"):
                errs.append("hiányzik a tool")
            if risk not in RISKS:
                errs.append("a risk: read | external | destructive")
            params = {}
            for pn, pt in (t.get("params") or {}).items():
                typ = str(pt).rstrip("?")
                if typ not in ("int", "str"):
                    errs.append(f"{pn}: típus int|str")
                params[pn] = (int if typ == "int" else str, not str(pt).endswith("?"))
            ag = t.get("agent", "")
            if ag and not isinstance(ag, str):
                errs.append("az agent egy ügynök neve (szöveg)")
            if errs:
                self.problems.append(f"eszköz {name}: " + "; ".join(errs))
                continue
            self.specs[name] = {"server": t["server"], "tool": t["tool"], "risk": risk,
                                "agent": ag or self.servers[t["server"]].get("agent", ""),
                                "description": t.get("description", name), "params": params,
                                "fixed": dict(t.get("fixed_args") or {}),
                                "arg_map": dict(t.get("arg_map") or {})}

    def client(self, server: str) -> McpClient:
        if server not in self.clients:
            sv = self.servers[server]
            self.clients[server] = McpClient(sv["command"], sv["env"], self.timeout, self.popen)
        return self.clients[server]

    def call(self, name: str, args: dict) -> str:
        sp = self.specs[name]
        out = dict(sp["fixed"])
        for k, v in args.items():
            out[sp["arg_map"].get(k, k)] = v
        try:
            return self.client(sp["server"]).call(sp["tool"], out)
        except McpError:
            self.clients.pop(sp["server"], None)      # a következő hívás újraindítja
            raise

    def close(self):
        for c in self.clients.values():
            c.close()
        self.clients.clear()
