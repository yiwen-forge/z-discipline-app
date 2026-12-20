import json
import mimetypes
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent
ROOT_RESOLVED = ROOT.resolve()

PUBLIC_EXTENSIONS = {
    ".css",
    ".gif",
    ".html",
    ".ico",
    ".jpeg",
    ".jpg",
    ".js",
    ".png",
    ".svg",
    ".ttf",
    ".webmanifest",
    ".webp",
    ".woff",
    ".woff2",
}

TEXT_EXTENSIONS = {".css", ".html", ".js", ".svg", ".webmanifest"}

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}

ADMIN_CSP = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self'; "
    "img-src 'self' data:; "
    "connect-src 'self'; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "frame-ancestors 'none'"
)


def _not_found():
    body = json.dumps(
        {"ok": False, "message": "文件不存在"}, ensure_ascii=False
    ).encode("utf-8")
    headers = {
        **SECURITY_HEADERS,
        "Content-Type": "application/json; charset=utf-8",
        "Content-Length": str(len(body)),
        "Cache-Control": "no-store",
    }
    return 404, headers, body


def _resolve_public_path(request_path):
    decoded = unquote(str(request_path or "/").split("?", 1)[0])
    if "\x00" in decoded or "\\" in decoded:
        return None
    if decoded in ("", "/"):
        decoded = "/index.html"
    elif decoded in ("/admin", "/admin/"):
        decoded = "/admin.html"

    relative = decoded.lstrip("/")
    segments = [segment for segment in relative.split("/") if segment]
    if not segments or any(segment.startswith(".") for segment in segments):
        return None

    target = (ROOT / Path(*segments)).resolve()
    try:
        target.relative_to(ROOT_RESOLVED)
    except ValueError:
        return None
    if target.suffix.lower() not in PUBLIC_EXTENSIONS or not target.is_file():
        return None
    return target


def _content_type(path):
    if path.suffix.lower() == ".webmanifest":
        content_type = "application/manifest+json"
    else:
        content_type = mimetypes.guess_type(str(path))[0] or "application/octet-stream"
    if path.suffix.lower() in TEXT_EXTENSIONS:
        content_type = f"{content_type}; charset=utf-8"
    return content_type


def static_response(request_path, method="GET"):
    target = _resolve_public_path(request_path)
    if not target:
        return _not_found()
    try:
        body = target.read_bytes()
    except OSError:
        return _not_found()

    headers = {
        **SECURITY_HEADERS,
        "Content-Type": _content_type(target),
        "Content-Length": str(len(body)),
    }
    suffix = target.suffix.lower()
    if suffix in {".html", ".js", ".css", ".webmanifest", ".svg"}:
        headers["Cache-Control"] = "no-cache"
    else:
        headers["Cache-Control"] = "public, max-age=3600"
    if target.name == "sw.js":
        headers["Cache-Control"] = "no-cache"
        headers["Service-Worker-Allowed"] = "/"
    if target.name == "admin.html":
        headers["Cache-Control"] = "no-store"
        headers["Content-Security-Policy"] = ADMIN_CSP

    if method == "HEAD":
        body = b""
    return 200, headers, body
