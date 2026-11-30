"""Hamis MCP-szerver a tesztekhez (stdio, JSON-RPC soronként)."""
import json
import sys

CAL = [{"summary": "Fogorvos", "start": "2026-11-23T14:00"}, {"summary": "Edzés", "start": "2026-11-24T18:00"}]
ENV_LEAK = None
for line in sys.stdin:
    try:
        m = json.loads(line)
    except ValueError:
        continue
    if "id" not in m:
        continue
    meth, rid = m["method"], m["id"]
    if meth == "initialize":
        res = {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "fake"}}
    elif meth == "tools/list":
        res = {"tools": [{"name": "list_events"}, {"name": "create_event"}, {"name": "delete_all"}]}
    elif meth == "tools/call":
        n, a = m["params"]["name"], m["params"]["arguments"]
        import os
        if n == "list_events":
            text = json.dumps({"events": CAL, "args": a})
        elif n == "create_event":
            text = "létrehozva: " + json.dumps(a, ensure_ascii=False)
        elif n == "leak":
            text = "ANTHROPIC=" + os.environ.get("ANTHROPIC_API_KEY", "nincs")
        elif n == "boom":
            res = {"isError": True, "content": [{"type": "text", "text": "hiba a szerveren"}]}
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": rid, "result": res}) + "\n"); sys.stdout.flush(); continue
        elif n == "hang":
            continue
        else:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": rid, "error": {"message": "ismeretlen eszköz"}}) + "\n"); sys.stdout.flush(); continue
        res = {"content": [{"type": "text", "text": text}]}
    else:
        sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": rid, "error": {"message": "nincs ilyen"}}) + "\n"); sys.stdout.flush(); continue
    # zajos értesítés is, hogy a kliens kezelje
    sys.stdout.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/message", "params": {}}) + "\n")
    sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": rid, "result": res}) + "\n")
    sys.stdout.flush()
