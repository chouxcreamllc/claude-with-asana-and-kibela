#!/usr/bin/env python3
"""Kibela GraphQL API ラッパー。サブコマンド形式の CLI スクリプト。"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

from dotenv import load_dotenv

# リポジトリルートの .env を読み込む
_env_path = Path(__file__).parent.parent / ".env"
load_dotenv(dotenv_path=_env_path)


def _get_token() -> str:
    """KIBELA_ACCESS_TOKEN を取得する。未設定の場合は例外を送出。"""
    token = os.environ.get("KIBELA_ACCESS_TOKEN", "")
    if not token:
        raise RuntimeError("環境変数 KIBELA_ACCESS_TOKEN が設定されていません")
    return token


def _get_team() -> str:
    """KIBELA_TEAM を取得する。未設定の場合は例外を送出。"""
    team = os.environ.get("KIBELA_TEAM", "")
    if not team:
        raise RuntimeError("環境変数 KIBELA_TEAM が設定されていません")
    return team


def _graphql(query: str, variables: dict | None = None) -> dict:
    """GraphQL リクエストを送信し、レスポンスの data を返す。エラー時は例外を送出。"""
    token = _get_token()
    team = _get_team()

    payload: dict = {"query": query}
    if variables:
        payload["variables"] = variables

    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url=f"https://{team}.kibe.la/api/v1",
        data=body,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Authorization": f"Bearer {token}",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req) as resp:
            raw = resp.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        body_text = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {e.code} {e.reason} — {body_text}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"リクエスト失敗 — {e.reason}") from e

    result = json.loads(raw)

    if "errors" in result:
        messages = [e.get("message", str(e)) for e in result["errors"]]
        raise RuntimeError("GraphQL エラー: " + "; ".join(messages))

    return result.get("data", {})


# ──────────────────────────────────────────────
# 内部用データ関数（import して直接呼ぶ用）
# ──────────────────────────────────────────────


def _list_groups() -> list[dict]:
    """グループ一覧を返す。"""
    query = """
query {
  groups(first: 100) {
    edges {
      node {
        id
        name
      }
    }
  }
}
"""
    data = _graphql(query)
    edges = data.get("groups", {}).get("edges", [])
    return [edge["node"] for edge in edges]


def _list_folders(group_id: str) -> list[dict]:
    """指定グループのフォルダ一覧を返す。"""
    query = """
query($id: ID!) {
  group(id: $id) {
    folders(first: 100) {
      edges {
        node {
          id
          name
        }
      }
    }
  }
}
"""
    data = _graphql(query, {"id": group_id})
    edges = data.get("group", {}).get("folders", {}).get("edges", [])
    return [edge["node"] for edge in edges]


def _create_note(group_id: str, title: str, content: str, folder: str | None = None) -> dict:
    """ノートを作成して id と url を返す。"""
    mutation = """
mutation($input: CreateNoteInput!) {
  createNote(input: $input) {
    note {
      id
      url
    }
  }
}
"""
    input_vars: dict = {
        "title": title,
        "content": content,
        "coediting": False,
        "groupIds": [group_id],
    }
    if folder:
        input_vars["folders"] = [{"groupId": group_id, "folderName": folder}]

    data = _graphql(mutation, {"input": input_vars})
    note = data.get("createNote", {}).get("note", {})
    return {"id": note["id"], "url": note["url"]}


def _update_note(note_id: str, new_content: str) -> dict:
    """ノートの本文を更新して id・title・content を返す。"""
    # 更新前のノートを取得して baseNote に使う
    fetch_query = """
query($id: ID!) {
  note(id: $id) {
    title
    content
    coediting
    groups {
      id
    }
    folders(first: 100) {
      nodes {
        name
        group { id }
      }
    }
  }
}
"""
    note_data = _graphql(fetch_query, {"id": note_id})
    current = note_data.get("note")
    if not current:
        raise RuntimeError(f"ノートが見つかりません: {note_id}")

    group_ids = [g["id"] for g in current.get("groups", [])]
    folder_inputs = [
        {"groupId": f["group"]["id"], "folderName": f["name"]} for f in current.get("folders", {}).get("nodes", [])
    ]
    note_input_base: dict = {
        "title": current["title"],
        "content": current["content"],
        "groupIds": group_ids,
        "coediting": current["coediting"],
    }
    if folder_inputs:
        note_input_base["folders"] = folder_inputs
    note_input_new: dict = {**note_input_base, "content": new_content}

    mutation = """
mutation($input: UpdateNoteInput!) {
  updateNote(input: $input) {
    note {
      id
    }
  }
}
"""
    data = _graphql(
        mutation,
        {
            "input": {
                "id": note_id,
                "baseNote": note_input_base,
                "newNote": note_input_new,
                "draft": False,
            }
        },
    )
    updated_id = data.get("updateNote", {}).get("note", {}).get("id", "")
    if not updated_id:
        raise RuntimeError("updateNote レスポンスに note.id が含まれていません")

    # GET で取り直して実際の保存値を返す
    refetch_query = """
query($id: ID!) {
  note(id: $id) {
    title
    content
  }
}
"""
    refetched = _graphql(refetch_query, {"id": updated_id})
    fetched = refetched.get("note", {})
    return {
        "id": updated_id,
        "title": fetched.get("title", ""),
        "content": fetched.get("content", ""),
    }


# ──────────────────────────────────────────────
# CLI サブコマンド（stdout に JSON を出力する）
# ──────────────────────────────────────────────


def cmd_list_groups(_args: argparse.Namespace) -> None:
    """グループ一覧を取得して stdout に出力する。"""
    print(json.dumps(_list_groups(), ensure_ascii=False))


def cmd_list_folders(args: argparse.Namespace) -> None:
    """指定グループのフォルダ一覧を取得して stdout に出力する。"""
    print(json.dumps(_list_folders(args.group_id), ensure_ascii=False))


def cmd_create_note(args: argparse.Namespace) -> None:
    """ノートを作成して stdout に出力する。"""
    body_path = Path(args.body_file)
    if not body_path.exists():
        raise FileNotFoundError(f"body-file が見つかりません: {body_path}")
    content = body_path.read_text(encoding="utf-8")
    print(json.dumps(_create_note(args.group_id, args.title, content, args.folder), ensure_ascii=False))


def cmd_update_note(args: argparse.Namespace) -> None:
    """ノートを更新して stdout に出力する。"""
    body_path = Path(args.body_file)
    if not body_path.exists():
        raise FileNotFoundError(f"body-file が見つかりません: {body_path}")
    new_content = body_path.read_text(encoding="utf-8")
    print(json.dumps(_update_note(args.note_id, new_content), ensure_ascii=False))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Kibela GraphQL API ラッパー",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")
    subparsers.required = True

    # list-groups
    subparsers.add_parser(
        "list-groups",
        help="グループ一覧を取得する",
    )

    # list-folders
    p_list_folders = subparsers.add_parser(
        "list-folders",
        help="指定グループのフォルダ一覧を取得する",
    )
    p_list_folders.add_argument("--group-id", required=True, metavar="ID", help="グループ ID")

    # create-note
    p_create = subparsers.add_parser(
        "create-note",
        help="ノートを作成する",
    )
    p_create.add_argument("--group-id", required=True, metavar="ID", help="グループ ID")
    p_create.add_argument("--title", required=True, metavar="STR", help="ノートのタイトル")
    p_create.add_argument("--body-file", required=True, metavar="PATH", help="本文ファイルのパス（Markdown）")
    p_create.add_argument("--folder", default=None, metavar="STR", help="フォルダ名（省略可）")

    # update-note
    p_update = subparsers.add_parser(
        "update-note",
        help="ノートを更新する",
    )
    p_update.add_argument("--note-id", required=True, metavar="ID", help="ノート ID")
    p_update.add_argument("--body-file", required=True, metavar="PATH", help="本文ファイルのパス（Markdown）")

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    handlers = {
        "list-groups": cmd_list_groups,
        "list-folders": cmd_list_folders,
        "create-note": cmd_create_note,
        "update-note": cmd_update_note,
    }

    try:
        handlers[args.command](args)
    except Exception as exc:  # noqa: BLE001
        print(f"エラー: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
