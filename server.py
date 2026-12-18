#!/usr/bin/env python3
import argparse
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit

import api
import static_files
import z_backend

MAX_REQUEST_BYTES = z_backend.MAX_STATE_BYTES + 64 * 1024


def _comma_list(value):
    return {item.strip() for item in str(value or "").split(",") if item.strip()}


def _trust_proxy():
    return os.getenv("Z_TRUST_PROXY", "").strip().lower() in {"1", "true", "yes"}


class ZServerHandler(BaseHTTPRequestHandler):
    server_version = "ZAccountServer/2.0"

    def _request_ip(self):
        if _trust_proxy():
            forwarded = self.headers.get("X-Forwarded-For", "")
            if forwarded:
                return forwarded.split(",", 1)[0].strip()
        return self.client_address[0] if self.client_address else None

    def _cors_headers_for(self, path):
        origin = self.headers.get("Origin")
        if path.startswith("/api/admin"):
            allowed = _comma_list(os.getenv("Z_ADMIN_ORIGINS", ""))
            if origin and origin in allowed:
                return {
                    "Access-Control-Allow-Origin": origin,
                    "Vary": "Origin",
                    "Access-Control-Allow-Headers": "Content-Type, Authorization",
                    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
                }
            return {}

        allowed = _comma_list(os.getenv("Z_ALLOWED_ORIGINS", "*"))
        cors = {
            "Access-Control-Allow-Headers": "Content-Type, Authorization",
            "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
        }
        if "*" in allowed:
            cors["Access-Control-Allow-Origin"] = "*"
        elif origin and origin in allowed:
            cors["Access-Control-Allow-Origin"] = origin
            cors["Vary"] = "Origin"
        return cors

    def _write_response(self, status, headers, body, include_cors=True):
        self.send_response(status)
        for key, value in headers.items():
            self.send_header(key, value)
        if include_cors:
            for key, value in self._cors_headers_for(
                urlsplit(self.path).path
            ).items():
                self.send_header(key, value)
        self.end_headers()
        if body:
            self.wfile.write(body)

    def _send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers = {
            **static_files.SECURITY_HEADERS,
            "Content-Type": "application/json; charset=utf-8",
            "Content-Length": str(len(body)),
            "Cache-Control": "no-store",
        }
        self._write_response(status, headers, body)

    def _read_json_body(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = -1
        if length < 0:
            raise ValueError("invalid content length")
        if length > MAX_REQUEST_BYTES:
            raise OverflowError("request body too large")
        if length == 0:
            return {}
        raw = self.rfile.read(length)
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise ValueError("invalid json") from error
        if not isinstance(payload, dict):
            raise ValueError("json body must be an object")
        return payload

    def _handle_api(self, method):
        parsed = urlsplit(self.path)
        path = unquote(parsed.path)
        query = api.query_from_string(parsed.query)
        body = {}
        if method in {"POST", "PUT", "PATCH"}:
            try:
                body = self._read_json_body()
            except OverflowError:
                self._send_json(
                    413,
                    {
                        "ok": False,
                        "message": "请求数据过大，最大 1 MB",
                        "code": "request_too_large",
                    },
                )
                return
            except ValueError:
                self._send_json(
                    400,
                    {
                        "ok": False,
                        "message": "请求内容不是有效的 JSON 对象",
                        "code": "invalid_json",
                    },
                )
                return

        status, payload = api.dispatch(
            method,
            path,
            self.headers,
            body,
            query,
            {
                "ip": self._request_ip(),
                "user_agent": self.headers.get("User-Agent"),
            },
        )
        self._send_json(status, payload)

    def _handle_request(self, method):
        parsed = urlsplit(self.path)
        path = unquote(parsed.path)
        if path.startswith("/api/"):
            if method == "HEAD":
                self._send_json(405, {"ok": False, "message": "方法不允许"})
                return
            self._handle_api(method)
            return
        if method not in {"GET", "HEAD"}:
            self._send_json(405, {"ok": False, "message": "方法不允许"})
            return
        status, headers, body = static_files.static_response(path, method)
        if method == "GET" and status == 200:
            z_backend.record_page_view(
                path,
                {
                    "ip": self._request_ip(),
                    "user_agent": self.headers.get("User-Agent"),
                },
            )
        self._write_response(status, headers, body, include_cors=False)

    def do_GET(self):
        self._handle_request("GET")

    def do_HEAD(self):
        self._handle_request("HEAD")

    def do_POST(self):
        self._handle_request("POST")

    def do_PATCH(self):
        self._handle_request("PATCH")

    def do_DELETE(self):
        self._handle_request("DELETE")

    def do_OPTIONS(self):
        path = unquote(urlsplit(self.path).path)
        self.send_response(204)
        for key, value in self._cors_headers_for(path).items():
            self.send_header(key, value)
        self.send_header("Access-Control-Max-Age", "600")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, fmt, *args):
        sys.stderr.write(
            "%s - - [%s] %s\n"
            % (self.address_string(), self.log_date_time_string(), fmt % args)
        )


def main():
    parser = argparse.ArgumentParser(description="Z account, state and admin server")
    parser.add_argument(
        "port",
        nargs="?",
        type=int,
        default=int(os.getenv("PORT", "8000")),
    )
    parser.add_argument(
        "--host",
        default=os.getenv("Z_HOST", "0.0.0.0"),
        help="listen address (default: 0.0.0.0)",
    )
    args = parser.parse_args()

    z_backend.initialize()
    server = ThreadingHTTPServer((args.host, args.port), ZServerHandler)
    print(f"Z server running at http://127.0.0.1:{args.port}")
    print(f"User app: http://127.0.0.1:{args.port}/")
    print(f"Admin panel: http://127.0.0.1:{args.port}/admin.html")
    print(f"SQLite database: {z_backend.DB_PATH}")
    if z_backend.ADMIN_BOOTSTRAP_FILE.exists():
        print(f"Admin bootstrap file: {z_backend.ADMIN_BOOTSTRAP_FILE}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
