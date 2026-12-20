import hashlib
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADMIN_PASSWORD = "AdminPass123!"


def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def http_request(base_url, method, path, payload=None, token=None):
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(
        f"{base_url}{path}", data=data, headers=headers, method=method
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(request, timeout=8) as response:
            raw = response.read()
            content_type = response.headers.get("Content-Type", "")
            if "application/json" in content_type:
                body = json.loads(raw.decode("utf-8"))
            else:
                body = raw
            return response.status, dict(response.headers), body
    except urllib.error.HTTPError as error:
        try:
            raw = error.read()
            try:
                body = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                body = raw
            return error.code, dict(error.headers), body
        finally:
            error.close()


class ServerProcess:
    def __init__(
        self,
        data_dir,
        admin_password=ADMIN_PASSWORD,
        use_wsgi=False,
        extra_env=None,
    ):
        self.data_dir = data_dir
        self.use_wsgi = use_wsgi
        self.port = free_port()
        self.base_url = f"http://127.0.0.1:{self.port}"
        self.env = os.environ.copy()
        self.env.update(
            {
                "Z_DATA_DIR": str(data_dir),
                "Z_ADMIN_USERNAME": "admin",
                "Z_ADMIN_PASSWORD": admin_password,
                "PORT": str(self.port),
                "PYTHONUNBUFFERED": "1",
            }
        )
        self.env.update(extra_env or {})
        self.process = None
        self.log_handle = None

    def __enter__(self):
        if self.use_wsgi:
            command = [
                sys.executable,
                "-c",
                (
                    "from wsgiref.simple_server import make_server; "
                    "import os, wsgi; "
                    "make_server('127.0.0.1', int(os.environ['PORT']), "
                    "wsgi.application).serve_forever()"
                ),
            ]
        else:
            command = [
                sys.executable,
                str(ROOT / "server.py"),
                str(self.port),
                "--host",
                "127.0.0.1",
            ]
        self.log_handle = tempfile.TemporaryFile(mode="w+", encoding="utf-8")
        self.process = subprocess.Popen(
            command,
            cwd=str(ROOT),
            env=self.env,
            stdout=self.log_handle,
            stderr=subprocess.STDOUT,
        )
        deadline = time.time() + 10
        while time.time() < deadline:
            if self.process.poll() is not None:
                self.log_handle.seek(0)
                logs = self.log_handle.read()
                raise RuntimeError(f"server exited early\nlogs:\n{logs}")
            try:
                status, _, body = http_request(
                    self.base_url, "GET", "/api/health"
                )
                if status == 200 and body.get("ok"):
                    return self
            except OSError:
                time.sleep(0.1)
        raise RuntimeError("server did not become ready")

    def __exit__(self, exc_type, exc, tb):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=5)
        if self.log_handle:
            self.log_handle.close()
            self.log_handle = None


class FreshDatabaseIntegrationTest(unittest.TestCase):
    def test_account_state_and_admin_workflow(self):
        with tempfile.TemporaryDirectory() as data_dir:
            with ServerProcess(Path(data_dir)) as server:
                status, _, body = http_request(
                    server.base_url, "GET", "/api/health"
                )
                self.assertEqual(status, 200)
                self.assertEqual(body["storage"], "sqlite")

                status, _, body = http_request(
                    server.base_url,
                    "POST",
                    "/api/auth/register",
                    {"name": "Alice", "password": "alice123"},
                )
                self.assertEqual(status, 200)
                self.assertEqual(body["username"], "alice")
                alice_token = body["token"]
                self.assertIn("expiresAt", body)

                status, _, body = http_request(
                    server.base_url,
                    "POST",
                    "/api/auth/register",
                    {"name": "alice", "password": "alice123"},
                )
                self.assertEqual(status, 409)
                self.assertEqual(body["code"], "username_taken")

                status, _, body = http_request(
                    server.base_url,
                    "POST",
                    "/api/auth/login",
                    {"name": "alice", "password": "wrong-password"},
                )
                self.assertEqual(status, 401)

                status, _, body = http_request(
                    server.base_url,
                    "POST",
                    "/api/auth/login",
                    {"name": "alice", "password": "alice123"},
                )
                self.assertEqual(status, 200)
                alice_token = body["token"]

                status, _, body = http_request(
                    server.base_url, "GET", "/api/me", token=alice_token
                )
                self.assertEqual(status, 200)
                self.assertEqual(body["username"], "alice")

                state = {"todos": [{"id": 1, "title": "测试任务"}], "energy": 9}
                status, _, body = http_request(
                    server.base_url,
                    "POST",
                    "/api/state",
                    {"state": state},
                    token=alice_token,
                )
                self.assertEqual(status, 200)
                self.assertEqual(body["version"], 1)

                status, _, body = http_request(
                    server.base_url, "GET", "/api/state", token=alice_token
                )
                self.assertEqual(status, 200)
                self.assertEqual(body["state"], state)

                for _ in range(2):
                    status, _, _ = http_request(
                        server.base_url, "GET", "/z2.html"
                    )
                    self.assertEqual(status, 200)

                status, _, body = http_request(
                    server.base_url,
                    "POST",
                    "/api/admin/login",
                    {"name": "admin", "password": ADMIN_PASSWORD},
                )
                self.assertEqual(status, 200)
                admin_token = body["token"]

                status, _, body = http_request(
                    server.base_url,
                    "GET",
                    "/api/admin/overview",
                    token=admin_token,
                )
                self.assertEqual(status, 200)
                self.assertEqual(body["overview"]["totalUsers"], 1)
                self.assertEqual(body["overview"]["storedStates"], 1)

                status, _, body = http_request(
                    server.base_url,
                    "GET",
                    "/api/admin/traffic?days=14",
                    token=admin_token,
                )
                self.assertEqual(status, 200)
                self.assertEqual(len(body["series"]), 14)
                self.assertGreaterEqual(body["metrics"]["todayPageViews"], 2)
                self.assertEqual(body["metrics"]["todayUniqueVisitors"], 1)

                status, _, body = http_request(
                    server.base_url,
                    "GET",
                    "/api/admin/users?query=ali",
                    token=admin_token,
                )
                self.assertEqual(status, 200)
                self.assertEqual(body["total"], 1)
                alice = body["items"][0]
                self.assertEqual(alice["username"], "alice")
                self.assertGreater(alice["stateBytes"], 0)

                status, _, body = http_request(
                    server.base_url,
                    "GET",
                    f"/api/admin/users/{alice['id']}",
                    token=admin_token,
                )
                self.assertEqual(status, 200)
                self.assertEqual(body["state"], state)

                status, _, body = http_request(
                    server.base_url,
                    "POST",
                    f"/api/admin/users/{alice['id']}/status",
                    {"status": "disabled"},
                    token=admin_token,
                )
                self.assertEqual(status, 200)

                status, _, _ = http_request(
                    server.base_url, "GET", "/api/me", token=alice_token
                )
                self.assertEqual(status, 401)

                status, _, body = http_request(
                    server.base_url,
                    "POST",
                    "/api/auth/login",
                    {"name": "alice", "password": "alice123"},
                )
                self.assertEqual(status, 403)
                self.assertEqual(body["code"], "account_disabled")

                status, _, _ = http_request(
                    server.base_url,
                    "POST",
                    f"/api/admin/users/{alice['id']}/status",
                    {"status": "active"},
                    token=admin_token,
                )
                self.assertEqual(status, 200)

                status, _, _ = http_request(
                    server.base_url,
                    "POST",
                    f"/api/admin/users/{alice['id']}/reset-password",
                    {"password": "newpass456"},
                    token=admin_token,
                )
                self.assertEqual(status, 200)

                status, _, _ = http_request(
                    server.base_url,
                    "POST",
                    "/api/auth/login",
                    {"name": "alice", "password": "alice123"},
                )
                self.assertEqual(status, 401)

                status, _, body = http_request(
                    server.base_url,
                    "POST",
                    "/api/auth/login",
                    {"name": "alice", "password": "newpass456"},
                )
                self.assertEqual(status, 200)
                alice_token = body["token"]

                status, _, _ = http_request(
                    server.base_url,
                    "POST",
                    "/api/admin/change-password",
                    {
                        "currentPassword": ADMIN_PASSWORD,
                        "newPassword": "NewAdminPass456!",
                    },
                    token=admin_token,
                )
                self.assertEqual(status, 200)

                status, _, _ = http_request(
                    server.base_url,
                    "POST",
                    "/api/admin/login",
                    {"name": "admin", "password": ADMIN_PASSWORD},
                )
                self.assertEqual(status, 401)
                status, _, body = http_request(
                    server.base_url,
                    "POST",
                    "/api/admin/login",
                    {"name": "admin", "password": "NewAdminPass456!"},
                )
                self.assertEqual(status, 200)
                admin_token = body["token"]

                status, _, body = http_request(
                    server.base_url,
                    "POST",
                    "/api/auth/register",
                    {"name": "bob", "password": "bobpass123"},
                )
                self.assertEqual(status, 200)
                bob_token = body["token"]
                status, _, body = http_request(
                    server.base_url,
                    "GET",
                    "/api/admin/users?query=bob",
                    token=admin_token,
                )
                bob = body["items"][0]

                status, _, _ = http_request(
                    server.base_url,
                    "POST",
                    f"/api/admin/users/{bob['id']}/delete",
                    {"confirmUsername": "alice"},
                    token=admin_token,
                )
                self.assertEqual(status, 400)
                status, _, _ = http_request(
                    server.base_url,
                    "POST",
                    f"/api/admin/users/{bob['id']}/delete",
                    {"confirmUsername": "bob"},
                    token=admin_token,
                )
                self.assertEqual(status, 200)
                status, _, _ = http_request(
                    server.base_url, "GET", "/api/me", token=bob_token
                )
                self.assertEqual(status, 401)

                status, _, body = http_request(
                    server.base_url,
                    "GET",
                    "/api/admin/audit?limit=50",
                    token=admin_token,
                )
                self.assertEqual(status, 200)
                actions = {item["action"] for item in body["items"]}
                self.assertIn("admin.user.delete", actions)
                self.assertIn("admin.user.reset_password", actions)
                self.assertIn("admin.password.change", actions)

                status, headers, body = http_request(
                    server.base_url, "GET", "/admin.html"
                )
                self.assertEqual(status, 200)
                self.assertIn("Content-Security-Policy", headers)
                self.assertIn(b"Z", body)

                status, headers, body = http_request(
                    server.base_url, "GET", "/clay-culture.html"
                )
                self.assertEqual(status, 200)
                self.assertIn("text/html", headers.get("Content-Type", ""))
                self.assertIn("泥塑文化科普".encode("utf-8"), body)

                status, headers, body = http_request(
                    server.base_url, "GET", "/assets/clay-culture-hero.png"
                )
                self.assertEqual(status, 200)
                self.assertIn("image/png", headers.get("Content-Type", ""))
                self.assertGreater(len(body), 100_000)

                status, headers, body = http_request(
                    server.base_url, "GET", "/mascots.svg"
                )
                self.assertEqual(status, 200)
                self.assertIn("image/svg+xml", headers.get("Content-Type", ""))
                self.assertIn(b"clay-mold", body)
                self.assertNotIn(b"soft-ghost", body)
                self.assertEqual(body.count(b"<symbol id=\"mascot-"), 9)

                for private_path in (
                    "/server.py",
                    "/data/users.json",
                    "/data/z.sqlite3",
                    "/.git/config",
                ):
                    status, _, _ = http_request(
                        server.base_url, "GET", private_path
                    )
                    self.assertEqual(status, 404, private_path)

                for _ in range(10):
                    status, _, _ = http_request(
                        server.base_url,
                        "POST",
                        "/api/auth/login",
                        {"name": "rate-test", "password": "wrong-pass"},
                    )
                    self.assertEqual(status, 401)
                status, _, body = http_request(
                    server.base_url,
                    "POST",
                    "/api/auth/login",
                    {"name": "rate-test", "password": "wrong-pass"},
                )
                self.assertEqual(status, 429)
                self.assertEqual(body["code"], "rate_limited")


class LegacyMigrationIntegrationTest(unittest.TestCase):
    def test_legacy_json_migration_keeps_login_state_and_session(self):
        with tempfile.TemporaryDirectory() as data_dir:
            data_path = Path(data_dir)
            (data_path / "states").mkdir(parents=True)
            salt = "legacy-salt"
            iterations = 120_000
            password = "legacy123"
            password_hash = hashlib.pbkdf2_hmac(
                "sha256",
                password.encode("utf-8"),
                salt.encode("utf-8"),
                iterations,
            ).hex()
            legacy_token = "legacy-token-value"
            legacy_user = {
                "id": "u-legacy1",
                "name": "13800000000",
                "salt": salt,
                "hash": password_hash,
                "created_at": "2026-08-13T00:00:00+00:00",
                "last_login_at": "2026-08-13T01:00:00+00:00",
            }
            (data_path / "users.json").write_text(
                json.dumps({"13800000000": legacy_user}, ensure_ascii=False),
                encoding="utf-8",
            )
            (data_path / "sessions.json").write_text(
                json.dumps(
                    {
                        legacy_token: {
                            "username": "13800000000",
                            "expires_at": time.time() + 3600,
                        }
                    }
                ),
                encoding="utf-8",
            )
            state = {"energy": 88, "todos": [{"title": "旧数据"}]}
            (data_path / "states" / "13800000000.json").write_text(
                json.dumps(state, ensure_ascii=False), encoding="utf-8"
            )

            with ServerProcess(data_path, admin_password="LegacyAdmin123!") as server:
                status, _, body = http_request(
                    server.base_url, "GET", "/api/me", token=legacy_token
                )
                self.assertEqual(status, 200)
                self.assertEqual(body["username"], "13800000000")

                status, _, body = http_request(
                    server.base_url, "GET", "/api/state", token=legacy_token
                )
                self.assertEqual(status, 200)
                self.assertEqual(body["state"], state)

                status, _, body = http_request(
                    server.base_url,
                    "POST",
                    "/api/auth/login",
                    {"name": "13800000000", "password": password},
                )
                self.assertEqual(status, 200)
                self.assertEqual(body["username"], "13800000000")


class WsgiIntegrationTest(unittest.TestCase):
    def test_wsgi_adapter_serves_api_and_admin(self):
        with tempfile.TemporaryDirectory() as data_dir:
            with ServerProcess(Path(data_dir), use_wsgi=True) as server:
                status, _, body = http_request(
                    server.base_url, "GET", "/api/health"
                )
                self.assertEqual(status, 200)
                self.assertEqual(body["storage"], "sqlite")

                status, _, body = http_request(
                    server.base_url,
                    "POST",
                    "/api/auth/register",
                    {"name": "wsgi-user", "password": "wsgipass123"},
                )
                self.assertEqual(status, 200)
                self.assertEqual(body["username"], "wsgi-user")

                status, _, _ = http_request(
                    server.base_url, "GET", "/z2.html"
                )
                self.assertEqual(status, 200)
                status, _, body = http_request(
                    server.base_url,
                    "POST",
                    "/api/admin/login",
                    {"name": "admin", "password": ADMIN_PASSWORD},
                )
                admin_token = body["token"]
                status, _, body = http_request(
                    server.base_url,
                    "GET",
                    "/api/admin/traffic",
                    token=admin_token,
                )
                self.assertEqual(status, 200)
                self.assertGreaterEqual(body["metrics"]["todayPageViews"], 1)

                status, headers, body = http_request(
                    server.base_url, "GET", "/admin.html"
                )
                self.assertEqual(status, 200)
                self.assertIn("Content-Security-Policy", headers)
                self.assertIn(b"admin.js", body)


if __name__ == "__main__":
    unittest.main(verbosity=2)
