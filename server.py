#!/usr/bin/env python3
import argparse
import hashlib
import json
import os
import secrets
import time
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("Z_DATA_DIR", str(ROOT / "data")))
USERS_FILE = DATA_DIR / "users.json"
SESSIONS_FILE = DATA_DIR / "sessions.json"
STATE_DIR = DATA_DIR / "states"
TOKEN_TTL_SECONDS = 30 * 24 * 60 * 60
PBKDF2_ITERATIONS = 120_000


def utcnow():
    return datetime.now(timezone.utc).isoformat()


def read_json(path, default):
    try:
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return default


def write_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    with tmp_path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
    os.replace(tmp_path, path)


def hash_password(password, salt):
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), PBKDF2_ITERATIONS
    ).hex()


def normalize_name(name):
    return str(name or "").strip().lower()


def create_session(username):
    sessions = read_json(SESSIONS_FILE, {})
    sessions = {
        token: record
        for token, record in sessions.items()
        if record.get("expires_at", 0) > time.time()
    }
    token = secrets.token_urlsafe(32)
    sessions[token] = {
        "username": username,
        "expires_at": time.time() + TOKEN_TTL_SECONDS,
    }
    write_json(SESSIONS_FILE, sessions)
    return token


def get_session(token):
    if not token:
        return None
    sessions = read_json(SESSIONS_FILE, {})
    record = sessions.get(token)
    if not record or record.get("expires_at", 0) <= time.time():
        return None
    return record


def delete_session(token):
    sessions = read_json(SESSIONS_FILE, {})
    if token in sessions:
        sessions.pop(token, None)
        write_json(SESSIONS_FILE, sessions)


def bearer_token(headers):
    value = headers.get("Authorization", "")
    if value.lower().startswith("bearer "):
        return value[7:].strip()
    return None


class ZServerHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header(
            "Access-Control-Allow-Headers", "Content-Type, Authorization"
        )
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.end_headers()

    def send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_json_body(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        try:
            return json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return {}

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/health":
            self.send_json(200, {"ok": True})
            return
        if path == "/api/me":
            self.handle_me()
            return
        if path == "/api/state":
            self.handle_get_state()
            return
        if path.startswith("/api/") or path.startswith("/data/"):
            self.send_json(404, {"ok": False, "message": "接口不存在"})
            return
        return super().do_GET()

    def do_POST(self):
        path = urlparse(self.path).path
        if path == "/api/auth/register":
            self.handle_register()
            return
        if path == "/api/auth/login":
            self.handle_login()
            return
        if path == "/api/auth/logout":
            self.handle_logout()
            return
        if path == "/api/state":
            self.handle_save_state()
            return
        self.send_json(404, {"ok": False, "message": "接口不存在"})

    def handle_register(self):
        payload = self.read_json_body()
        name = normalize_name(payload.get("name"))
        password = str(payload.get("password") or "")
        if not (2 <= len(name) <= 30):
            self.send_json(400, {"ok": False, "message": "账号长度需为 2-30 个字符"})
            return
        if not (6 <= len(password) <= 80):
            self.send_json(400, {"ok": False, "message": "密码长度需为 6-80 位"})
            return
        users = read_json(USERS_FILE, {})
        if name in users:
            self.send_json(409, {"ok": False, "message": "该账号已注册"})
            return
        salt = secrets.token_hex(16)
        users[name] = {
            "id": f"u-{secrets.token_hex(8)}",
            "name": name,
            "salt": salt,
            "hash": hash_password(password, salt),
            "created_at": utcnow(),
            "last_login_at": utcnow(),
        }
        write_json(USERS_FILE, users)
        token = create_session(name)
        self.send_json(200, {"ok": True, "username": name, "token": token})

    def handle_login(self):
        payload = self.read_json_body()
        name = normalize_name(payload.get("name"))
        password = str(payload.get("password") or "")
        users = read_json(USERS_FILE, {})
        user = users.get(name)
        if not user or user.get("hash") != hash_password(password, user.get("salt", "")):
            self.send_json(401, {"ok": False, "message": "账号或密码不正确"})
            return
        user["last_login_at"] = utcnow()
        write_json(USERS_FILE, users)
        token = create_session(name)
        self.send_json(200, {"ok": True, "username": name, "token": token})

    def handle_logout(self):
        token = bearer_token(self.headers)
        if token:
            delete_session(token)
        self.send_json(200, {"ok": True})

    def handle_me(self):
        session = get_session(bearer_token(self.headers))
        if not session:
            self.send_json(401, {"ok": False, "message": "登录状态已失效"})
            return
        users = read_json(USERS_FILE, {})
        user = users.get(session["username"])
        if not user:
            self.send_json(401, {"ok": False, "message": "账号不存在"})
            return
        self.send_json(
            200,
            {
                "ok": True,
                "username": user["name"],
                "createdAt": user.get("created_at"),
                "lastLoginAt": user.get("last_login_at"),
            },
        )

    def handle_get_state(self):
        session = get_session(bearer_token(self.headers))
        if not session:
            self.send_json(401, {"ok": False, "message": "登录状态已失效"})
            return
        state_path = STATE_DIR / f"{session['username']}.json"
        state = read_json(state_path, None)
        self.send_json(200, {"ok": True, "state": state})

    def handle_save_state(self):
        session = get_session(bearer_token(self.headers))
        if not session:
            self.send_json(401, {"ok": False, "message": "登录状态已失效"})
            return
        payload = self.read_json_body()
        state = payload.get("state")
        if not isinstance(state, dict):
            self.send_json(400, {"ok": False, "message": "state 必须是对象"})
            return
        state_path = STATE_DIR / f"{session['username']}.json"
        write_json(state_path, state)
        self.send_json(200, {"ok": True, "updatedAt": utcnow()})


def main():
    parser = argparse.ArgumentParser(description="Z local account and static server")
    parser.add_argument(
        "port",
        nargs="?",
        type=int,
        default=int(os.getenv("PORT", "8000")),
    )
    args = parser.parse_args()
    server = ThreadingHTTPServer(("0.0.0.0", args.port), ZServerHandler)
    print(f"Z server running at http://127.0.0.1:{args.port}")
    print(f"Account data will be stored in: {DATA_DIR}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
