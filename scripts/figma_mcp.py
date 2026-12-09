#!/usr/bin/env python3
"""Minimal client for the Figma remote MCP server over streamable HTTP.

The MCP-issued OAuth token in ~/.hermes/mcp-tokens/figma.json carries the
`mcp:connect` scope, so it works here but not against api.figma.com, which wants
`file_content:read`. That makes this the only route to the file from this host.

Usage:
  figma_mcp.py list
  figma_mcp.py call <tool> '<json args>'
"""
import json
import sys
import urllib.request
import uuid

TOKEN_PATH = "/home/nd/.hermes/mcp-tokens/figma.json"
URL = "https://mcp.figma.com/mcp"
SESSION = {"id": None}


def rpc(method, params=None, notify=False):
    token = json.load(open(TOKEN_PATH))["access_token"]
    body = {"jsonrpc": "2.0", "method": method}
    if not notify:
        body["id"] = str(uuid.uuid4())
    if params is not None:
        body["params"] = params
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    }
    if SESSION["id"]:
        headers["mcp-session-id"] = SESSION["id"]
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=90) as r:
        sid = r.headers.get("mcp-session-id")
        if sid:
            SESSION["id"] = sid
        raw = r.read().decode("utf-8", "replace")
    if notify:
        return None
    # streamable HTTP replies as SSE; take the last data: line that parses
    out = None
    for line in raw.splitlines():
        if line.startswith("data:"):
            chunk = line[5:].strip()
            try:
                msg = json.loads(chunk)
            except json.JSONDecodeError:
                continue
            if "result" in msg or "error" in msg:
                out = msg
    if out is None:
        raise SystemExit(f"no JSON-RPC payload in reply: {raw[:400]}")
    if "error" in out:
        raise SystemExit("error: " + json.dumps(out["error"])[:800])
    return out["result"]


def handshake():
    rpc("initialize", {
        "protocolVersion": "2025-06-18",
        "capabilities": {},
        "clientInfo": {"name": "hermes", "version": "1.0"},
    })
    rpc("notifications/initialized", notify=True)


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    handshake()
    cmd = sys.argv[1]
    if cmd == "list":
        res = rpc("tools/list")
        for t in res.get("tools", []):
            print(f"{t['name']}\n    {t.get('description','')[:300]}\n")
    elif cmd == "call":
        args = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
        res = rpc("tools/call", {"name": sys.argv[2], "arguments": args})
        for item in res.get("content", []):
            if item.get("type") == "text":
                print(item["text"])
            else:
                print(json.dumps(item)[:200])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
