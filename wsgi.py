import json
import mimetypes
import os
from pathlib import Path
from urllib.parse import unquote

from server import (
    DATA_DIR,
    ROOT,
    SESSIONS_FILE,
    STATE_DIR,
    USERS_FILE,
    bearer_token,
    create_session,
    delete_session,
    get_session,
    hash_password,
    normalize_name,
    read_json,
    utcnow,
    write_json,
)


def send_json(start_response, status, payload):
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    start_response(
        status,
        [
            ("Content-Type", "application/json; charset=utf-8"),
            ("Content-Length", str(len(body))),
            ("Access-Control-Allow-Origin", "*"),
        ],
    )
    return [body]


def read_body(environ):
    try:
        length = int(environ.get("CONTENT_LENGTH") or 0)
    except (TypeError, ValueError):
        length = 0
    if length <= 0:
        return {}
    raw = environ["wsgi.input"].read(length)
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return {}


def request_headers(environ):
    headers = {}
    for key, value in environ.items():
        if key.startswith("HTTP_"):
            name = key[5:].replace("_", "-").title()
            headers[name] = value
    return headers


def handle_register(environ, start_response):
    payload = read_body(environ)
    name = normalize_name(payload.get("name"))
    password = str(payload.get("password") or "")
    if not (2 <= len(name) <= 30):
        return send_json(start_response, "400 Bad Request", {"ok": False, "message": "账号长度需为 2-30 个字符"})
    if not (6 <= len(password) <= 80):
        return send_json(start_response, "400 Bad Request", {"ok": False, "message": "密码长度需为 6-80 位"})
    users = read_json(USERS_FILE, {})
    if name in users:
        return send_json(start_response, "409 Conflict", {"ok": False, "message": "该账号已注册"})
    salt = os.urandom(16).hex()
    users[name] = {
        "id": f"u-{os.urandom(8).hex()}",
        "name": name,
        "salt": salt,
        "hash": hash_password(password, salt),
        "created_at": utcnow(),
        "last_login_at": utcnow(),
    }
    write_json(USERS_FILE, users)
    token = create_session(name)
    return send_json(start_response, "200 OK", {"ok": True, "username": name, "token": token})


def handle_login(environ, start_response):
    payload = read_body(environ)
    name = normalize_name(payload.get("name"))
    password = str(payload.get("password") or "")
    users = read_json(USERS_FILE, {})
    user = users.get(name)
    if not user or user.get("hash") != hash_password(password, user.get("salt", "")):
        return send_json(start_response, "401 Unauthorized", {"ok": False, "message": "账号或密码不正确"})
    user["last_login_at"] = utcnow()
    write_json(USERS_FILE, users)
    token = create_session(name)
    return send_json(start_response, "200 OK", {"ok": True, "username": name, "token": token})


def handle_logout(environ, start_response):
    token = bearer_token(request_headers(environ))
    if token:
        delete_session(token)
    return send_json(start_response, "200 OK", {"ok": True})


def handle_me(environ, start_response):
    session = get_session(bearer_token(request_headers(environ)))
    if not session:
        return send_json(start_response, "401 Unauthorized", {"ok": False, "message": "登录状态已失效"})
    users = read_json(USERS_FILE, {})
    user = users.get(session["username"])
    if not user:
        return send_json(start_response, "401 Unauthorized", {"ok": False, "message": "账号不存在"})
    return send_json(
        start_response,
        "200 OK",
        {
            "ok": True,
            "username": user["name"],
            "createdAt": user.get("created_at"),
            "lastLoginAt": user.get("last_login_at"),
        },
    )


def handle_get_state(environ, start_response):
    session = get_session(bearer_token(request_headers(environ)))
    if not session:
        return send_json(start_response, "401 Unauthorized", {"ok": False, "message": "登录状态已失效"})
    state_path = STATE_DIR / f"{session['username']}.json"
    state = read_json(state_path, None)
    return send_json(start_response, "200 OK", {"ok": True, "state": state})


def handle_save_state(environ, start_response):
    session = get_session(bearer_token(request_headers(environ)))
    if not session:
        return send_json(start_response, "401 Unauthorized", {"ok": False, "message": "登录状态已失效"})
    payload = read_body(environ)
    state = payload.get("state")
    if not isinstance(state, dict):
        return send_json(start_response, "400 Bad Request", {"ok": False, "message": "state 必须是对象"})
    state_path = STATE_DIR / f"{session['username']}.json"
    write_json(state_path, state)
    return send_json(start_response, "200 OK", {"ok": True, "updatedAt": utcnow()})


def serve_static(start_response, path):
    if path in ("", "/"):
        path = "/index.html"
    relative = path.lstrip("/")
    target = (ROOT / relative).resolve()
    root = ROOT.resolve()
    if not str(target).startswith(str(root)):
        return send_json(start_response, "404 Not Found", {"ok": False, "message": "文件不存在"})
    if target.is_dir():
        target = target / "index.html"
    if not target.is_file():
        return send_json(start_response, "404 Not Found", {"ok": False, "message": "文件不存在"})
    if target.suffix == ".webmanifest":
        content_type = "application/manifest+json"
    else:
        content_type = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
    body = target.read_bytes()
    start_response(
        "200 OK",
        [
            ("Content-Type", content_type),
            ("Content-Length", str(len(body))),
        ],
    )
    return [body]


def application(environ, start_response):
    path = unquote(environ.get("PATH_INFO", "/"))
    method = environ.get("REQUEST_METHOD", "GET")

    if path == "/api/health" and method == "GET":
        return send_json(start_response, "200 OK", {"ok": True})
    if path == "/api/auth/register" and method == "POST":
        return handle_register(environ, start_response)
    if path == "/api/auth/login" and method == "POST":
        return handle_login(environ, start_response)
    if path == "/api/auth/logout" and method == "POST":
        return handle_logout(environ, start_response)
    if path == "/api/me" and method == "GET":
        return handle_me(environ, start_response)
    if path == "/api/state" and method == "GET":
        return handle_get_state(environ, start_response)
    if path == "/api/state" and method == "POST":
        return handle_save_state(environ, start_response)
    if path.startswith("/api/") or path.startswith("/data/"):
        return send_json(start_response, "404 Not Found", {"ok": False, "message": "接口不存在"})
    if method != "GET" and method != "HEAD":
        return send_json(start_response, "405 Method Not Allowed", {"ok": False, "message": "方法不允许"})
    return serve_static(start_response, path)


if __name__ == "__main__":
    print("wsgi.py is intended for PythonAnywhere or WSGI servers.")
