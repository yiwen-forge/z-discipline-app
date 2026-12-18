import re
import traceback
from urllib.parse import parse_qs

import z_backend


def header_value(headers, name):
    if not headers:
        return None
    target = name.lower()
    for key, value in headers.items():
        if str(key).lower() == target:
            return value
    return None


def bearer_token(headers):
    value = header_value(headers, "Authorization") or ""
    if value.lower().startswith("bearer "):
        return value[7:].strip() or None
    return None


def first_value(query, name, default=""):
    values = query.get(name)
    if not values:
        return default
    return values[0]


def _method_not_allowed():
    raise z_backend.ApiError(405, "方法不允许", "method_not_allowed")


def _dispatch(method, path, headers, body, query, request_meta):
    token = bearer_token(headers)

    if path == "/api/health":
        if method != "GET":
            _method_not_allowed()
        return 200, {"ok": True, "service": "z-account", "storage": "sqlite"}

    if path == "/api/auth/register":
        if method != "POST":
            _method_not_allowed()
        return 200, z_backend.register_user(
            body.get("name"), body.get("password"), request_meta
        )

    if path == "/api/auth/login":
        if method != "POST":
            _method_not_allowed()
        return 200, z_backend.login_user(
            body.get("name"), body.get("password"), request_meta
        )

    if path == "/api/auth/logout":
        if method != "POST":
            _method_not_allowed()
        return 200, z_backend.logout_user(token)

    if path == "/api/me":
        if method != "GET":
            _method_not_allowed()
        return 200, z_backend.get_user_profile(token)

    if path == "/api/state":
        if method == "GET":
            return 200, z_backend.get_user_state(token)
        if method == "POST":
            return 200, z_backend.save_user_state(token, body.get("state"))
        _method_not_allowed()

    if path == "/api/admin/login":
        if method != "POST":
            _method_not_allowed()
        return 200, z_backend.admin_login(
            body.get("name"), body.get("password"), request_meta
        )

    if path == "/api/admin/logout":
        if method != "POST":
            _method_not_allowed()
        return 200, z_backend.admin_logout(token)

    if path == "/api/admin/me":
        if method != "GET":
            _method_not_allowed()
        return 200, z_backend.admin_profile(token)

    if path == "/api/admin/overview":
        if method != "GET":
            _method_not_allowed()
        return 200, z_backend.admin_overview(token)

    if path == "/api/admin/traffic":
        if method != "GET":
            _method_not_allowed()
        return 200, z_backend.admin_traffic(
            token, days=first_value(query, "days", "14")
        )

    if path == "/api/admin/users":
        if method != "GET":
            _method_not_allowed()
        return 200, z_backend.admin_list_users(
            token,
            query=first_value(query, "query"),
            status_filter=first_value(query, "status"),
            page=first_value(query, "page", "1"),
            page_size=first_value(query, "pageSize", "20"),
        )

    match = re.fullmatch(r"/api/admin/users/([^/]+)", path)
    if match:
        if method != "GET":
            _method_not_allowed()
        return 200, z_backend.admin_get_user(token, match.group(1))

    match = re.fullmatch(r"/api/admin/users/([^/]+)/status", path)
    if match:
        if method != "POST":
            _method_not_allowed()
        return 200, z_backend.admin_set_user_status(
            token, match.group(1), body.get("status"), request_meta
        )

    match = re.fullmatch(r"/api/admin/users/([^/]+)/reset-password", path)
    if match:
        if method != "POST":
            _method_not_allowed()
        return 200, z_backend.admin_reset_user_password(
            token, match.group(1), body.get("password"), request_meta
        )

    match = re.fullmatch(r"/api/admin/users/([^/]+)/delete", path)
    if match:
        if method != "POST":
            _method_not_allowed()
        return 200, z_backend.admin_delete_user(
            token, match.group(1), body.get("confirmUsername"), request_meta
        )

    if path == "/api/admin/change-password":
        if method != "POST":
            _method_not_allowed()
        return 200, z_backend.admin_change_password(
            token,
            body.get("currentPassword"),
            body.get("newPassword"),
            request_meta,
        )

    if path == "/api/admin/audit":
        if method != "GET":
            _method_not_allowed()
        return 200, z_backend.admin_list_audit(
            token, limit=first_value(query, "limit", "100")
        )

    raise z_backend.ApiError(404, "接口不存在", "not_found")


def dispatch(method, path, headers, body, query=None, request_meta=None):
    method = str(method or "GET").upper()
    try:
        z_backend.initialize()
        payload = body if isinstance(body, dict) else {}
        query = query or {}
        status, response = _dispatch(
            method,
            path,
            headers or {},
            payload,
            query,
            request_meta or {},
        )
        return status, response
    except z_backend.ApiError as error:
        result = {"ok": False, "message": error.message}
        if error.code:
            result["code"] = error.code
        return error.status, result
    except Exception:
        traceback.print_exc()
        return 500, {"ok": False, "message": "服务器内部错误", "code": "server_error"}


def query_from_string(query_string):
    return parse_qs(query_string or "", keep_blank_values=True)
