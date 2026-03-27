"""kibela.py の全サブコマンドをテストする。"""

import os

import pytest

from tests.config import KIBELA_TEST_GROUP_ID, MULTILINE_MARKDOWN
from tests.helpers import assert_failure, assert_success, parse_json_output, run_kibela


class TestKibelaListGroups:
    """list-groups サブコマンドのテスト（GET のみ・副作用なし）。"""

    @pytest.mark.readonly
    def test_returns_valid_group_list(self):
        """正常終了し、id と name を持つオブジェクトの JSON 配列を返す。"""
        result = run_kibela(["list-groups"])
        assert_success(result)
        data = parse_json_output(result)
        assert isinstance(data, list), f"JSON 配列を期待しましたが {type(data)} が返りました"
        assert len(data) > 0, "グループが 1 件以上存在することを期待します"
        for item in data:
            assert "id" in item, f"id キーがありません: {item}"
            assert "name" in item, f"name キーがありません: {item}"


class TestKibelaListFolders:
    """list-folders サブコマンドのテスト（GET のみ・副作用なし）。"""

    @pytest.mark.readonly
    def test_returns_valid_folder_list(self):
        """正常終了し、id と name を持つオブジェクトの JSON 配列を返す。"""
        result = run_kibela(["list-folders", "--group-id", KIBELA_TEST_GROUP_ID])
        assert_success(result)
        data = parse_json_output(result)
        assert isinstance(data, list), f"JSON 配列を期待しましたが {type(data)} が返りました"
        for item in data:
            assert "id" in item, f"id キーがありません: {item}"
            assert "name" in item, f"name キーがありません: {item}"

    def test_missing_group_id_exits_with_error(self):
        result = run_kibela(["list-folders"])
        assert_failure(result)


class TestKibelaCreateNote:
    """create-note サブコマンドのテスト。KIBELA_TEST_GROUP_ID にのみ書き込む。"""

    def test_returns_id_and_url(self, kibela_test_note):
        """フィクスチャ経由で作成済みのノートに id, url が含まれることを検証する。"""
        assert "id" in kibela_test_note, f"id キーがありません: {kibela_test_note}"
        assert kibela_test_note["id"], "id が空です"
        assert "url" in kibela_test_note, f"url キーがありません: {kibela_test_note}"
        assert "kibe.la" in kibela_test_note["url"], f"URL が kibe.la ドメインではありません: {kibela_test_note['url']}"

    def test_missing_body_file_exits_with_error(self):
        result = run_kibela(
            [
                "create-note",
                "--group-id",
                KIBELA_TEST_GROUP_ID,
                "--title",
                "[TEST] 存在しないファイルのテスト",
                "--body-file",
                "/nonexistent/path/body.md",
            ]
        )
        assert_failure(result)

    def test_missing_required_args_exits_with_error(self):
        result = run_kibela(["create-note"])
        assert_failure(result)


class TestKibelaUpdateNote:
    """update-note サブコマンドのテスト。kibela_test_note の ID を更新対象として使用する。"""

    def test_updates_note_and_returns_matching_id(self, kibela_test_note, tmp_text_file):
        """正常終了し、返却された id が入力と一致することを検証する。"""
        body_path = tmp_text_file("pytest による更新テスト（統合）", "update_combined.md")
        result = run_kibela(
            [
                "update-note",
                "--note-id",
                kibela_test_note["id"],
                "--body-file",
                body_path,
            ]
        )
        assert_success(result)
        data = parse_json_output(result)
        assert "id" in data and data["id"], f"id が空またはありません: {data}"
        assert data["id"] == kibela_test_note["id"], f"返却 ID が一致しません: {data['id']} != {kibela_test_note['id']}"

    def test_returned_content_matches_input(self, kibela_test_note, tmp_text_file):
        content = "pytest 内容検証テスト: content が正しく保存されているか確認"
        body_path = tmp_text_file(content, "verify_content.md")
        result = run_kibela(
            [
                "update-note",
                "--note-id",
                kibela_test_note["id"],
                "--body-file",
                body_path,
            ]
        )
        assert_success(result)
        data = parse_json_output(result)
        assert "content" in data, f"content キーがありません: {data}"
        assert data["content"].strip() == content, (
            f"保存された content が一致しません:\n期待値: {content!r}\n実際値: {data['content'].strip()!r}"
        )

    def test_multiline_markdown_preserved(self, kibela_test_note, tmp_text_file):
        """テーブル・見出し・リストを含む複数行マークダウンが改行込みで保持される。"""
        body_path = tmp_text_file(MULTILINE_MARKDOWN, "update_md.md")
        result = run_kibela(
            [
                "update-note",
                "--note-id",
                kibela_test_note["id"],
                "--body-file",
                body_path,
            ]
        )
        assert_success(result)
        data = parse_json_output(result)
        assert data["content"].strip() == MULTILINE_MARKDOWN, (
            f"マークダウンが保持されていません:\n期待値:\n{MULTILINE_MARKDOWN!r}\n実際値:\n{data['content'].strip()!r}"
        )

    def test_content_changes_on_second_update(self, kibela_test_note, tmp_text_file):
        first_content = "pytest 2回更新テスト: 1回目"
        second_content = "pytest 2回更新テスト: 2回目（異なる内容）"

        first_result = run_kibela(
            [
                "update-note",
                "--note-id",
                kibela_test_note["id"],
                "--body-file",
                tmp_text_file(first_content, "update_first.md"),
            ]
        )
        assert_success(first_result)
        result = run_kibela(
            [
                "update-note",
                "--note-id",
                kibela_test_note["id"],
                "--body-file",
                tmp_text_file(second_content, "update_second.md"),
            ]
        )
        assert_success(result)
        data = parse_json_output(result)
        assert data["content"].strip() == second_content, (
            f"2回目の更新が反映されていません:\n期待値: {second_content!r}\n実際値: {data['content'].strip()!r}"
        )

    def test_missing_body_file_exits_with_error(self, kibela_test_note):
        result = run_kibela(
            [
                "update-note",
                "--note-id",
                kibela_test_note["id"],
                "--body-file",
                "/nonexistent/path/body.md",
            ]
        )
        assert_failure(result)

    def test_invalid_note_id_exits_with_error(self, tmp_text_file):
        body_path = tmp_text_file("無効な ID のテスト", "invalid.md")
        result = run_kibela(
            [
                "update-note",
                "--note-id",
                "invalid-note-id-000",
                "--body-file",
                body_path,
            ]
        )
        assert_failure(result)


@pytest.mark.unit
class TestKibelaGuardrails:
    """環境変数欠損時のガードレール動作を確認する。"""

    @pytest.mark.parametrize("env_var", ["KIBELA_ACCESS_TOKEN", "KIBELA_TEAM"])
    def test_missing_env_var_exits_with_error(self, env_var):
        """必須環境変数が空のとき、エラー終了し stderr に変数名を含む。"""
        env = os.environ.copy()
        env[env_var] = ""
        result = run_kibela(["list-groups"], env=env)
        assert_failure(result)
        assert env_var in result.stderr, f"stderr に '{env_var}' が含まれていません: {result.stderr!r}"
