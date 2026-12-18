#!/usr/bin/env python3
"""Capture source-code evidence screenshots directly from the current files."""

import hashlib
import html
import json
from datetime import datetime, timezone
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "docs" / "evidence" / "code"

SNIPPETS = [
    {
        "slug": "01-database-schema",
        "source": "z_backend.py",
        "title": "SQLite 账号、会话、状态、审计与流量数据表",
        "start": 'SCHEMA = """',
        "max_lines": 110,
    },
    {
        "slug": "02-password-and-session-security",
        "source": "z_backend.py",
        "title": "密码哈希、常量时间校验与会话令牌摘要",
        "start": "def hash_password",
        "max_lines": 55,
    },
    {
        "slug": "03-user-registration",
        "source": "z_backend.py",
        "title": "用户注册与初始会话签发",
        "start": "def register_user",
        "max_lines": 62,
    },
    {
        "slug": "04-real-traffic-statistics",
        "source": "z_backend.py",
        "title": "真实页面访问采集与 14 天统计聚合",
        "start": "def record_page_view",
        "max_lines": 105,
    },
    {
        "slug": "05-api-routing",
        "source": "api.py",
        "title": "用户端与运营后台 API 路由",
        "start": "def _dispatch",
        "max_lines": 88,
    },
    {
        "slug": "06-frontend-auth",
        "source": "auth.js",
        "title": "登录注册、令牌续用与失效会话清理",
        "start": "async function apiRequest",
        "max_lines": 86,
    },
    {
        "slug": "07-admin-dashboard-rendering",
        "source": "admin.js",
        "title": "运营后台流量图表与用户列表渲染",
        "start": "function trafficBarLevel",
        "max_lines": 92,
    },
    {
        "slug": "08-integration-tests",
        "source": "tests/test_integration.py",
        "title": "账号、同步、后台治理与部署入口集成测试",
        "start": "class FreshDatabaseIntegrationTest",
        "max_lines": 88,
    },
    {
        "slug": "09-acceptance-data-generator",
        "source": "scripts/seed_acceptance_data.py",
        "title": "验收测试账号与多场景状态生成脚本",
        "start": "def build_states",
        "max_lines": 105,
    },
]


def extract_snippet(relative_path, start_marker, max_lines):
    source_path = ROOT / relative_path
    text = source_path.read_text(encoding="utf-8")
    lines = text.splitlines()
    start_index = next(
        (index for index, line in enumerate(lines) if start_marker in line),
        None,
    )
    if start_index is None:
        raise RuntimeError(f"marker not found: {start_marker} in {relative_path}")
    selected = lines[start_index : start_index + max_lines]
    start_line = start_index + 1
    end_line = start_line + len(selected) - 1
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return selected, start_line, end_line, digest


def render_html(title, relative_path, lines, start_line, end_line, digest):
    escaped_lines = []
    for offset, line in enumerate(lines):
        line_number = start_line + offset
        escaped_lines.append(
            f'<span class="line"><span class="no">{line_number:04d}</span>'
            f'<span class="code">{html.escape(line) or " "}</span></span>'
        )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <style>
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      padding: 24px;
      background: #eef3f1;
      color: #16211f;
      font-family: "Segoe UI", "Microsoft YaHei", sans-serif;
    }}
    .sheet {{
      width: 1450px;
      margin: 0 auto;
      border: 1px solid #cbd8d4;
      border-radius: 8px;
      background: #ffffff;
      box-shadow: 0 12px 34px rgba(15, 34, 30, 0.12);
      overflow: hidden;
    }}
    header {{
      padding: 18px 22px;
      border-bottom: 1px solid #d8e3e0;
      background: #f7faf9;
    }}
    h1 {{
      margin: 0 0 5px;
      font-size: 22px;
    }}
    .meta {{
      color: #5c6e69;
      font-size: 13px;
      line-height: 1.55;
    }}
    .meta strong {{ color: #183f36; }}
    pre {{
      margin: 0;
      padding: 18px 0 22px;
      background: #101c1a;
      color: #e3eeeb;
      font-family: Consolas, "SFMono-Regular", monospace;
      font-size: 13px;
      line-height: 1.55;
      white-space: pre-wrap;
      overflow-wrap: anywhere;
    }}
    .line {{
      display: grid;
      grid-template-columns: 62px minmax(0, 1fr);
      min-height: 20px;
      padding-right: 20px;
    }}
    .no {{
      padding-right: 14px;
      color: #70827d;
      text-align: right;
      user-select: none;
      border-right: 1px solid #2d403c;
    }}
    .code {{
      padding-left: 16px;
      white-space: pre-wrap;
    }}
  </style>
</head>
<body>
  <section class="sheet">
    <header>
      <h1>{html.escape(title)}</h1>
      <div class="meta">
        源文件：<strong>{html.escape(relative_path)}</strong>　
        行号：{start_line}-{end_line}　
        源文件 SHA-256：<strong>{digest}</strong>
      </div>
    </header>
    <pre>{''.join(escaped_lines)}</pre>
  </section>
</body>
</html>"""


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1500, "height": 1000})
        for snippet in SNIPPETS:
            lines, start_line, end_line, digest = extract_snippet(
                snippet["source"], snippet["start"], snippet["max_lines"]
            )
            page.set_content(
                render_html(
                    snippet["title"],
                    snippet["source"],
                    lines,
                    start_line,
                    end_line,
                    digest,
                ),
                wait_until="load",
            )
            image_path = OUTPUT_DIR / f"{snippet['slug']}.png"
            page.screenshot(path=str(image_path), full_page=True)
            manifest.append(
                {
                    "title": snippet["title"],
                    "source": snippet["source"],
                    "startLine": start_line,
                    "endLine": end_line,
                    "sourceSha256": digest,
                    "image": str(image_path.relative_to(ROOT)).replace("\\", "/"),
                    "capturedAt": datetime.now(timezone.utc).isoformat(
                        timespec="seconds"
                    ),
                }
            )
        browser.close()

    (OUTPUT_DIR / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps({"ok": True, "count": len(manifest)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
