import json
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

from tests.test_integration import ADMIN_PASSWORD, ROOT, ServerProcess, http_request

ARTIFACT_DIR = ROOT / "test-artifacts"


def seed_user(base_url, name, password, state):
    status, _, payload = http_request(
        base_url,
        "POST",
        "/api/auth/register",
        {"name": name, "password": password},
    )
    if status != 200:
        raise RuntimeError(f"failed to seed {name}: {payload}")
    status, _, payload = http_request(
        base_url,
        "POST",
        "/api/state",
        {"state": state},
        token=payload["token"],
    )
    if status != 200:
        raise RuntimeError(f"failed to seed state for {name}: {payload}")


def main():
    ARTIFACT_DIR.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as data_dir:
        with ServerProcess(Path(data_dir)) as server:
            seed_user(
                server.base_url,
                "alice",
                "alice123",
                {"energy": 24, "todos": [{"title": "完成复习"}]},
            )
            seed_user(
                server.base_url,
                "bob",
                "bobpass123",
                {"energy": 12, "todos": []},
            )
            seed_user(
                server.base_url,
                "chen",
                "chenpass123",
                {"energy": 7, "todos": [{"title": "背单词"}]},
            )
            http_request(server.base_url, "GET", "/z2.html")

            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(headless=True)

                admin_context = browser.new_context(
                    viewport={"width": 1440, "height": 960}
                )
                admin_page = admin_context.new_page()
                admin_errors = []
                admin_page.on(
                    "pageerror", lambda error: admin_errors.append(str(error))
                )

                admin_page.goto(
                    f"{server.base_url}/admin.html", wait_until="networkidle"
                )
                admin_page.screenshot(
                    path=str(ARTIFACT_DIR / "admin-login-desktop.png"),
                    full_page=True,
                )

                admin_page.locator("#admin-name").fill("admin")
                admin_page.locator("#admin-password").fill(ADMIN_PASSWORD)
                admin_page.locator("#login-submit").click()
                admin_page.locator("#admin-view").wait_for(state="visible")
                admin_page.locator("#users-body tr").first.wait_for()
                admin_page.locator(".traffic-day").first.wait_for()

                assert admin_page.locator("#users-body tr").count() == 3
                assert admin_page.locator("#metric-total").inner_text() == "3"
                assert admin_page.locator(".traffic-day").count() == 14
                assert admin_page.locator("#traffic-badge").inner_text() == "实时统计"
                assert int(
                    admin_page.locator("#traffic-week-views").inner_text().replace(",", "")
                ) >= 1
                assert admin_page.evaluate(
                    "document.documentElement.scrollWidth <= window.innerWidth + 1"
                )
                admin_page.screenshot(
                    path=str(ARTIFACT_DIR / "admin-dashboard-desktop.png"),
                    full_page=True,
                )

                admin_page.locator("#users-body tr").first.locator(
                    "button", has_text="详情"
                ).click()
                admin_page.locator("#user-modal").wait_for(state="visible")
                admin_page.screenshot(
                    path=str(ARTIFACT_DIR / "admin-user-detail.png"),
                    full_page=True,
                )
                admin_page.locator("#close-user-modal").click()

                admin_page.locator('[data-view="audit"]').click()
                admin_page.locator("#audit-body tr").first.wait_for()
                admin_page.screenshot(
                    path=str(ARTIFACT_DIR / "admin-audit-desktop.png"),
                    full_page=True,
                )

                admin_page.set_viewport_size({"width": 390, "height": 844})
                admin_page.locator('[data-view="users"]').click()
                admin_page.locator("#users-body tr").first.wait_for()
                assert admin_page.evaluate(
                    "document.documentElement.scrollWidth <= window.innerWidth + 1"
                )
                admin_page.screenshot(
                    path=str(ARTIFACT_DIR / "admin-dashboard-mobile.png"),
                    full_page=True,
                )
                admin_context.close()

                user_context = browser.new_context(
                    viewport={"width": 390, "height": 844}
                )
                user_page = user_context.new_page()
                user_errors = []
                user_api_responses = []
                user_api_requests = []
                user_page.on(
                    "pageerror", lambda error: user_errors.append(str(error))
                )
                user_page.on(
                    "request",
                    lambda request: user_api_requests.append(
                        f"{request.method} {request.url}"
                    )
                    if "/api/" in request.url
                    else None,
                )
                user_page.on(
                    "response",
                    lambda response: user_api_responses.append(
                        f"{response.status} {response.url}"
                    )
                    if "/api/" in response.url
                    else None,
                )
                user_page.goto(
                    f"{server.base_url}/z2.html", wait_until="networkidle"
                )
                if user_page.locator("#welcome-overlay").is_visible():
                    user_page.locator("#welcome-skip").click()
                user_page.locator('.tab-item[data-page="mine"]').click()
                user_page.locator("#mascot-gallery .mascot-cell").first.wait_for()

                assert user_page.locator(".header-culture").get_attribute(
                    "href"
                ) == "clay-culture.html"
                assert user_page.locator("#mascot-gallery .mascot-cell").count() == 9
                assert user_page.locator(".culture-entry-card").is_visible()
                assert user_page.locator("#mascot-gallery").get_attribute(
                    "data-state"
                ) == "low"
                low_filter = user_page.locator(
                    "#mascot-gallery .mascot-cell svg"
                ).first.evaluate("element => getComputedStyle(element).filter")
                assert "saturate" in low_filter

                user_page.locator('[data-mascot-state="active"]').click()
                assert user_page.locator("#mascot-gallery").get_attribute(
                    "data-state"
                ) == "active"
                active_animation = user_page.locator(
                    "#mascot-gallery .mascot-cell svg"
                ).first.evaluate("element => getComputedStyle(element).animationName")
                assert "mascotActivePulse" in active_animation
                user_page.locator('[data-mascot-state="done"]').click()
                assert user_page.locator("#mascot-gallery").get_attribute(
                    "data-state"
                ) == "done"
                done_filter = user_page.locator(
                    "#mascot-gallery .mascot-cell svg"
                ).first.evaluate("element => getComputedStyle(element).filter")
                assert "drop-shadow" in done_filter
                assert user_page.locator(
                    "#mascot-gallery .mascot-cell svg use"
                ).count() == 9
                assert user_page.evaluate(
                    "document.documentElement.scrollWidth <= window.innerWidth + 1"
                )

                user_page.locator("#auth-name").fill("alice")
                user_page.locator("#auth-password").fill("alice123")
                user_page.locator("#auth-submit").click()
                try:
                    user_page.wait_for_function(
                        "document.querySelector('#login-status').textContent.includes('已登录')",
                        timeout=10000,
                    )
                except Exception as error:
                    raise AssertionError(
                        "user login did not complete: "
                        f"status={user_page.locator('#login-status').inner_text()!r}, "
                        f"toast={user_page.locator('#toast').inner_text()!r}, "
                        f"button={user_page.locator('#auth-submit').inner_text()!r}, "
                        f"errors={user_errors!r}, requests={user_api_requests!r}, "
                        f"responses={user_api_responses!r}"
                    ) from error
                user_page.screenshot(
                    path=str(ARTIFACT_DIR / "user-login-mobile.png"),
                    full_page=True,
                )
                user_context.close()

                culture_context = browser.new_context(
                    viewport={"width": 1440, "height": 960}
                )
                culture_page = culture_context.new_page()
                culture_errors = []
                culture_page.on(
                    "pageerror", lambda error: culture_errors.append(str(error))
                )
                culture_page.goto(
                    f"{server.base_url}/clay-culture.html",
                    wait_until="networkidle",
                )
                culture_page.locator(".clay-mascot-grid figure").first.wait_for()
                culture_page.wait_for_function(
                    "Array.from(document.images).every(img => img.complete && img.naturalWidth > 0)"
                )

                assert culture_page.title() == "泥塑文化科普 | Z"
                assert culture_page.locator(".clay-mascot-grid figure").count() == 9
                mascot_boxes = culture_page.evaluate(
                    """
                    Array.from(document.querySelectorAll('.clay-mascot-grid svg')).map((svg) => {
                      const box = svg.getBoundingClientRect();
                      return { width: box.width, height: box.height };
                    })
                    """
                )
                assert all(
                    item["width"] > 50 and item["height"] > 50
                    for item in mascot_boxes
                )
                mascot_symbol_boxes = culture_page.evaluate(
                    """
                    Array.from(document.querySelectorAll('.clay-mascot-grid svg use')).map((use) => {
                      const box = use.getBBox();
                      return { width: box.width, height: box.height };
                    })
                    """
                )
                assert all(
                    item["width"] > 50 and item["height"] > 50
                    for item in mascot_symbol_boxes
                )
                assert culture_page.evaluate(
                    "document.documentElement.scrollWidth <= window.innerWidth + 1"
                )
                culture_page.screenshot(
                    path=str(ARTIFACT_DIR / "clay-culture-desktop.png"),
                    full_page=True,
                )

                culture_page.locator("#process-tab-2").click()
                assert culture_page.locator("#process-panel-1").is_hidden()
                assert culture_page.locator("#process-panel-2").is_visible()
                culture_page.locator('[data-color="blue"]').click()
                assert "靛蓝" in culture_page.locator("#color-story").inner_text()
                culture_page.locator(
                    '.quiz-question[data-question="1"] [data-choice="a"]'
                ).click()
                assert "回答正确" in culture_page.locator(
                    '.quiz-question[data-question="1"] .quiz-feedback'
                ).inner_text()
                culture_page.locator(
                    '.quiz-question[data-question="2"] [data-choice="a"]'
                ).click()
                assert "正确选项已经用绿色标出" in culture_page.locator(
                    '.quiz-question[data-question="2"] .quiz-feedback'
                ).inner_text()
                culture_page.locator("#quiz-reset").click()
                assert culture_page.locator(
                    ".quiz-options button:disabled"
                ).count() == 0

                culture_page.set_viewport_size({"width": 390, "height": 844})
                assert culture_page.evaluate(
                    "document.documentElement.scrollWidth <= window.innerWidth + 1"
                )
                culture_page.screenshot(
                    path=str(ARTIFACT_DIR / "clay-culture-mobile.png"),
                    full_page=True,
                )
                culture_context.close()
                browser.close()

                if admin_errors:
                    raise AssertionError(f"admin page errors: {admin_errors}")
                if user_errors:
                    raise AssertionError(f"user page errors: {user_errors}")
                if culture_errors:
                    raise AssertionError(
                        f"clay culture page errors: {culture_errors}"
                    )

    print(json.dumps({"ok": True, "artifacts": str(ARTIFACT_DIR)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
