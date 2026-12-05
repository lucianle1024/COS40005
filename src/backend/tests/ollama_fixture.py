"""Local Ollama HTTP fixture for the connected browser check only."""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/api/chat":
            self.send_error(404)
            return
        request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if not request.get("messages") or not request.get("format"):
            self.send_error(400)
            return
        report = {
            "summary": "Synthetic browser test report.",
            "reported_iocs": [],
            "timeline": [],
            "recommended_actions": [],
        }
        body = json.dumps({"message": {"content": json.dumps(report)}}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    HTTPServer(("127.0.0.1", 11465), Handler).serve_forever()
