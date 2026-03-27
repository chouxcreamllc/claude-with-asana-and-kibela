#!/usr/bin/env python3
"""Asana・Kibela への疎通確認スクリプト。GET のみ実行する。"""

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

# .env を読み込む
_env_path = Path(__file__).parent.parent / ".env"
try:
    from dotenv import load_dotenv

    load_dotenv(_env_path)
except ImportError:
    pass


def check_asana() -> bool:
    token = os.environ.get("ASANA_ACCESS_TOKEN", "").strip()
    workspace_id = os.environ.get("ASANA_WORKSPACE_ID", "").strip()

    if not token:
        print("  [ERROR] ASANA_ACCESS_TOKEN が未設定です")
        return False
    if not workspace_id:
        print("  [ERROR] ASANA_WORKSPACE_ID が未設定です")
        return False

    req = urllib.request.Request(
        "https://app.asana.com/api/1.0/users/me?opt_fields=name,email",
        headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req) as resp:
            data = json.loads(resp.read().decode("utf-8")).get("data", {})
            print(f"  OK  name : {data.get('name', '(不明)')}")
            print(f"      email: {data.get('email', '(不明)')}")
            print(f"      workspace_id: {workspace_id}")
            return True
    except urllib.error.HTTPError as e:
        print(f"  [ERROR] HTTP {e.code} — {e.read().decode('utf-8', errors='replace')}")
        return False
    except urllib.error.URLError as e:
        print(f"  [ERROR] 接続失敗 — {e.reason}")
        return False


def check_kibela() -> bool:
    token = os.environ.get("KIBELA_ACCESS_TOKEN", "").strip()
    team = os.environ.get("KIBELA_TEAM", "").strip()

    if not token:
        print("  [ERROR] KIBELA_ACCESS_TOKEN が未設定です")
        return False
    if not team:
        print("  [ERROR] KIBELA_TEAM が未設定です")
        return False

    query = '{"query": "{ currentUser { account realName } }"}'
    req = urllib.request.Request(
        f"https://{team}.kibe.la/api/v1",
        data=query.encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            if "errors" in body:
                print(f"  [ERROR] GraphQL エラー — {body['errors']}")
                return False
            user = body.get("data", {}).get("currentUser", {})
            print(f"  OK  name  : {user.get('realName', '(不明)')}")
            print(f"      account: {user.get('account', '(不明)')}")
            print(f"      team  : {team}.kibe.la")
            return True
    except urllib.error.HTTPError as e:
        print(f"  [ERROR] HTTP {e.code} — {e.read().decode('utf-8', errors='replace')}")
        return False
    except urllib.error.URLError as e:
        print(f"  [ERROR] 接続失敗 — {e.reason}")
        return False


def main() -> None:
    print("=== Asana ===")
    asana_ok = check_asana()

    print()
    print("=== Kibela ===")
    kibela_ok = check_kibela()

    print()
    if asana_ok and kibela_ok:
        print("疎通確認 OK")
        sys.exit(0)
    else:
        print("疎通確認 NG — 上記のエラーを確認してください")
        sys.exit(1)


if __name__ == "__main__":
    main()
