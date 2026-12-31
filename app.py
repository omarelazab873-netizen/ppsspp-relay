#!/usr/bin/env python3
"""Standalone HTTP/WebSocket entrypoint for the PPSSPP Web Ad-Hoc Relay.

Handles:
  - GET /healthz    -> JSON health check (protocol v1)
  - GET /adhoc      -> WebSocket upgrade for PRO control
  - GET /adhoc/*    -> WebSocket upgrades for udp, tcp-listen, tcp-connect, signal, sessions
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
import signal
from urllib.parse import urlparse

from relay import AdhocWebSocketHandler, TrackedServerMixin
from relay_auth import RelayAuth


class StandaloneRelayServer(TrackedServerMixin, ThreadingHTTPServer):
    allow_reuse_address = True


class StandaloneRelayHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format, *args):
        print(format % args, flush=True)

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/healthz"):
            body = b'{"status":"ok","relay_protocol":1,"service":"ppsspp-adhoc-relay"}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(body)
            return

        if path == "/adhoc" or path.startswith("/adhoc/"):
            self.close_connection = True
            relay = object.__new__(AdhocWebSocketHandler)
            relay.request = self.connection
            relay.client_address = self.client_address
            relay.server = self.server
            relay.http_reader = self.rfile
            relay.http_headers = self.headers
            relay.http_path = self.path
            relay.setup()
            try:
                relay.handle()
            finally:
                relay.finish()
            return

        self.send_error(404)

    def do_HEAD(self):
        path = urlparse(self.path).path
        if path in ("/", "/healthz"):
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            return
        self.send_error(404)


def main():
    host = os.getenv("BIND", "0.0.0.0")
    port = int(os.getenv("PORT", "8080"))
    server = StandaloneRelayServer((host, port), StandaloneRelayHandler)
    server.relay_auth = RelayAuth.from_env()
    server.adhoc_enabled = True

    def stop_signal(signum, frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, stop_signal)
    print(f"PPSSPP Ad-Hoc Relay listening on http://{host}:{port}/ (auth={os.getenv('RELAY_AUTH_MODE', 'open')})", flush=True)
    print(f"  Health check: http://{host}:{port}/healthz", flush=True)
    print(f"  WebSocket:    ws://{host}:{port}/adhoc (wss:// behind Render TLS)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
