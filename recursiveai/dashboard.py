"""Read-only loopback dashboard; no external assets."""
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
import json

def render(snapshot):
    active = escape(snapshot["active"] or "none")
    rows = []
    for e in snapshot["experiments"]:
        m = e["metrics"]
        cells = [e["id"], m["variant"], f'{m["baseline_accuracy"]:.1%}',
                 f'{m["candidate_accuracy"]:.1%}', f'{m["gain"]:+.1%}',
                 str(e["policy"]["pass"]), e["decision"] or "pending", e["reviewer"] or ""]
        rows.append("<tr>" + "".join("<td>" + escape(str(c)) + "</td>" for c in cells) + "</tr>")
    return """<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>RecursiveAI OS | Evidence</title><style>
body{background:#101827;color:#e5edf8;font:16px system-ui;margin:4vw}
h1{color:#6ee7df}table{border-collapse:collapse;width:100%}td,th{padding:12px;border-bottom:1px solid #334155;text-align:left}
small{color:#9caec5}a{color:#6ee7df}.scroll{overflow:auto}code{color:#a5b4fc}
</style></head><body><h1>RecursiveAI OS</h1><p>Local research evidence · read-only</p>
<p>Active selection: <code>""" + active + """</code></p>
<p><small>Synthetic integration fixture; no claims of recursive intelligence.</small></p>
<div class="scroll"><table><thead><tr><th>Experiment</th><th>Variant</th><th>Baseline</th>
<th>Candidate</th><th>Gain</th><th>Gate</th><th>Decision</th><th>Reviewer</th></tr></thead><tbody>""" + "".join(rows) + """</tbody></table></div>
<p><a href="/api/experiments">JSON evidence</a> · refresh to update</p></body></html>"""

def serve(registry, port):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path not in ("/", "/api/experiments", "/healthz"):
                self.send_error(404)
                return
            if self.headers.get("Host") not in (f"127.0.0.1:{port}", f"localhost:{port}"):
                self.send_error(403)
                return
            if self.path == "/healthz":
                body, mime = b'{"status":"ok"}', "application/json"
            elif self.path == "/api/experiments":
                body = json.dumps(registry.snapshot(), allow_nan=False).encode()
                mime = "application/json"
            else:
                body, mime = render(registry.snapshot()).encode(), "text/html"
            self.send_response(200)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)
    with HTTPServer(("127.0.0.1", port), Handler) as server:
        print(f"Dashboard: http://127.0.0.1:{port}", flush=True)
        server.serve_forever()
