#!/usr/bin/env python3
"""DeoistHost (Dee) comms port server (stdlib only, localhost only).

One dedicated port where all PocketPro concierges dialogue and DeoistHost (Dee)
tracks step agents. Port standard: bind-tested wildcard+loopback,
+1 walk, plain busy message, identity check. Default base 5099
(ROOT_COMMS_PORT overrides). Protocol: docs/CONCIERGE_COMMS.md.
"""
import json, os, socket, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.services.concierge_comms import ConciergeComms

COMMS = ConciergeComms()

def port_free(port):
    for host in ("0.0.0.0", "127.0.0.1"):
        s = socket.socket()
        try:
            s.bind((host, port))
        except OSError:
            return False
        finally:
            s.close()
    return True

def resolve_port(base, walk=10):
    for port in range(base, base + walk + 1):
        if port_free(port):
            if port != base:
                print(f"Port {base} is busy — using {port} instead. Nothing else was stopped.", flush=True)
            return port
    raise SystemExit(f"No free comms port from {base} (+{walk}). Close something and retry.")

class Handler(BaseHTTPRequestHandler):
    def _json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            return self._json({"status": "ok", "app": "PocketProRoot", "host": "DeoistHost", "host_short": "Dee", "service": "concierge-comms"})
        if self.path == "/board":
            return self._json(COMMS.board())
        if self.path.startswith("/thread/"):
            t = COMMS.thread(self.path.split("/", 2)[2])
            return self._json(t or {"error": "no such thread"}, 200 if t else 404)
        return self._json({"error": "unknown path"}, 404)

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        try:
            if self.path == "/register":
                return self._json(COMMS.register(data["name"], data.get("port"), data.get("app")))
            if self.path == "/heartbeat":
                return self._json(COMMS.heartbeat(data["name"]))
            if self.path == "/thread":
                return self._json(COMMS.open_thread(data.get("title", "Untitled"), data.get("owner", "PocketProRoot")))
            if self.path == "/step":
                return self._json(COMMS.step(data["thread_id"], data["agent"], data["action"],
                                             data.get("status", "running"), data.get("detail", "")))
            if self.path == "/message":
                return self._json(COMMS.message(data["thread_id"], data["sender"], data["text"], data.get("to")))
            if self.path == "/handoff":
                return self._json(COMMS.handoff(data["thread_id"], data["from_agent"], data["to_agent"], data.get("note", "")))
        except KeyError as e:
            return self._json({"error": f"missing field {e}"}, 400)
        return self._json({"error": "unknown path"}, 404)

    def log_message(self, *a):
        pass

if __name__ == "__main__":
    base = int(os.environ.get("ROOT_COMMS_PORT", "5099"))
    port = resolve_port(base)
    print(f"DeoistHost (Dee) comms ready for PocketProRoot: http://127.0.0.1:{port} (localhost only)", flush=True)
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()
