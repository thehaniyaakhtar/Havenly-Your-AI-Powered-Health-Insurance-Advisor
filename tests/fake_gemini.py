"""A stand-in for the Gemini service, so tests use the real client library."""
import json
import os
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from unittest.mock import patch


@contextmanager
def fake_gemini(answer, key_name):
    """Yields the list of prompts that were received."""
    prompts = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            prompts.append(body["contents"][0]["parts"][0]["text"])
            reply = {"candidates": [{"content": {"role": "model", "parts": [{"text": answer}]}}]}
            data = json.dumps(reply).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    Thread(target=server.serve_forever, daemon=True).start()
    settings = {
        key_name: "test", "NO_PROXY": "127.0.0.1",
        "GOOGLE_GEMINI_BASE_URL": f"http://127.0.0.1:{server.server_port}",
    }
    try:
        with patch.dict(os.environ, settings):
            yield prompts
    finally:
        server.shutdown()
        server.server_close()
