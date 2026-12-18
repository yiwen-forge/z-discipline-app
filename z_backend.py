import hashlib
import hmac
import json
import math
import os
import secrets
import sqlite3
import threading
import time
import unicodedata
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("Z_DATA_DIR", str(ROOT / "data")))
DB_PATH = DATA_DIR / "z.sqlite3"
LEGACY_USERS_FILE = DATA_DIR / "users.json"
LEGACY_SESSIONS_FILE = DATA_DIR / "sessions.json"
LEGACY_STATE_DIR = DATA_DIR / "states"
ADMIN_BOOTSTRAP_FILE = DATA_DIR / "admin_bootstrap.txt"

USER_SESSION_TTL_SECONDS = int(os.getenv("Z_SESSION_TTL_DAYS", "30")) * 86400
ADMIN_SESSION_TTL_SECONDS = int(os.getenv("Z_ADMIN_SESSION_TTL_HOURS", "12")) * 3600
USER_PBKDF2_ITERATIONS = 310_000
ADMIN_PBKDF2_ITERATIONS = 390_000
MAX_STATE_BYTES = 1024 * 1024

USER_LOGIN_WINDOW_SECONDS = 600
USER_LOGIN_MAX_FAILURES = 10
USER_LOGIN_BLOCK_SECONDS = 300
ADMIN_LOGIN_WINDOW_SECONDS = 900
ADMIN_LOGIN_MAX_FAILURES = 5
ADMIN_LOGIN_BLOCK_SECONDS = 900
TRACKABLE_PAGE_PATHS = {"/", "/index.html", "/z2.html"}
TRAFFIC_UTC_OFFSET_MINUTES = int(os.getenv("Z_STATS_OFFSET_MINUTES", "480"))

_INIT_LOCK = threading.Lock()
_INITIALIZED = False


class ApiError(Exception):
    def __init__(self, status, message, code=None):
        super().__init__(message)
        self.status = status
        self.message = message
        self.code = code


SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    password_salt TEXT NOT NULL,
    password_iterations INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'disabled')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    last_login_at TEXT,
    last_seen_at TEXT,
    last_ip TEXT
);
CREATE INDEX IF NOT EXISTS idx_users_created_at ON users(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_users_status ON users(status);

CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    expires_at INTEGER NOT NULL,
    ip TEXT,
    user_agent TEXT
);
CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_sessions_expires_at ON sessions(expires_at);

CREATE TABLE IF NOT EXISTS user_states (
    user_id TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    state_json TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    version INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS admin_users (
    id TEXT PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    password_salt TEXT NOT NULL,
    password_iterations INTEGER NOT NULL,
    must_change_password INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    last_login_at TEXT
);

CREATE TABLE IF NOT EXISTS admin_sessions (
    token_hash TEXT PRIMARY KEY,
    admin_id TEXT NOT NULL REFERENCES admin_users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    expires_at INTEGER NOT NULL,
    ip TEXT,
    user_agent TEXT
);
CREATE INDEX IF NOT EXISTS idx_admin_sessions_admin_id ON admin_sessions(admin_id);
CREATE INDEX IF NOT EXISTS idx_admin_sessions_expires_at ON admin_sessions(expires_at);

CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    actor_type TEXT NOT NULL,
    actor_id TEXT,
    action TEXT NOT NULL,
    target_type TEXT,
    target_id TEXT,
    detail_json TEXT,
    ip TEXT,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_audit_logs_created_at ON audit_logs(created_at DESC);

CREATE TABLE IF NOT EXISTS login_attempts (
    scope TEXT NOT NULL,
    key TEXT NOT NULL,
    failures INTEGER NOT NULL DEFAULT 0,
    window_started_at INTEGER NOT NULL,
    blocked_until INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (scope, key)
);

CREATE TABLE IF NOT EXISTS traffic_daily (
    day TEXT PRIMARY KEY,
    page_views INTEGER NOT NULL DEFAULT 0,
    unique_visitors INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS traffic_visitors (
    day TEXT NOT NULL,
    visitor_hash TEXT NOT NULL,
    PRIMARY KEY (day, visitor_hash)
);
"""


def utcnow():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def iso_from_epoch(epoch):
    return datetime.fromtimestamp(epoch, timezone.utc).isoformat(timespec="seconds")


def _statistics_timezone():
    return timezone(timedelta(minutes=TRAFFIC_UTC_OFFSET_MINUTES))


def _statistics_today():
    return datetime.now(_statistics_timezone()).date()


def normalize_username(name):
    return unicodedata.normalize("NFKC", str(name or "")).strip().lower()


def validate_username(name):
    normalized = normalize_username(name)
    if not 2 <= len(normalized) <= 30:
        raise ApiError(400, "账号长度需为 2-30 个字符", "invalid_username")
    if any(ord(char) < 32 or char in "/\\" for char in normalized):
        raise ApiError(400, "账号包含不支持的字符", "invalid_username")
    return normalized


def validate_password(password, minimum=6, maximum=80):
    value = str(password or "")
    if not minimum <= len(value) <= maximum:
        raise ApiError(
            400,
            f"密码长度需为 {minimum}-{maximum} 位",
            "invalid_password",
        )
    return value


def hash_password(password, salt, iterations):
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        int(iterations),
    ).hex()


def verify_password(password, salt, expected_hash, iterations):
    actual = hash_password(password, salt or "", iterations or USER_PBKDF2_ITERATIONS)
    return hmac.compare_digest(actual, str(expected_hash or ""))


def token_digest(token):
    return hashlib.sha256(str(token).encode("utf-8")).hexdigest()


def escape_like(value):
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


@contextmanager
def database():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=10000")
    try:
        yield conn
    finally:
        conn.close()


def _read_legacy_json(path, default):
    try:
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return default


def _set_meta(conn, key, value):
    conn.execute(
        "INSERT INTO meta(key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (key, str(value)),
    )


def _get_meta(conn, key):
    row = conn.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
    return row["value"] if row else None


def _audit(conn, actor_type, actor_id, action, target_type=None, target_id=None, detail=None, ip=None):
    conn.execute(
        "INSERT INTO audit_logs(actor_type, actor_id, action, target_type, target_id, detail_json, ip, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            actor_type,
            actor_id,
            action,
            target_type,
            target_id,
            json.dumps(detail or {}, ensure_ascii=False),
            ip,
            utcnow(),
        ),
    )


def _migrate_legacy_json(conn):
    if _get_meta(conn, "legacy_json_imported") == "1":
        return

    legacy_users = _read_legacy_json(LEGACY_USERS_FILE, {})
    if isinstance(legacy_users, dict):
        for raw_name, record in legacy_users.items():
            if not isinstance(record, dict):
                continue
            username = normalize_username(record.get("name") or raw_name)
            if not username:
                continue
            created_at = record.get("created_at") or utcnow()
            conn.execute(
                "INSERT OR IGNORE INTO users("
                "id, username, password_hash, password_salt, password_iterations, status, "
                "created_at, updated_at, last_login_at, last_seen_at, last_ip"
                ") VALUES (?, ?, ?, ?, ?, 'active', ?, ?, ?, ?, NULL)",
                (
                    record.get("id") or f"u-{secrets.token_hex(8)}",
                    username,
                    str(record.get("hash") or ""),
                    str(record.get("salt") or ""),
                    int(record.get("iterations") or 120_000),
                    created_at,
                    record.get("last_login_at") or created_at,
                    record.get("last_login_at"),
                    record.get("last_login_at"),
                ),
            )

    if LEGACY_STATE_DIR.is_dir():
        for state_file in LEGACY_STATE_DIR.glob("*.json"):
            username = normalize_username(state_file.stem)
            user_row = conn.execute(
                "SELECT id FROM users WHERE username=?", (username,)
            ).fetchone()
            if not user_row:
                continue
            try:
                state_text = state_file.read_text(encoding="utf-8")
                json.loads(state_text)
            except (OSError, UnicodeDecodeError, json.JSONDecodeError):
                continue
            updated_at = datetime.fromtimestamp(
                state_file.stat().st_mtime, timezone.utc
            ).isoformat(timespec="seconds")
            conn.execute(
                "INSERT OR IGNORE INTO user_states(user_id, state_json, updated_at, version) "
                "VALUES (?, ?, ?, 1)",
                (user_row["id"], state_text, updated_at),
            )

    legacy_sessions = _read_legacy_json(LEGACY_SESSIONS_FILE, {})
    if isinstance(legacy_sessions, dict):
        now_epoch = time.time()
        for raw_token, record in legacy_sessions.items():
            if not isinstance(record, dict):
                continue
            expires_at = int(float(record.get("expires_at") or 0))
            if expires_at <= now_epoch:
                continue
            username = normalize_username(record.get("username"))
            user_row = conn.execute(
                "SELECT id FROM users WHERE username=?", (username,)
            ).fetchone()
            if not user_row:
                continue
            conn.execute(
                "INSERT OR IGNORE INTO sessions("
                "token_hash, user_id, created_at, expires_at, ip, user_agent"
                ") VALUES (?, ?, ?, ?, NULL, 'legacy-json-import')",
                (token_digest(raw_token), user_row["id"], utcnow(), expires_at),
            )

    _set_meta(conn, "legacy_json_imported", "1")


def _password_record(password, iterations):
    salt = secrets.token_hex(16)
    return salt, hash_password(password, salt, iterations)


def _bootstrap_admin(conn):
    existing = conn.execute("SELECT COUNT(*) AS count FROM admin_users").fetchone()
    if existing["count"]:
        return

    username = normalize_username(os.getenv("Z_ADMIN_USERNAME", "admin"))
    if not 2 <= len(username) <= 30:
        raise RuntimeError("Z_ADMIN_USERNAME 长度需为 2-30 个字符")

    configured_password = os.getenv("Z_ADMIN_PASSWORD")
    generated = not bool(configured_password)
    password = configured_password or secrets.token_urlsafe(18)
    if len(password) < 10:
        raise RuntimeError("Z_ADMIN_PASSWORD 至少需要 10 位")

    salt, password_hash = _password_record(password, ADMIN_PBKDF2_ITERATIONS)
    now = utcnow()
    conn.execute(
        "INSERT INTO admin_users("
        "id, username, password_hash, password_salt, password_iterations, "
        "must_change_password, created_at, last_login_at"
        ") VALUES (?, ?, ?, ?, ?, ?, ?, NULL)",
        (
            f"a-{secrets.token_hex(8)}",
            username,
            password_hash,
            salt,
            ADMIN_PBKDF2_ITERATIONS,
            1 if generated else 0,
            now,
        ),
    )

    if generated:
        ADMIN_BOOTSTRAP_FILE.parent.mkdir(parents=True, exist_ok=True)
        ADMIN_BOOTSTRAP_FILE.write_text(
            "\n".join(
                [
                    "Z 管理员后台初始账号",
                    "后台地址: /admin.html",
                    f"用户名: {username}",
                    f"初始密码: {password}",
                    "首次登录后请立即修改密码。",
                    "",
                ]
            ),
            encoding="utf-8",
        )
        try:
            ADMIN_BOOTSTRAP_FILE.chmod(0o600)
        except OSError:
            pass
        print(f"Admin bootstrap account created: {username}")
        print(f"Admin bootstrap password: {password}")
        print(f"Saved to: {ADMIN_BOOTSTRAP_FILE}")
    else:
        print(f"Admin account created from environment: {username}")


def initialize():
    global _INITIALIZED
    if _INITIALIZED:
        return
    with _INIT_LOCK:
        if _INITIALIZED:
            return
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with database() as conn:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.executescript(SCHEMA)
            _migrate_legacy_json(conn)
            _bootstrap_admin(conn)
            cutoff_day = (_statistics_today() - timedelta(days=45)).isoformat()
            conn.execute(
                "DELETE FROM traffic_visitors WHERE day < ?", (cutoff_day,)
            )
            conn.commit()
        _INITIALIZED = True


def _rate_policy(scope):
    if scope == "admin":
        return (
            ADMIN_LOGIN_WINDOW_SECONDS,
            ADMIN_LOGIN_MAX_FAILURES,
            ADMIN_LOGIN_BLOCK_SECONDS,
        )
    return (
        USER_LOGIN_WINDOW_SECONDS,
        USER_LOGIN_MAX_FAILURES,
        USER_LOGIN_BLOCK_SECONDS,
    )


def _check_login_allowed(conn, scope, key):
    now = int(time.time())
    row = conn.execute(
        "SELECT failures, window_started_at, blocked_until "
        "FROM login_attempts WHERE scope=? AND key=?",
        (scope, key),
    ).fetchone()
    if not row:
        return
    if row["blocked_until"] > now:
        retry_after = max(1, math.ceil(row["blocked_until"] - now))
        raise ApiError(
            429,
            f"尝试次数过多，请在 {retry_after} 秒后重试",
            "rate_limited",
        )
    window, _, _ = _rate_policy(scope)
    if row["window_started_at"] + window <= now:
        conn.execute(
            "DELETE FROM login_attempts WHERE scope=? AND key=?", (scope, key)
        )


def _record_login_failure(conn, scope, key):
    now = int(time.time())
    window, max_failures, block_seconds = _rate_policy(scope)
    row = conn.execute(
        "SELECT failures, window_started_at FROM login_attempts WHERE scope=? AND key=?",
        (scope, key),
    ).fetchone()
    if not row or row["window_started_at"] + window <= now:
        failures = 1
        window_started = now
    else:
        failures = row["failures"] + 1
        window_started = row["window_started_at"]
    blocked_until = now + block_seconds if failures >= max_failures else 0
    conn.execute(
        "INSERT INTO login_attempts(scope, key, failures, window_started_at, blocked_until) "
        "VALUES (?, ?, ?, ?, ?) "
        "ON CONFLICT(scope, key) DO UPDATE SET "
        "failures=excluded.failures, window_started_at=excluded.window_started_at, "
        "blocked_until=excluded.blocked_until",
        (scope, key, failures, window_started, blocked_until),
    )


def _clear_login_failures(conn, scope, key):
    conn.execute("DELETE FROM login_attempts WHERE scope=? AND key=?", (scope, key))


def _login_key(ip_address, username):
    return ip_address or f"user:{username or 'unknown'}"


def _create_user_session(conn, user_id, request_meta):
    conn.execute("DELETE FROM sessions WHERE expires_at <= ?", (int(time.time()),))
    token = secrets.token_urlsafe(32)
    expires_epoch = int(time.time()) + USER_SESSION_TTL_SECONDS
    conn.execute(
        "INSERT INTO sessions(token_hash, user_id, created_at, expires_at, ip, user_agent) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (
            token_digest(token),
            user_id,
            utcnow(),
            expires_epoch,
            request_meta.get("ip"),
            request_meta.get("user_agent"),
        ),
    )
    return token, iso_from_epoch(expires_epoch)


def _create_admin_session(conn, admin_id, request_meta):
    conn.execute("DELETE FROM admin_sessions WHERE expires_at <= ?", (int(time.time()),))
    token = secrets.token_urlsafe(32)
    expires_epoch = int(time.time()) + ADMIN_SESSION_TTL_SECONDS
    conn.execute(
        "INSERT INTO admin_sessions(token_hash, admin_id, created_at, expires_at, ip, user_agent) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (
            token_digest(token),
            admin_id,
            utcnow(),
            expires_epoch,
            request_meta.get("ip"),
            request_meta.get("user_agent"),
        ),
    )
    return token, iso_from_epoch(expires_epoch)


def _public_user(row):
    return {
        "id": row["id"],
        "username": row["username"],
        "status": row["status"],
        "createdAt": row["created_at"],
        "lastLoginAt": row["last_login_at"],
        "lastSeenAt": row["last_seen_at"],
    }


def register_user(name, password, request_meta):
    username = validate_username(name)
    password = validate_password(password)
    salt, password_hash = _password_record(password, USER_PBKDF2_ITERATIONS)
    now = utcnow()
    user_id = f"u-{secrets.token_hex(8)}"

    with database() as conn:
        existing = conn.execute(
            "SELECT 1 FROM users WHERE username=?", (username,)
        ).fetchone()
        if existing:
            raise ApiError(409, "该账号已注册", "username_taken")
        try:
            conn.execute(
                "INSERT INTO users("
                "id, username, password_hash, password_salt, password_iterations, "
                "status, created_at, updated_at, last_login_at, last_seen_at, last_ip"
                ") VALUES (?, ?, ?, ?, ?, 'active', ?, ?, ?, ?, ?)",
                (
                    user_id,
                    username,
                    password_hash,
                    salt,
                    USER_PBKDF2_ITERATIONS,
                    now,
                    now,
                    now,
                    now,
                    request_meta.get("ip"),
                ),
            )
        except sqlite3.IntegrityError as error:
            raise ApiError(409, "该账号已注册", "username_taken") from error
        token, expires_at = _create_user_session(conn, user_id, request_meta)
        _audit(
            conn,
            "user",
            user_id,
            "user.register",
            "user",
            user_id,
            {"username": username},
            request_meta.get("ip"),
        )
        conn.commit()

    return {"ok": True, "username": username, "token": token, "expiresAt": expires_at}


def login_user(name, password, request_meta):
    username = normalize_username(name)
    password = str(password or "")
    rate_key = _login_key(request_meta.get("ip"), username)

    with database() as conn:
        _check_login_allowed(conn, "user", rate_key)
        user_row = conn.execute(
            "SELECT * FROM users WHERE username=?", (username,)
        ).fetchone()

        valid = False
        if user_row:
            valid = verify_password(
                password,
                user_row["password_salt"],
                user_row["password_hash"],
                user_row["password_iterations"],
            )
        else:
            hash_password(password, "", USER_PBKDF2_ITERATIONS)

        if not user_row or not valid:
            _record_login_failure(conn, "user", rate_key)
            conn.commit()
            raise ApiError(401, "账号或密码不正确", "invalid_credentials")

        if user_row["status"] != "active":
            conn.commit()
            raise ApiError(403, "账号已停用，请联系管理员", "account_disabled")

        now = utcnow()
        password_salt = user_row["password_salt"]
        password_hash = user_row["password_hash"]
        iterations = user_row["password_iterations"]
        if iterations < USER_PBKDF2_ITERATIONS:
            password_salt, password_hash = _password_record(
                password, USER_PBKDF2_ITERATIONS
            )
            iterations = USER_PBKDF2_ITERATIONS

        conn.execute(
            "UPDATE users SET password_hash=?, password_salt=?, password_iterations=?, "
            "last_login_at=?, last_seen_at=?, last_ip=?, updated_at=? WHERE id=?",
            (
                password_hash,
                password_salt,
                iterations,
                now,
                now,
                request_meta.get("ip"),
                now,
                user_row["id"],
            ),
        )
        _clear_login_failures(conn, "user", rate_key)
        token, expires_at = _create_user_session(conn, user_row["id"], request_meta)
        conn.commit()

    return {
        "ok": True,
        "username": user_row["username"],
        "token": token,
        "expiresAt": expires_at,
    }


def logout_user(token):
    if token:
        with database() as conn:
            conn.execute("DELETE FROM sessions WHERE token_hash=?", (token_digest(token),))
            conn.commit()
    return {"ok": True}


def require_user(token):
    if not token:
        raise ApiError(401, "登录状态已失效", "unauthorized")
    now_epoch = time.time()
    with database() as conn:
        row = conn.execute(
            "SELECT s.token_hash, s.expires_at, u.* "
            "FROM sessions s JOIN users u ON u.id=s.user_id "
            "WHERE s.token_hash=?",
            (token_digest(token),),
        ).fetchone()
        if not row or row["expires_at"] <= now_epoch:
            if row:
                conn.execute(
                    "DELETE FROM sessions WHERE token_hash=?", (row["token_hash"],)
                )
                conn.commit()
            raise ApiError(401, "登录状态已失效", "unauthorized")
        if row["status"] != "active":
            conn.execute(
                "DELETE FROM sessions WHERE token_hash=?", (row["token_hash"],)
            )
            conn.commit()
            raise ApiError(401, "账号已停用，请联系管理员", "account_disabled")

        last_seen = row["last_seen_at"]
        refresh_before = (
            datetime.now(timezone.utc) - timedelta(minutes=5)
        ).isoformat(timespec="seconds")
        if not last_seen or last_seen < refresh_before:
            conn.execute(
                "UPDATE users SET last_seen_at=? WHERE id=?", (utcnow(), row["id"])
            )
            conn.commit()
        return {
            "id": row["id"],
            "username": row["username"],
            "status": row["status"],
            "created_at": row["created_at"],
            "last_login_at": row["last_login_at"],
            "last_seen_at": row["last_seen_at"],
        }


def get_user_profile(token):
    user = require_user(token)
    return {
        "ok": True,
        "username": user["username"],
        "createdAt": user["created_at"],
        "lastLoginAt": user["last_login_at"],
    }


def get_user_state(token):
    user = require_user(token)
    with database() as conn:
        row = conn.execute(
            "SELECT state_json, updated_at, version FROM user_states WHERE user_id=?",
            (user["id"],),
        ).fetchone()
    if not row:
        return {"ok": True, "state": None, "updatedAt": None, "version": 0}
    try:
        state = json.loads(row["state_json"])
    except json.JSONDecodeError:
        state = None
    return {
        "ok": True,
        "state": state,
        "updatedAt": row["updated_at"],
        "version": row["version"],
    }


def save_user_state(token, state):
    user = require_user(token)
    if not isinstance(state, dict):
        raise ApiError(400, "state 必须是对象", "invalid_state")
    try:
        state_json = json.dumps(state, ensure_ascii=False, separators=(",", ":"))
    except (TypeError, ValueError) as error:
        raise ApiError(400, "state 包含无法保存的数据", "invalid_state") from error
    if len(state_json.encode("utf-8")) > MAX_STATE_BYTES:
        raise ApiError(413, "state 数据过大，最大 1 MB", "state_too_large")
    now = utcnow()
    with database() as conn:
        conn.execute(
            "INSERT INTO user_states(user_id, state_json, updated_at, version) "
            "VALUES (?, ?, ?, 1) "
            "ON CONFLICT(user_id) DO UPDATE SET "
            "state_json=excluded.state_json, updated_at=excluded.updated_at, "
            "version=user_states.version + 1",
            (user["id"], state_json, now),
        )
        row = conn.execute(
            "SELECT version FROM user_states WHERE user_id=?", (user["id"],)
        ).fetchone()
        conn.commit()
    return {"ok": True, "updatedAt": now, "version": row["version"]}


def _public_admin(row):
    return {
        "id": row["id"],
        "username": row["username"],
        "mustChangePassword": bool(row["must_change_password"]),
        "createdAt": row["created_at"],
        "lastLoginAt": row["last_login_at"],
    }


def admin_login(name, password, request_meta):
    username = normalize_username(name)
    password = str(password or "")
    rate_key = _login_key(request_meta.get("ip"), username)

    with database() as conn:
        _check_login_allowed(conn, "admin", rate_key)
        row = conn.execute(
            "SELECT * FROM admin_users WHERE username=?", (username,)
        ).fetchone()
        valid = False
        if row:
            valid = verify_password(
                password,
                row["password_salt"],
                row["password_hash"],
                row["password_iterations"],
            )
        else:
            hash_password(password, "", ADMIN_PBKDF2_ITERATIONS)

        if not row or not valid:
            _record_login_failure(conn, "admin", rate_key)
            conn.commit()
            raise ApiError(401, "管理员账号或密码不正确", "invalid_credentials")

        now = utcnow()
        conn.execute(
            "UPDATE admin_users SET last_login_at=? WHERE id=?", (now, row["id"])
        )
        _clear_login_failures(conn, "admin", rate_key)
        token, expires_at = _create_admin_session(conn, row["id"], request_meta)
        _audit(
            conn,
            "admin",
            row["id"],
            "admin.login",
            "admin",
            row["id"],
            {"username": row["username"]},
            request_meta.get("ip"),
        )
        conn.commit()

    return {
        "ok": True,
        "username": row["username"],
        "token": token,
        "expiresAt": expires_at,
        "mustChangePassword": bool(row["must_change_password"]),
    }


def require_admin(token):
    if not token:
        raise ApiError(401, "管理员登录状态已失效", "unauthorized")
    now_epoch = time.time()
    with database() as conn:
        row = conn.execute(
            "SELECT s.token_hash, s.expires_at, a.* "
            "FROM admin_sessions s JOIN admin_users a ON a.id=s.admin_id "
            "WHERE s.token_hash=?",
            (token_digest(token),),
        ).fetchone()
        if not row or row["expires_at"] <= now_epoch:
            if row:
                conn.execute(
                    "DELETE FROM admin_sessions WHERE token_hash=?",
                    (row["token_hash"],),
                )
                conn.commit()
            raise ApiError(401, "管理员登录状态已失效", "unauthorized")
        return {
            "id": row["id"],
            "username": row["username"],
            "must_change_password": row["must_change_password"],
            "created_at": row["created_at"],
            "last_login_at": row["last_login_at"],
            "session_hash": row["token_hash"],
        }


def admin_logout(token):
    if token:
        with database() as conn:
            conn.execute(
                "DELETE FROM admin_sessions WHERE token_hash=?",
                (token_digest(token),),
            )
            conn.commit()
    return {"ok": True}


def admin_profile(token):
    admin = require_admin(token)
    return {
        "ok": True,
        "admin": {
            "id": admin["id"],
            "username": admin["username"],
            "mustChangePassword": bool(admin["must_change_password"]),
            "createdAt": admin["created_at"],
            "lastLoginAt": admin["last_login_at"],
        },
    }


def record_page_view(path, request_meta):
    normalized = "/" if path in ("", "/") else str(path or "")
    if normalized not in TRACKABLE_PAGE_PATHS:
        return
    day = _statistics_today().isoformat()
    visitor_material = "|".join(
        [
            day,
            str(request_meta.get("ip") or ""),
            str(request_meta.get("user_agent") or ""),
        ]
    )
    visitor_hash = hashlib.sha256(visitor_material.encode("utf-8")).hexdigest()

    with database() as conn:
        conn.execute(
            "INSERT INTO traffic_daily(day, page_views, unique_visitors) "
            "VALUES (?, 1, 0) "
            "ON CONFLICT(day) DO UPDATE SET "
            "page_views=traffic_daily.page_views + 1",
            (day,),
        )
        inserted = conn.execute(
            "INSERT OR IGNORE INTO traffic_visitors(day, visitor_hash) VALUES (?, ?)",
            (day, visitor_hash),
        )
        if inserted.rowcount:
            conn.execute(
                "UPDATE traffic_daily SET unique_visitors=unique_visitors + 1 "
                "WHERE day=?",
                (day,),
            )
        conn.commit()


def admin_traffic(token, days=14):
    require_admin(token)
    try:
        days = int(days)
    except (TypeError, ValueError) as error:
        raise ApiError(400, "days 参数不正确", "invalid_days") from error
    days = min(30, max(7, days))
    today = _statistics_today()
    start_day = today - timedelta(days=days - 1)

    with database() as conn:
        rows = conn.execute(
            "SELECT day, page_views, unique_visitors FROM traffic_daily "
            "WHERE day >= ? AND day <= ? ORDER BY day ASC",
            (start_day.isoformat(), today.isoformat()),
        ).fetchall()
    by_day = {row["day"]: row for row in rows}
    series = []

    for index in range(days):
        day = start_day + timedelta(days=index)
        real_row = by_day.get(day.isoformat())
        page_views = int(real_row["page_views"]) if real_row else 0
        unique_visitors = int(real_row["unique_visitors"]) if real_row else 0
        series.append(
            {
                "date": day.isoformat(),
                "label": day.strftime("%m/%d"),
                "pageViews": page_views,
                "uniqueVisitors": unique_visitors,
            }
        )

    today_point = series[-1]
    week = series[-7:]
    return {
        "ok": True,
        "notice": "当前图表仅统计用户端真实页面访问，不包含后台与静态资源请求。",
        "metrics": {
            "todayPageViews": today_point["pageViews"],
            "todayUniqueVisitors": today_point["uniqueVisitors"],
            "weekPageViews": sum(point["pageViews"] for point in week),
            "weekUniqueVisitors": sum(
                point["uniqueVisitors"] for point in week
            ),
        },
        "series": series,
    }


def admin_overview(token):
    require_admin(token)
    now = datetime.now(timezone.utc)
    seven_days_ago = (now - timedelta(days=7)).isoformat(timespec="seconds")
    one_day_ago = (now - timedelta(days=1)).isoformat(timespec="seconds")
    now_epoch = int(time.time())
    with database() as conn:
        user_stats = conn.execute(
            "SELECT "
            "COUNT(*) AS total_users, "
            "SUM(CASE WHEN status='active' THEN 1 ELSE 0 END) AS active_users, "
            "SUM(CASE WHEN status='disabled' THEN 1 ELSE 0 END) AS disabled_users, "
            "SUM(CASE WHEN created_at >= ? THEN 1 ELSE 0 END) AS new_users_7d "
            "FROM users",
            (seven_days_ago,),
        ).fetchone()
        state_stats = conn.execute(
            "SELECT COUNT(*) AS stored_states, "
            "COALESCE(SUM(LENGTH(CAST(state_json AS BLOB))), 0) AS total_state_bytes, "
            "SUM(CASE WHEN updated_at >= ? THEN 1 ELSE 0 END) AS updated_24h "
            "FROM user_states",
            (one_day_ago,),
        ).fetchone()
        active_sessions = conn.execute(
            "SELECT COUNT(*) AS count FROM sessions WHERE expires_at > ?",
            (now_epoch,),
        ).fetchone()["count"]
        admin_count = conn.execute(
            "SELECT COUNT(*) AS count FROM admin_users"
        ).fetchone()["count"]
    return {
        "ok": True,
        "overview": {
            "totalUsers": user_stats["total_users"],
            "activeUsers": user_stats["active_users"] or 0,
            "disabledUsers": user_stats["disabled_users"] or 0,
            "newUsers7d": user_stats["new_users_7d"] or 0,
            "storedStates": state_stats["stored_states"],
            "totalStateBytes": state_stats["total_state_bytes"] or 0,
            "statesUpdated24h": state_stats["updated_24h"] or 0,
            "activeSessions": active_sessions,
            "adminCount": admin_count,
            "generatedAt": utcnow(),
        },
    }


def admin_list_users(token, query="", status_filter="", page=1, page_size=20):
    require_admin(token)
    try:
        page = max(1, int(page))
        page_size = min(100, max(1, int(page_size)))
    except (TypeError, ValueError) as error:
        raise ApiError(400, "分页参数不正确", "invalid_pagination") from error

    where = []
    params = []
    if status_filter in ("active", "disabled"):
        where.append("u.status = ?")
        params.append(status_filter)
    clean_query = normalize_username(query)
    if clean_query:
        where.append("u.username LIKE ? ESCAPE '\\'")
        params.append(f"%{escape_like(clean_query)}%")
    where_sql = f"WHERE {' AND '.join(where)}" if where else ""
    offset = (page - 1) * page_size
    now_epoch = int(time.time())

    with database() as conn:
        total = conn.execute(
            f"SELECT COUNT(*) AS count FROM users u {where_sql}", params
        ).fetchone()["count"]
        rows = conn.execute(
            "SELECT u.id, u.username, u.status, u.created_at, u.updated_at, "
            "u.last_login_at, u.last_seen_at, u.last_ip, "
            "s.updated_at AS state_updated_at, "
            "CASE WHEN s.state_json IS NULL THEN 0 "
            "ELSE LENGTH(CAST(s.state_json AS BLOB)) END AS state_bytes, "
            "(SELECT COUNT(*) FROM sessions se "
            " WHERE se.user_id=u.id AND se.expires_at > ?) AS active_sessions "
            "FROM users u LEFT JOIN user_states s ON s.user_id=u.id "
            f"{where_sql} ORDER BY u.created_at DESC, u.username ASC LIMIT ? OFFSET ?",
            [now_epoch, *params, page_size, offset],
        ).fetchall()

    items = [
        {
            "id": row["id"],
            "username": row["username"],
            "status": row["status"],
            "createdAt": row["created_at"],
            "updatedAt": row["updated_at"],
            "lastLoginAt": row["last_login_at"],
            "lastSeenAt": row["last_seen_at"],
            "lastIp": row["last_ip"],
            "stateUpdatedAt": row["state_updated_at"],
            "stateBytes": row["state_bytes"],
            "activeSessions": row["active_sessions"],
        }
        for row in rows
    ]
    return {
        "ok": True,
        "items": items,
        "total": total,
        "page": page,
        "pageSize": page_size,
        "totalPages": max(1, math.ceil(total / page_size)),
    }


def admin_get_user(token, user_id):
    require_admin(token)
    with database() as conn:
        row = conn.execute(
            "SELECT u.id, u.username, u.status, u.created_at, u.updated_at, "
            "u.last_login_at, u.last_seen_at, u.last_ip, "
            "s.state_json, s.updated_at AS state_updated_at, s.version AS state_version "
            "FROM users u LEFT JOIN user_states s ON s.user_id=u.id WHERE u.id=?",
            (user_id,),
        ).fetchone()
        if not row:
            raise ApiError(404, "用户不存在", "user_not_found")
        sessions = conn.execute(
            "SELECT created_at, expires_at, ip, user_agent FROM sessions "
            "WHERE user_id=? AND expires_at > ? ORDER BY created_at DESC LIMIT 10",
            (user_id, int(time.time())),
        ).fetchall()
    state = None
    if row["state_json"]:
        try:
            state = json.loads(row["state_json"])
        except json.JSONDecodeError:
            state = None
    return {
        "ok": True,
        "user": {
            "id": row["id"],
            "username": row["username"],
            "status": row["status"],
            "createdAt": row["created_at"],
            "updatedAt": row["updated_at"],
            "lastLoginAt": row["last_login_at"],
            "lastSeenAt": row["last_seen_at"],
            "lastIp": row["last_ip"],
            "stateUpdatedAt": row["state_updated_at"],
            "stateVersion": row["state_version"] or 0,
            "stateBytes": len(row["state_json"].encode("utf-8"))
            if row["state_json"]
            else 0,
            "sessions": [
                {
                    "createdAt": session["created_at"],
                    "expiresAt": iso_from_epoch(session["expires_at"]),
                    "ip": session["ip"],
                    "userAgent": session["user_agent"],
                }
                for session in sessions
            ],
        },
        "state": state,
    }


def admin_set_user_status(token, user_id, status, request_meta):
    admin = require_admin(token)
    if status not in ("active", "disabled"):
        raise ApiError(400, "用户状态只能是 active 或 disabled", "invalid_status")
    with database() as conn:
        row = conn.execute(
            "SELECT id, username, status FROM users WHERE id=?", (user_id,)
        ).fetchone()
        if not row:
            raise ApiError(404, "用户不存在", "user_not_found")
        now = utcnow()
        conn.execute(
            "UPDATE users SET status=?, updated_at=? WHERE id=?",
            (status, now, user_id),
        )
        if status == "disabled":
            conn.execute("DELETE FROM sessions WHERE user_id=?", (user_id,))
        _audit(
            conn,
            "admin",
            admin["id"],
            "admin.user.status",
            "user",
            user_id,
            {"username": row["username"], "from": row["status"], "to": status},
            request_meta.get("ip"),
        )
        conn.commit()
    return {
        "ok": True,
        "user": {"id": user_id, "username": row["username"], "status": status},
    }


def admin_reset_user_password(token, user_id, new_password, request_meta):
    admin = require_admin(token)
    password = validate_password(new_password)
    salt, password_hash = _password_record(password, USER_PBKDF2_ITERATIONS)
    with database() as conn:
        row = conn.execute(
            "SELECT id, username FROM users WHERE id=?", (user_id,)
        ).fetchone()
        if not row:
            raise ApiError(404, "用户不存在", "user_not_found")
        now = utcnow()
        conn.execute(
            "UPDATE users SET password_hash=?, password_salt=?, password_iterations=?, "
            "updated_at=? WHERE id=?",
            (password_hash, salt, USER_PBKDF2_ITERATIONS, now, user_id),
        )
        conn.execute("DELETE FROM sessions WHERE user_id=?", (user_id,))
        _audit(
            conn,
            "admin",
            admin["id"],
            "admin.user.reset_password",
            "user",
            user_id,
            {"username": row["username"]},
            request_meta.get("ip"),
        )
        conn.commit()
    return {"ok": True, "message": "密码已重置，原有登录会话已全部失效"}


def admin_delete_user(token, user_id, confirm_username, request_meta):
    admin = require_admin(token)
    with database() as conn:
        row = conn.execute(
            "SELECT id, username FROM users WHERE id=?", (user_id,)
        ).fetchone()
        if not row:
            raise ApiError(404, "用户不存在", "user_not_found")
        if normalize_username(confirm_username) != row["username"]:
            raise ApiError(400, "确认账号不匹配", "confirmation_mismatch")
        _audit(
            conn,
            "admin",
            admin["id"],
            "admin.user.delete",
            "user",
            user_id,
            {"username": row["username"]},
            request_meta.get("ip"),
        )
        conn.execute("DELETE FROM users WHERE id=?", (user_id,))
        conn.commit()
    return {"ok": True, "message": "用户已删除"}


def admin_change_password(token, current_password, new_password, request_meta):
    admin = require_admin(token)
    new_password = validate_password(new_password, minimum=10, maximum=80)
    with database() as conn:
        row = conn.execute(
            "SELECT * FROM admin_users WHERE id=?", (admin["id"],)
        ).fetchone()
        if not row or not verify_password(
            str(current_password or ""),
            row["password_salt"],
            row["password_hash"],
            row["password_iterations"],
        ):
            raise ApiError(400, "当前密码不正确", "invalid_current_password")
        salt, password_hash = _password_record(new_password, ADMIN_PBKDF2_ITERATIONS)
        conn.execute(
            "UPDATE admin_users SET password_hash=?, password_salt=?, "
            "password_iterations=?, must_change_password=0 WHERE id=?",
            (password_hash, salt, ADMIN_PBKDF2_ITERATIONS, admin["id"]),
        )
        conn.execute(
            "DELETE FROM admin_sessions WHERE admin_id=? AND token_hash<>?",
            (admin["id"], admin["session_hash"]),
        )
        _audit(
            conn,
            "admin",
            admin["id"],
            "admin.password.change",
            "admin",
            admin["id"],
            {"username": admin["username"]},
            request_meta.get("ip"),
        )
        conn.commit()
    try:
        ADMIN_BOOTSTRAP_FILE.unlink(missing_ok=True)
    except OSError:
        pass
    return {"ok": True, "message": "管理员密码已更新"}


def admin_list_audit(token, limit=100):
    require_admin(token)
    try:
        limit = min(200, max(1, int(limit)))
    except (TypeError, ValueError) as error:
        raise ApiError(400, "limit 参数不正确", "invalid_limit") from error
    with database() as conn:
        rows = conn.execute(
            "SELECT l.id, l.actor_type, l.actor_id, COALESCE(a.username, l.actor_id) AS actor_name, "
            "l.action, l.target_type, l.target_id, l.detail_json, l.ip, l.created_at "
            "FROM audit_logs l LEFT JOIN admin_users a "
            "ON l.actor_type='admin' AND a.id=l.actor_id "
            "ORDER BY l.id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    items = []
    for row in rows:
        try:
            detail = json.loads(row["detail_json"] or "{}")
        except json.JSONDecodeError:
            detail = {}
        items.append(
            {
                "id": row["id"],
                "actorType": row["actor_type"],
                "actorId": row["actor_id"],
                "actorName": row["actor_name"],
                "action": row["action"],
                "targetType": row["target_type"],
                "targetId": row["target_id"],
                "detail": detail,
                "ip": row["ip"],
                "createdAt": row["created_at"],
            }
        )
    return {"ok": True, "items": items}
