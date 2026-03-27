#!/usr/bin/env python3
"""Asana REST API ラッパー。サブコマンド形式で操作する。"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

# .env を読み込む（python-dotenv が使える場合のみ）
_env_path = Path(__file__).parent.parent / ".env"
try:
    from dotenv import load_dotenv

    load_dotenv(_env_path)
except ImportError:
    pass

BASE_URL = "https://app.asana.com/api/1.0"


def _get_token() -> str:
    """環境変数から Asana アクセストークンを取得する。"""
    token = os.environ.get("ASANA_ACCESS_TOKEN", "")
    if not token:
        raise RuntimeError("環境変数 ASANA_ACCESS_TOKEN が設定されていません")
    return token


def _get_workspace_gid() -> str:
    """ワークスペース GID を返す。未設定の場合は例外を送出。"""
    ws_gid = os.environ.get("ASANA_WORKSPACE_ID", "").strip()
    if not ws_gid:
        raise RuntimeError(
            "環境変数 ASANA_WORKSPACE_ID が設定されていません。\n"
            ".env に ASANA_WORKSPACE_ID を設定してください。\n"
            "（誤ったワークスペースへの情報送信を防ぐため、自動検出は行いません）"
        )
    return ws_gid


def _request(method: str, path: str, body: dict | None = None) -> dict:
    """Asana API にリクエストを送り、レスポンスを返す。"""
    token = _get_token()
    url = f"{BASE_URL}{path}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
    }
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body_text = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {e.code} {e.reason} — {body_text}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"リクエスト失敗 — {e.reason}") from e


# ──────────────────────────────────────────────
# 内部用データ関数（import して直接呼ぶ用）
# ──────────────────────────────────────────────


def _list_projects() -> list[dict]:
    """プロジェクト一覧を返す。"""
    ws_gid = _get_workspace_gid()
    resp = _request("GET", f"/projects?workspace={ws_gid}&opt_fields=gid,name")
    return [{"gid": p["gid"], "name": p["name"]} for p in resp.get("data", [])]


def _create_task(project: str, title: str, notes: str) -> dict:
    """タスクを作成して gid と url を返す。"""
    resp = _request("POST", "/tasks", body={"data": {"projects": [project], "name": title, "notes": notes}})
    task_gid = resp.get("data", {}).get("gid", "")
    return {"gid": task_gid, "url": f"https://app.asana.com/0/{project}/{task_gid}"}


def _create_subtask(parent: str, title: str, notes: str) -> dict:
    """サブタスクを作成して gid と url を返す。"""
    resp = _request("POST", f"/tasks/{parent}/subtasks", body={"data": {"name": title, "notes": notes}})
    task_gid = resp.get("data", {}).get("gid", "")
    return {"gid": task_gid, "url": f"https://app.asana.com/0/0/{task_gid}"}


def _list_subtasks(task: str) -> list[dict]:
    """サブタスク一覧を返す。"""
    resp = _request("GET", f"/tasks/{task}/subtasks?opt_fields=gid,name,notes")
    return [{"gid": t["gid"], "name": t["name"], "notes": t.get("notes", "")} for t in resp.get("data", [])]


def _update_task(task: str, notes: str) -> dict:
    """タスクの説明を更新して gid と notes を返す。"""
    resp = _request("PUT", f"/tasks/{task}", body={"data": {"notes": notes}})
    gid = resp.get("data", {}).get("gid", "")
    if not gid:
        raise RuntimeError("タスク更新レスポンスに gid が含まれていません")
    # GET で取り直して実際の保存値を返す
    fetched = _request("GET", f"/tasks/{gid}?opt_fields=gid,notes")
    task_data = fetched.get("data", {})
    return {"gid": task_data.get("gid", ""), "notes": task_data.get("notes", "")}


def _add_dependency(task: str, dependency: str) -> dict:
    """task が dependency の完了後に着手可能になるよう依存関係を設定する。"""
    resp = _request("POST", f"/tasks/{task}/addDependencies", body={"data": {"dependencies": [dependency]}})
    return resp.get("data", {})


# ──────────────────────────────────────────────
# CLI サブコマンド（stdout に JSON を出力する）
# ──────────────────────────────────────────────


def cmd_list_projects(_args: argparse.Namespace) -> None:
    """プロジェクト一覧を取得して stdout に JSON で出力する。"""
    print(json.dumps(_list_projects(), ensure_ascii=False))


def cmd_create_task(args: argparse.Namespace) -> None:
    """メインチケットを作成して stdout に JSON で出力する。"""
    description_path = Path(args.description_file)
    if not description_path.exists():
        raise FileNotFoundError(f"ファイルが見つかりません: {description_path}")
    notes = description_path.read_text(encoding="utf-8")
    print(json.dumps(_create_task(args.project, args.title, notes), ensure_ascii=False))


def cmd_create_subtask(args: argparse.Namespace) -> None:
    """サブタスクを作成して stdout に JSON で出力する。"""
    description_path = Path(args.description_file)
    if not description_path.exists():
        raise FileNotFoundError(f"ファイルが見つかりません: {description_path}")
    notes = description_path.read_text(encoding="utf-8")
    print(json.dumps(_create_subtask(args.parent, args.title, notes), ensure_ascii=False))


def cmd_list_subtasks(args: argparse.Namespace) -> None:
    """サブタスク一覧を取得して stdout に JSON で出力する。"""
    print(json.dumps(_list_subtasks(args.task), ensure_ascii=False))


def cmd_update_task(args: argparse.Namespace) -> None:
    """タスクの説明を更新して stdout に JSON で出力する。"""
    description_path = Path(args.description_file)
    if not description_path.exists():
        raise FileNotFoundError(f"ファイルが見つかりません: {description_path}")
    notes = description_path.read_text(encoding="utf-8")
    # ガードレール: completed: true を含む PUT は送らない
    print(json.dumps(_update_task(args.task, notes), ensure_ascii=False))


def cmd_add_dependency(args: argparse.Namespace) -> None:
    """タスクに依存関係を設定して stdout に JSON で出力する。"""
    print(json.dumps(_add_dependency(args.task, args.dependency), ensure_ascii=False))


# ──────────────────────────────────────────────
# エントリーポイント
# ──────────────────────────────────────────────


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Asana REST API ラッパー",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    subparsers = parser.add_subparsers(dest="subcommand", metavar="SUBCOMMAND")
    subparsers.required = True

    # list-projects
    subparsers.add_parser("list-projects", help="プロジェクト一覧を取得する")

    # create-task
    p_create_task = subparsers.add_parser("create-task", help="メインチケットを作成する")
    p_create_task.add_argument("--project", required=True, metavar="GID", help="Asana プロジェクト GID")
    p_create_task.add_argument("--title", required=True, metavar="STR", help="チケットタイトル")
    p_create_task.add_argument("--description-file", required=True, metavar="PATH", help="説明文のファイルパス")

    # create-subtask
    p_create_subtask = subparsers.add_parser("create-subtask", help="サブタスクを作成する")
    p_create_subtask.add_argument("--parent", required=True, metavar="GID", help="親タスクの GID")
    p_create_subtask.add_argument("--title", required=True, metavar="STR", help="サブタスクタイトル")
    p_create_subtask.add_argument("--description-file", required=True, metavar="PATH", help="説明文のファイルパス")

    # list-subtasks
    p_list_subtasks = subparsers.add_parser("list-subtasks", help="タスクのサブタスク一覧を取得する")
    p_list_subtasks.add_argument("--task", required=True, metavar="GID", help="親タスクの GID")

    # update-task
    p_update_task = subparsers.add_parser("update-task", help="タスクの説明を更新する")
    p_update_task.add_argument("--task", required=True, metavar="GID", help="更新対象タスクの GID")
    p_update_task.add_argument("--description-file", required=True, metavar="PATH", help="新しい説明文のファイルパス")

    # add-dependency
    p_add_dep = subparsers.add_parser(
        "add-dependency", help="タスクに依存関係を設定する（--task は --dependency の完了後に着手可能になる）"
    )
    p_add_dep.add_argument(
        "--task", required=True, metavar="GID", help="依存される側のタスク GID（後から着手するタスク）"
    )
    p_add_dep.add_argument("--dependency", required=True, metavar="GID", help="先に完了すべきタスクの GID")

    args = parser.parse_args()

    dispatch = {
        "list-projects": cmd_list_projects,
        "create-task": cmd_create_task,
        "create-subtask": cmd_create_subtask,
        "list-subtasks": cmd_list_subtasks,
        "update-task": cmd_update_task,
        "add-dependency": cmd_add_dependency,
    }

    try:
        dispatch[args.subcommand](args)
    except Exception as exc:  # noqa: BLE001
        print(f"エラー: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
