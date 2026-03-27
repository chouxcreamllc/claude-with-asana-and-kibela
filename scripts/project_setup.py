#!/usr/bin/env python3
"""プロジェクトセットアップ対話スクリプト。
Asana プロジェクト・Kibela グループ・フォルダを選択して config.yml を生成する。
"""

import os
import sys
from pathlib import Path

_SCRIPT_DIR = Path(__file__).parent
_REPO_ROOT = _SCRIPT_DIR.parent

# scripts/ を import パスに追加して asana/kibela を直接 import する
sys.path.insert(0, str(_SCRIPT_DIR))
import asana as asana_mod  # noqa: E402
import kibela as kibela_mod  # noqa: E402

PAGE_SIZE = 50


def _yaml_str(value: str) -> str:
    """値を YAML ダブルクォートスカラーとして安全にエスケープする。"""
    escaped = value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return f'"{escaped}"'


def _paginated_select(items: list[dict], name_key: str, prompt: str) -> dict:
    """items をページ送りしながら番号選択させて選択された要素を返す。"""
    total = len(items)
    offset = 0

    while True:
        page = items[offset : offset + PAGE_SIZE]
        end = offset + len(page)

        print(f"\n{prompt}（{offset + 1}〜{end} 件目 / 全 {total} 件）:")
        for i, item in enumerate(page, start=1):
            print(f"{i:3}. {item[name_key]}")

        has_next = end < total
        if has_next:
            print(f"{len(page) + 1:3}. 次の {PAGE_SIZE} 件を表示")

        try:
            raw = input("\n番号を選んでください: ").strip()
            choice = int(raw)
        except (ValueError, EOFError):
            print("数字を入力してください。")
            continue

        if has_next and choice == len(page) + 1:
            offset += PAGE_SIZE
            continue

        if 1 <= choice <= len(page):
            return page[choice - 1]

        print(f"1〜{len(page)} の番号を入力してください。")


def _select_folder(group_id: str) -> str:
    """フォルダを選択して名前を返す。不要なら空文字を返す。"""
    ans = input("\nKibela のフォルダを指定しますか？ [y/N]: ").strip().lower()
    if ans != "y":
        return ""

    folders = kibela_mod._list_folders(group_id)
    if not folders:
        print("フォルダが見つかりません。フォルダなしで続行します。")
        return ""

    total = len(folders)
    offset = 0

    while True:
        page = folders[offset : offset + PAGE_SIZE]
        end = offset + len(page)

        print(f"\nフォルダ一覧（{offset + 1}〜{end} 件目 / 全 {total} 件）:")
        print("  0. フォルダを使わない")
        for i, item in enumerate(page, start=1):
            print(f"{i:3}. {item['name']}")

        has_next = end < total
        if has_next:
            print(f"{len(page) + 1:3}. 次の {PAGE_SIZE} 件を表示")

        try:
            raw = input("\n番号を選んでください: ").strip()
            choice = int(raw)
        except (ValueError, EOFError):
            print("数字を入力してください。")
            continue

        if choice == 0:
            return ""

        if has_next and choice == len(page) + 1:
            offset += PAGE_SIZE
            continue

        if 1 <= choice <= len(page):
            return page[choice - 1]["name"]

        print(f"0〜{len(page)} の番号を入力してください。")


def main() -> None:
    print("=== プロジェクトセットアップ ===\n")

    # プロジェクト名
    while True:
        slug = input(
            "プロジェクト名を入力してください（日本語可）\n"
            "※ このリポジトリ内での管理名です。Asana ボード名や Kibela フォルダ名に合わせると分かりやすいです\n"
            "> "
        ).strip()
        if slug:
            break
        print("入力してください。")

    # Asana プロジェクト選択
    print("\nAsana プロジェクト一覧を取得中...")
    try:
        asana_projects = asana_mod._list_projects()
    except Exception as exc:
        print(f"エラー: Asana プロジェクトの取得に失敗しました — {exc}", file=sys.stderr)
        sys.exit(1)
    if not asana_projects:
        print("エラー: Asana プロジェクトが見つかりません。", file=sys.stderr)
        sys.exit(1)
    asana = _paginated_select(asana_projects, "name", "Asana プロジェクト一覧")

    # Kibela グループ選択
    print("\nKibela グループ一覧を取得中...")
    try:
        kibela_groups = kibela_mod._list_groups()
    except Exception as exc:
        print(f"エラー: Kibela グループの取得に失敗しました — {exc}", file=sys.stderr)
        sys.exit(1)
    if not kibela_groups:
        print("エラー: Kibela グループが見つかりません。", file=sys.stderr)
        sys.exit(1)
    group = _paginated_select(kibela_groups, "name", "Kibela グループ一覧")

    # Kibela フォルダ選択
    try:
        folder = _select_folder(group["id"])
    except Exception as exc:
        print(f"エラー: Kibela フォルダの取得に失敗しました — {exc}", file=sys.stderr)
        sys.exit(1)

    # KIBELA_TEAM 取得（dotenv は kibela_mod の import 時に読み込み済み）
    kibela_team = os.environ.get("KIBELA_TEAM", "").strip()
    if not kibela_team:
        print("エラー: .env に KIBELA_TEAM が設定されていません。", file=sys.stderr)
        sys.exit(1)

    # config.yml 生成
    project_dir = _REPO_ROOT / "projects" / slug
    project_dir.mkdir(parents=True, exist_ok=True)

    config_path = project_dir / "config.yml"
    config_path.write_text(
        f"name: {_yaml_str(asana['name'])}\n"
        f"asana:\n"
        f"  project_id: {_yaml_str(asana['gid'])}\n"
        f"  project_url: {_yaml_str('https://app.asana.com/0/' + asana['gid'])}\n"
        f"kibela:\n"
        f"  group_id: {_yaml_str(group['id'])}\n"
        f"  group_url: {_yaml_str('https://' + kibela_team + '.kibe.la/groups')}\n"
        f"  folder: {_yaml_str(folder)}\n",
        encoding="utf-8",
    )

    print(f"\nセットアップ完了: {config_path}")
    print("/create-issue を起動して壁打ちを始めてください。")


if __name__ == "__main__":
    main()
