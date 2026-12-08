"""HTTP surface of the engine.

Three jobs on one port (default 8941, LAN-bound):
  1. JSON API the Recipes UI (served by FPP under www/) calls.
  2. Inbound webhook endpoints: GET/POST /hook/<recipeId> -> fires that recipe.
  3. (optional) Emulated Hue bridge endpoints for Alexa/Google, routed to hue.py.

No auth, CORS wide open: this is meant to live on a private show network, same
posture as efl-logic-io. Keep it off the public internet.
"""
import json
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler


class Handler(BaseHTTPRequestHandler):
    engine = None   # set on the server instance below

    # ---- quiet default logging (engine has its own log) ----
    def log_message(self, fmt, *args):
        pass

    # ---- helpers ----
    def _send(self, status, body, ctype="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body)
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def _body(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            return self.rfile.read(n).decode("utf-8", "replace") if n else ""
        except Exception:
            return ""

    def _path(self):
        return self.path.split("?", 1)[0].rstrip("/") or "/"

    # ---- methods ----
    def do_OPTIONS(self):
        self._send(204, "")

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        e = self.engine
        p = self._path()

        if p == "/" or p == "/health":
            return self._send(200, {"ok": True, "plugin": "fpp-Recipes",
                                    "version": e.version})
        if p == "/api/config":
            return self._send(200, e.get_config())
        if p == "/api/catalog":
            return self._send(200, e.get_catalog())
        if p == "/api/status":
            return self._send(200, e.get_status())
        if p == "/api/fppcommands":
            return self._send(200, e.fpp_commands())
        if p == "/api/presets":
            return self._send(200, e.preset_names())
        if p.startswith("/hook/"):
            rid = p[len("/hook/"):]
            fired = e.fire_hook(rid)
            return self._send(200 if fired else 404,
                              {"fired": fired, "recipe": rid})

        hue = self._try_hue("GET", p, "")
        if hue is not None:
            return
        self._send(404, {"error": "not found"})

    def do_POST(self):
        e = self.engine
        p = self._path()
        body = self._body()

        if p == "/api/config":
            try:
                cfg = json.loads(body or "{}")
            except Exception as ex:
                return self._send(400, {"error": f"bad json: {ex}"})
            try:
                e.save_config(cfg)
            except PermissionError as ex:
                return self._send(500, {"error":
                    f"Cannot write the config file (permission denied): {ex}. "
                    "Fix on the box: sudo chown -R fpp:fpp "
                    "/home/fpp/media/plugindata/fpp-Recipes"})
            except Exception as ex:
                return self._send(500, {"error": f"Save failed: {ex}"})
            return self._send(200, {"ok": True})
        if p.startswith("/api/test/"):
            rid = p[len("/api/test/"):]
            ok = e.test_run(rid)
            return self._send(200 if ok else 404, {"ran": ok, "recipe": rid})
        if p.startswith("/hook/"):
            rid = p[len("/hook/"):]
            fired = e.fire_hook(rid)
            return self._send(200 if fired else 404, {"fired": fired, "recipe": rid})

        hue = self._try_hue("POST", p, body)
        if hue is not None:
            return
        self._send(404, {"error": "not found"})

    def do_PUT(self):
        p = self._path()
        body = self._body()
        hue = self._try_hue("PUT", p, body)
        if hue is not None:
            return
        self._send(404, {"error": "not found"})

    def _try_hue(self, method, path, body):
        api = self.engine.hue_api()
        if not api:
            return None
        res = api.handle(method, path, body)
        if res is None:
            return None
        status, ctype, out = res
        self._send(status, out, ctype)
        return True


def serve(engine, host, port):
    httpd = ThreadingHTTPServer((host, port), Handler)
    Handler.engine = engine
    httpd.serve_forever()
