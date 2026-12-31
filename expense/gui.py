"""A web page over the same `expense` command: python gui.py EXE DATA_DIR [PORT]. Local use only."""
import json, pathlib, subprocess, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PAGE = pathlib.Path(__file__).with_name("gui.html")
EXE = str(pathlib.Path(sys.argv[1]).resolve())


class Handler(BaseHTTPRequestHandler):
    def reply(self, kind, body):
        self.send_response(200)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.reply("text/html", PAGE.read_bytes())

    def do_POST(self):
        # Another site open in the same browser must not be able to approve anything.
        if self.headers.get("Origin") not in [f"http://{h}:{self.server.server_port}" for h in ("127.0.0.1", "localhost")]:
            return self.send_error(403)
        args = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        r = subprocess.run([EXE, *args], cwd=sys.argv[2], capture_output=True, text=True, encoding="utf8")
        if r.returncode == 1:
            out = {"error": json.loads(r.stderr)["message"]}
        elif r.returncode:
            out = {"error": r.stderr.strip()}
        else:
            out = {"rows": [json.loads(x) for x in r.stdout.splitlines()]}
        self.reply("application/json", json.dumps(out).encode())

    def log_message(self, *a):
        pass


server = ThreadingHTTPServer(("127.0.0.1", int(sys.argv[3]) if len(sys.argv) > 3 else 0), Handler)
print(f"http://127.0.0.1:{server.server_port}/", flush=True)
server.serve_forever()
