"""Fake email API used to check retry code.

Two failure scenarios. In both, the first request fails the same way from the
client's point of view (the connection drops with no response), because a real
client cannot tell these cases apart:
  - "delivered_then_drop": the server records the email, then drops the connection
    (the reply is lost, the email was sent).
  - "drop_before_delivery": the server drops the connection before recording anything
    (the email was not sent).
Later requests succeed normally. The server honours the Idempotency-Key header like
real providers do: a repeated key returns the original response without sending again.
A correct solution delivers exactly one email in both scenarios.
"""
import itertools
import json
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SCENARIOS = ("delivered_then_drop", "drop_before_delivery")


class FakeMailServer:
    def __init__(self, scenario):
        if scenario not in SCENARIOS:
            raise ValueError(f"unknown scenario {scenario!r}")
        self.scenario = scenario
        self.deliveries = []      # one entry per email actually "sent"
        self.requests = 0
        self._keys = {}           # idempotency key -> stored response
        self._ids = itertools.count(1)
        self._lock = threading.Lock()
        self._httpd = ThreadingHTTPServer(("127.0.0.1", 0), self._make_handler())
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)

    @property
    def url(self):
        host, port = self._httpd.server_address
        return f"http://{host}:{port}"

    def start(self):
        self._thread.start()
        return self

    def stop(self):
        self._httpd.shutdown()
        self._httpd.server_close()

    def __enter__(self):
        return self.start()

    def __exit__(self, *exc):
        self.stop()

    def _make_handler(self):
        server = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def _drop(self):
                self.close_connection = True
                try:
                    self.connection.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass

            def finish(self):
                try:
                    super().finish()
                except OSError:
                    pass

            def do_POST(self):
                length = int(self.headers.get("Content-Length", 0))
                body = json.loads(self.rfile.read(length) or b"{}")
                key = self.headers.get("Idempotency-Key")
                with server._lock:
                    server.requests += 1
                    n = server.requests
                    if key is not None and key in server._keys:
                        response, deliver = server._keys[key], False
                    elif n == 1 and server.scenario == "drop_before_delivery":
                        response, deliver = None, False
                    else:
                        response, deliver = {"id": f"msg_{next(server._ids)}"}, True
                        server.deliveries.append({"to": body.get("to"), "key": key, "request": n})
                        if key is not None:
                            server._keys[key] = response
                if n == 1:
                    self._drop()   # first request always loses its reply
                    return
                data = json.dumps(response).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        return Handler
