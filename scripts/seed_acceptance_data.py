#!/usr/bin/env python3
"""Create repeatable acceptance-test accounts through the public HTTP API."""

import argparse
import json
import urllib.error
import urllib.request
from datetime import date, timedelta


def request_json(base_url, method, path, payload=None, token=None):
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(
        f"{base_url.rstrip('/')}{path}",
        data=data,
        headers=headers,
        method=method,
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(request, timeout=10) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        try:
            raw = error.read()
            body = json.loads(raw.decode("utf-8")) if raw else {}
            return error.code, body
        finally:
            error.close()


def recent_days(count):
    today = date.today()
    return [
        (today - timedelta(days=offset)).isoformat()
        for offset in range(count - 1, -1, -1)
    ]


def build_states(prefix):
    days = recent_days(7)
    account = lambda index: {"name": f"{prefix}{index:02d}", "loggedIn": True}
    return [
        {
            "account": account(1),
            "energy": 18,
            "points": 12,
            "fragments": 4,
            "todos": [
                {"id": "acc-todo-1", "text": "完成课程复习", "done": True, "subtasks": []},
                {"id": "acc-todo-2", "text": "整理明日计划", "done": False, "subtasks": []},
                {"id": "acc-todo-3", "text": "运动 30 分钟", "done": True, "subtasks": []},
            ],
            "stats": {
                "timerCompletions": 2,
                "restCompletions": 1,
                "todosCompleted": 2,
                "pkRounds": 0,
                "postersGenerated": 0,
                "blindBoxesOpened": 0,
            },
        },
        {
            "account": account(2),
            "energy": 36,
            "points": 24,
            "fragments": 7,
            "stats": {
                "timerCompletions": 6,
                "restCompletions": 5,
                "todosCompleted": 4,
                "pkRounds": 1,
                "postersGenerated": 1,
                "blindBoxesOpened": 0,
            },
        },
        {
            "account": account(3),
            "energy": 27,
            "points": 16,
            "fragments": 6,
            "habitName": "每日阅读",
            "habitProjects": [
                {"id": "acc-habit-1", "name": "每日阅读", "lastCheckin": days[-1], "missedDays": 0},
                {"id": "acc-habit-2", "name": "早睡打卡", "lastCheckin": days[-2], "missedDays": 0},
            ],
            "checkinDates": days[-5:],
        },
        {
            "account": account(4),
            "energy": 14,
            "points": 10,
            "fragments": 3,
            "transactions": [
                {"id": "acc-tx-1", "type": "income", "name": "奖助学金", "amount": "800.00", "date": days[-3]},
                {"id": "acc-tx-2", "type": "expense", "name": "学习资料", "amount": "56.80", "date": days[-2]},
                {"id": "acc-tx-3", "type": "expense", "name": "校园餐", "amount": "18.50", "date": days[-1]},
            ],
        },
        {
            "account": account(5),
            "energy": 21,
            "points": 15,
            "fragments": 5,
            "ideology": {
                "tasks": [
                    {"id": "youth-study", "name": "青年大学习", "lastCheckin": days[-1]},
                    {"id": "yiban-course", "name": "易班优课", "lastCheckin": days[-2]},
                    {"id": "league-day", "name": "团日主题学习", "lastCheckin": days[-3]},
                ],
                "dates": days[-3:],
            },
        },
        {
            "account": account(6),
            "energy": 48,
            "points": 40,
            "fragments": 12,
            "pet": {
                "room": "desk",
                "eyeMask": "star",
                "flashlight": "rainbow",
                "glow": "mint",
                "decorations": ["book", "timer"],
                "ownedRooms": ["star", "desk"],
                "ownedEyeMasks": ["classic", "star"],
                "ownedFlashlights": ["classic", "rainbow"],
                "ownedGlows": ["blue", "mint"],
                "ownedDecorations": ["book", "timer"],
                "seasonalSkins": ["开学季"],
            },
            "stats": {
                "timerCompletions": 4,
                "restCompletions": 4,
                "todosCompleted": 6,
                "pkRounds": 4,
                "postersGenerated": 2,
                "blindBoxesOpened": 1,
            },
        },
    ]


def authenticate(base_url, username, password):
    status, payload = request_json(
        base_url,
        "POST",
        "/api/auth/login",
        {"name": username, "password": password},
    )
    if status == 200:
        return payload["token"]
    status, payload = request_json(
        base_url,
        "POST",
        "/api/auth/register",
        {"name": username, "password": password},
    )
    if status == 200:
        return payload["token"]
    raise RuntimeError(f"cannot create or login {username}: {payload}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--prefix", default="acceptance")
    parser.add_argument("--password", default="Acceptance123!")
    args = parser.parse_args()

    results = []
    for index, state in enumerate(build_states(args.prefix), start=1):
        username = f"{args.prefix}{index:02d}"
        token = authenticate(args.base_url, username, args.password)
        status, payload = request_json(
            args.base_url,
            "POST",
            "/api/state",
            {"state": state},
            token=token,
        )
        if status != 200:
            raise RuntimeError(f"cannot save state for {username}: {payload}")
        results.append(
            {
                "username": username,
                "stateVersion": payload["version"],
                "updatedAt": payload["updatedAt"],
            }
        )

    print(
        json.dumps(
            {
                "ok": True,
                "note": "Acceptance-test accounts only; not production users.",
                "password": args.password,
                "accounts": results,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
