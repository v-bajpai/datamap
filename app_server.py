"""Local-only DataMap app backend. No external calls, passwords, or hosted services."""
import argparse
import base64
import re
import json
import os
import threading
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

os.environ["DATAMAP_TRANSPORT"] = "web"
import tools
from scanner import HERE

SCAN_LOCK = threading.Lock()


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(tools.ARTIFACTS), **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()

    def json_response(self, value, status=200):
        payload = json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        path = urlparse(self.path).path
        if path in {"/favicon.ico", "/favicon.svg"}:
            document = (tools.ARTIFACTS / "report.html").read_text()
            match = re.search(r'rel="icon"[^>]*href="data:image/svg\+xml;base64,([^"]+)"', document)
            if not match:
                self.send_response(204)
                self.end_headers()
                return
            payload = base64.b64decode(match.group(1))
            self.send_response(200)
            self.send_header("Content-Type", "image/svg+xml")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return
        if path == "/api/status":
            return self.json_response({"app": "DataMap", "mode": "local-demo", "scanner": True,
                                       "allowed_root": str(tools.ALLOWED_ROOT)})
        if path.startswith("/api/snapshot/"):
            try:
                return self.json_response(tools.load_scan(path.rsplit("/", 1)[-1]))
            except (ValueError, OSError) as exc:
                return self.json_response({"error": str(exc)}, 404)
        if path == "/api/history":
            rows = []
            for file in (tools.ARTIFACTS / "scans").glob("*.json"):
                snapshot = json.loads(file.read_text())
                rows.append({"scan_id": snapshot["scan_id"], "files": snapshot["files_scanned"],
                             "services": sum(f["status"] == "active_call" for f in snapshot["findings"]),
                             "risks": sum(len(f["risk_flags"]) for f in snapshot["findings"]),
                             "seconds": snapshot["elapsed_seconds"],
                             "saved_at": datetime.fromtimestamp(file.stat().st_mtime, timezone.utc).isoformat()})
            return self.json_response(sorted(rows, key=lambda row: row["saved_at"], reverse=True))
        if path == "/api/activity":
            file = tools.ARTIFACTS / "tool_calls.jsonl"
            entries = [json.loads(line) for line in file.read_text().splitlines()[-80:]] if file.exists() else []
            return self.json_response([{"timestamp": e["timestamp"], "tool": e["tool"], "input": e["input"],
                                        "transport": e.get("transport", "unknown"), "error": e.get("error"),
                                        "scan_id": e.get("output", {}).get("scan_id")} for e in reversed(entries)])
        if path == "/":
            self.path = "/report.html"
        return super().do_GET()

    def do_POST(self):
        if urlparse(self.path).path != "/api/scan":
            return self.json_response({"error": "Unknown endpoint"}, 404)
        expected = {f"http://127.0.0.1:{self.server.server_port}", f"http://localhost:{self.server.server_port}"}
        if self.headers.get("Origin") not in expected or "application/json" not in self.headers.get("Content-Type", ""):
            return self.json_response({"error": "Use the local DataMap app to start a scan."}, 403)
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length < 64000:
                raise ValueError("Invalid request size")
            body = json.loads(self.rfile.read(length))
            path = body.get("path") or str(tools.ALLOWED_ROOT)
            with SCAN_LOCK:
                result = tools.scan_repo(path)
                tools.generate_report(result["scan_id"])
                snapshot = tools.load_scan(result["scan_id"])
            return self.json_response(snapshot)
        except (ValueError, OSError, TypeError) as exc:
            return self.json_response({"error": str(exc)}, 400)


def main():
    parser = argparse.ArgumentParser(description="Serve the interactive DataMap app on loopback only")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    latest = tools.ARTIFACTS / "latest_scan_id.txt"
    try:
        tools.load_scan(latest.read_text().strip())
    except (OSError, ValueError):
        # A fresh clone names a latest scan but does not include the scan itself.
        tools.scan_repo(str(tools.ALLOWED_ROOT))
    tools.generate_report(latest.read_text().strip())
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"DataMap: http://127.0.0.1:{args.port}/report.html", flush=True)
    print("Local demo workspace. Sign-in is a browser demo session, not production authentication.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()


if __name__ == "__main__":
    main()
