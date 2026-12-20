import json
import os
import sys
from http import HTTPStatus
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import api
import static_files
import z_backend

MAX_REQUEST_BYTES = z_backend.MAX_STATE_BYTES + 64 * 1024
z_backend.initialize()


def _comma_list(value):
    return {item.strip() for item in str(value or "").split(",") if item.strip()}


def _status_line(code):
    try:
        phrase = HTTPStatus(code).phrase
    except ValueError:
        phrase = "Unknown"
    return f"{code} {phrase}"


def _request_headers(environ):
    headers = {}
    for key, value in environ.items():
        if key.startswith("HTTP_"):
            name = key[5:].replace("_", "-").title()
            headers[name] = value
        elif key in {"CONTENT_TYPE", "CONTENT_LENGTH"}:
            name = key.replace("_", "-").title()
            headers[name] = value
    return headers


def _request_ip(environ, headers):
    if os.getenv("Z_TRUST_PROXY", "").strip().lower() in {"1", "true", "yes"}:
        forwarded = headers.get("X-Forwarded-For", "")
        if forwarded:
            return forwarded.split(",", 1)[0].strip()
    return environ.get("REMOTE_ADDR")


def _cors_headers(path, origin):
    if path.startswith("/api/admin"):
        allowed = _comma_list(os.getenv("Z_ADMIN_ORIGINS", ""))
        if origin and origin in allowed:
            return [
                ("Access-Control-Allow-Origin", origin),
                ("Vary", "Origin"),
                ("Access-Control-Allow-Headers", "Content-Type, Authorization"),
                ("Access-Control-Allow-Methods", "GET, POST, OPTIONS"),
            ]
        return []

    allowed = _comma_list(os.getenv("Z_ALLOWED_ORIGINS", "*"))
    headers = [
        ("Access-Control-Allow-Headers", "Content-Type, Authorization"),
        ("Access-Control-Allow-Methods", "GET, POST, OPTIONS"),
    ]
    if "*" in allowed:
        headers.append(("Access-Control-Allow-Origin", "*"))
    elif origin and origin in allowed:
        headers.append(("Access-Control-Allow-Origin", origin))
        headers.append(("Vary", "Origin"))
    return headers


def _json_response(start_response, status, payload, path, origin):
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = [
        ("Content-Type", "application/json; charset=utf-8"),
        ("Content-Length", str(len(body))),
        ("Cache-Control", "no-store"),
        *static_files.SECURITY_HEADERS.items(),
        *_cors_headers(path, origin),
    ]
    start_response(_status_line(status), headers)
    return [body]


def _read_body(environ):
    try:
        length = int(environ.get("CONTENT_LENGTH") or 0)
    except (TypeError, ValueError):
        length = -1
    if length < 0:
        raise ValueError("invalid content length")
    if length > MAX_REQUEST_BYTES:
        raise OverflowError("request body too large")
    if length == 0:
        return {}
    raw = environ["wsgi.input"].read(length)
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("invalid json") from error
    if not isinstance(payload, dict):
        raise ValueError("json body must be an object")
    return payload


def application(environ, start_response):
    z_backend.initialize()
    method = str(environ.get("REQUEST_METHOD", "GET")).upper()
    path = unquote(environ.get("PATH_INFO", "/") or "/")
    origin = environ.get("HTTP_ORIGIN")

    if path.startswith("/api/"):
        if method == "OPTIONS":
            start_response(
                "204 No Content",
                [
                    *_cors_headers(path, origin),
                    ("Access-Control-Max-Age", "600"),
                    ("Content-Length", "0"),
                ],
            )
            return [b""]
        if method == "HEAD":
            return _json_response(
                start_response, 405, {"ok": False, "message": "方法不允许"}, path, origin
            )
        headers = _request_headers(environ)
        body = {}
        if method in {"POST", "PUT", "PATCH"}:
            try:
                body = _read_body(environ)
            except OverflowError:
                return _json_response(
                    start_response,
                    413,
                    {
                        "ok": False,
                        "message": "请求数据过大，最大 1 MB",
                        "code": "request_too_large",
                    },
                    path,
                    origin,
                )
            except ValueError:
                return _json_response(
                    start_response,
                    400,
                    {
                        "ok": False,
                        "message": "请求内容不是有效的 JSON 对象",
                        "code": "invalid_json",
                    },
                    path,
                    origin,
                )
        status, payload = api.dispatch(
            method,
            path,
            headers,
            body,
            api.query_from_string(environ.get("QUERY_STRING", "")),
            {
                "ip": _request_ip(environ, headers),
                "user_agent": headers.get("User-Agent"),
            },
        )
        return _json_response(start_response, status, payload, path, origin)

    if method not in {"GET", "HEAD"}:
        return _json_response(
            start_response, 405, {"ok": False, "message": "方法不允许"}, path, origin
        )
    status, headers, body = static_files.static_response(path, method)
    if method == "GET" and status == 200:
        request_headers = _request_headers(environ)
        z_backend.record_page_view(
            path,
            {
                "ip": _request_ip(environ, request_headers),
                "user_agent": request_headers.get("User-Agent"),
            },
        )
    start_response(_status_line(status), list(headers.items()))
    return [body]


if __name__ == "__main__":
    print("wsgi.py is intended for PythonAnywhere or WSGI servers.")
