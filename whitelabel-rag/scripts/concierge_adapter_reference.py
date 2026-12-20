"""Reference PocketPro concierge adapter (stdlib only).

Copy this shape into each PocketPro app: health identity, capabilities,
ask/task with steps+progress, register+heartbeat to Root comms :5099.
Contract: docs/CONCIERGE_ADAPTER.md. Root itself is the live reference.
"""
import json, os, urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

APP = os.environ.get("CONCIERGE_APP", "PocketProExample")
CAPABILITIES = ["example.ask"]

def register(port):
    body = json.dumps({"name": APP, "app": APP, "port": port,
                       "base_url": f"http://127.0.0.1:{port}",
                       "capabilities": CAPABILITIES}).encode()
    req = urllib.request.Request("http://127.0.0.1:5099/register", data=body,
                                 headers={"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=3)
    except Exception as e:
        print(f"{APP} concierge: Root comms not reachable ({e}) — plain, will retry on heartbeat")

class Handler(BaseHTTPRequestHandler):
    def _json(self, obj):
        data = json.dumps(obj).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data))); self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        if self.path == "/health":
            self._json({"status": "ok", "app": APP})
        elif self.path == "/api/concierge/capabilities":
            self._json({"app": APP, "capabilities": CAPABILITIES})
        else:
            self.send_response(404); self.end_headers()
    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        if self.path in ("/api/concierge/ask", "/api/concierge/task"):
            self._json({"app": APP, "reply": f"{APP} heard: {d.get('text', '')}",
                        "steps": [{"agent": APP, "action": "answered", "status": "done", "progress": 90}]})
        else:
            self.send_response(404); self.end_headers()
    def log_message(self, *a):
        pass

if __name__ == "__main__":
    port = int(os.environ.get("CONCIERGE_PORT", "5098"))
    register(port)
    print(f"{APP} concierge adapter ready on http://127.0.0.1:{port}")
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()
