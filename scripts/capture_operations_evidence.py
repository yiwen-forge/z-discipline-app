#!/usr/bin/env python3
"""Capture version, test and deployment evidence from real command output."""

import hashlib
import html
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "docs" / "evidence" / "operations"


def run_command(arguments, timeout=90):
    process = subprocess.run(
        arguments,
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    output = (process.stdout or "") + (process.stderr or "")
    if process.returncode != 0:
        raise RuntimeError(
            f"command failed ({process.returncode}): {' '.join(arguments)}\n{output}"
        )
    return output.strip()


def deployment_snapshot():
    sections = []
    for relative_path in (
        "Procfile",
        "Dockerfile",
        "render.yaml",
        "railway.toml",
        "wsgi.py",
    ):
        path = ROOT / relative_path
        content = path.read_text(encoding="utf-8")
        if relative_path == "wsgi.py":
            content = "\n".join(content.splitlines()[:70])
        sections.append(f"===== {relative_path} =====\n{content.strip()}")
    history = run_command(
        [
            "git",
            "log",
            "--date=short",
            "--pretty=format:%h | %ad | %s",
            "-n",
            "10",
            "--",
            "Procfile",
            "Dockerfile",
            "render.yaml",
            "railway.toml",
            "wsgi.py",
        ]
    )
    sections.append(f"===== deployment commit history =====\n{history}")
    return "\n\n".join(sections)


def render_html(title, command_text, output_text):
    escaped_output = html.escape(output_text)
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
      color: #17211f;
      font-family: "Segoe UI", "Microsoft YaHei", sans-serif;
    }}
    .sheet {{
      width: 1450px;
      margin: 0 auto;
      border: 1px solid #cbd8d4;
      border-radius: 8px;
      background: #fff;
      box-shadow: 0 12px 34px rgba(15, 34, 30, 0.12);
      overflow: hidden;
    }}
    header {{
      padding: 18px 22px;
      border-bottom: 1px solid #d8e3e0;
      background: #f7faf9;
    }}
    h1 {{ margin: 0 0 8px; font-size: 22px; }}
    .command {{
      color: #4e625c;
      font-family: Consolas, "SFMono-Regular", monospace;
      font-size: 13px;
      white-space: pre-wrap;
      overflow-wrap: anywhere;
    }}
    pre {{
      margin: 0;
      padding: 18px 22px 24px;
      background: #101c1a;
      color: #e3eeeb;
      font-family: Consolas, "SFMono-Regular", monospace;
      font-size: 13px;
      line-height: 1.58;
      white-space: pre-wrap;
      overflow-wrap: anywhere;
    }}
  </style>
</head>
<body>
  <section class="sheet">
    <header>
      <h1>{html.escape(title)}</h1>
      <div class="command">命令：{html.escape(command_text)}</div>
    </header>
    <pre>{escaped_output}</pre>
  </section>
</body>
</html>"""


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    version_output = run_command(
        [
            "git",
            "log",
            "--date=short",
            "--pretty=format:%h | %ad | %s",
            "-n",
            "10",
        ]
    )
    test_output = run_command(
        [sys.executable, "-m", "unittest", "tests.test_integration", "-v"]
    )
    deployment_output = deployment_snapshot()

    captures = [
        (
            "01-version-history.png",
            "Git 版本记录",
            'git log --date=short --pretty=format:"%h | %ad | %s" -n 10',
            version_output,
        ),
        (
            "02-integration-test-result.png",
            "自动化集成测试结果",
            "python -m unittest tests.test_integration -v",
            test_output,
        ),
        (
            "03-deployment-configuration.png",
            "部署配置与部署相关提交",
            "读取 Procfile、Dockerfile、render.yaml、railway.toml、wsgi.py 和 Git 部署历史",
            deployment_output,
        ),
    ]

    manifest = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1500, "height": 1000})
        for filename, title, command_text, output_text in captures:
            page.set_content(
                render_html(title, command_text, output_text),
                wait_until="load",
            )
            image_path = OUTPUT_DIR / filename
            page.screenshot(path=str(image_path), full_page=True)
            manifest.append(
                {
                    "title": title,
                    "command": command_text,
                    "outputSha256": hashlib.sha256(
                        output_text.encode("utf-8")
                    ).hexdigest(),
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
