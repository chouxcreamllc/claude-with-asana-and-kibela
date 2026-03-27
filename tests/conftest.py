"""pytest フィクスチャ定義と実行ガード。"""

import datetime
import os

import pytest

from tests.config import (
    ASANA_TEST_PROJECT_GID,
    ASANA_TEST_TASK_TITLE_PREFIX,
    KIBELA_TEST_FOLDER,
    KIBELA_TEST_GROUP_ID,
    KIBELA_TEST_NOTE_TITLE_PREFIX,
)
from tests.helpers import assert_success, parse_json_output, run_asana, run_kibela

# ──────────────────────────────────────────────
# ガード1: オプトイン環境変数チェック
# ──────────────────────────────────────────────

if os.environ.get("RUN_API_TESTS") != "1":
    pytest.exit(
        "\n[テスト実行ガード]\n"
        "このテストスイートは Asana・Kibela への実際の API 通信を行います。\n"
        "実行するには環境変数を設定してください:\n\n"
        "  RUN_API_TESTS=1 uv run --with python-dotenv --with pytest pytest tests/ -v\n",
        returncode=2,
    )

# ──────────────────────────────────────────────
# ガード2: config.py のプレースホルダー検出
# ──────────────────────────────────────────────

if not ASANA_TEST_PROJECT_GID or not KIBELA_TEST_GROUP_ID:
    pytest.exit(
        "\n[テスト実行ガード]\n"
        ".env にテスト用の設定が不足しています。\n"
        "以下を .env に追加してから再実行してください:\n\n"
        "  TEST_ASANA_PROJECT_GID=<テスト専用 Asana プロジェクト GID>\n"
        "  TEST_KIBELA_GROUP_ID=<テスト専用 Kibela グループ ID>\n"
        "  TEST_KIBELA_FOLDER=テスト自動作成  # 省略可\n\n"
        "Kibela グループ ID は以下で確認できます:\n"
        "  uv run --with python-dotenv python scripts/kibela.py list-groups\n",
        returncode=2,
    )


# ──────────────────────────────────────────────
# 共通フィクスチャ
# ──────────────────────────────────────────────


@pytest.fixture
def tmp_text_file(tmp_path):
    """一時テキストファイルを作成するファクトリフィクスチャ。"""

    def _make(content: str, filename: str = "body.txt") -> str:
        path = tmp_path / filename
        path.write_text(content, encoding="utf-8")
        return str(path)

    return _make


# ──────────────────────────────────────────────
# Asana: session スコープフィクスチャ
# ──────────────────────────────────────────────


@pytest.fixture(scope="session")
def asana_test_task(tmp_path_factory):
    """テスト用 Asana タスクを 1 回だけ作成し、GID と URL を返す。"""
    today = datetime.datetime.now().strftime("%Y%m%d-%H%M")
    title = f"{ASANA_TEST_TASK_TITLE_PREFIX} pytest create-task {today}"

    desc_path = tmp_path_factory.mktemp("asana") / "description.txt"
    desc_path.write_text("pytest による自動テスト用タスクです。", encoding="utf-8")

    result = run_asana(
        [
            "create-task",
            "--project",
            ASANA_TEST_PROJECT_GID,
            "--title",
            title,
            "--description-file",
            str(desc_path),
        ]
    )
    assert_success(result)
    data = parse_json_output(result)
    return data  # {"gid": "...", "url": "..."}


# ──────────────────────────────────────────────
# Asana: session スコープフィクスチャ（subtask）
# ──────────────────────────────────────────────


@pytest.fixture(scope="session")
def asana_test_subtask(asana_test_task, tmp_path_factory):
    """テスト用 Asana サブタスクを 1 回だけ作成し、GID と URL を返す。"""
    ts = datetime.datetime.now().strftime("%Y%m%d-%H%M")
    title = f"{ASANA_TEST_TASK_TITLE_PREFIX} pytest subtask {ts}"

    desc_path = tmp_path_factory.mktemp("asana_subtask") / "description.txt"
    desc_path.write_text("pytest による自動テスト用サブタスクです。", encoding="utf-8")

    result = run_asana(
        [
            "create-subtask",
            "--parent",
            asana_test_task["gid"],
            "--title",
            title,
            "--description-file",
            str(desc_path),
        ]
    )
    assert_success(result)
    data = parse_json_output(result)
    return data  # {"gid": "...", "url": "..."}


@pytest.fixture(scope="session")
def kibela_test_note(tmp_path_factory):
    """テスト用 Kibela ノートを 1 回だけ作成し、ID と URL を返す。"""
    today = datetime.datetime.now().strftime("%Y%m%d-%H%M")
    title = f"{KIBELA_TEST_NOTE_TITLE_PREFIX} pytest create-note {today}"

    body_path = tmp_path_factory.mktemp("kibela") / "body.md"
    body_path.write_text("pytest による自動テスト用ノートです。", encoding="utf-8")

    folder = KIBELA_TEST_FOLDER or "テスト自動作成"
    args = [
        "create-note",
        "--group-id",
        KIBELA_TEST_GROUP_ID,
        "--title",
        title,
        "--body-file",
        str(body_path),
        "--folder",
        folder,
    ]

    result = run_kibela(args)
    assert_success(result)
    data = parse_json_output(result)
    data["folder"] = folder
    return data  # {"id": "...", "url": "...", "folder": "..."}
