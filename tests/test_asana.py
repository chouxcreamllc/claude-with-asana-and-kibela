"""asana.py の全サブコマンドをテストする。"""

import os

import pytest

from tests.config import ASANA_TEST_PROJECT_GID, MULTILINE_MARKDOWN
from tests.helpers import assert_failure, assert_success, parse_json_output, run_asana


class TestAsanaListProjects:
    """list-projects サブコマンドのテスト（GET のみ・副作用なし）。"""

    @pytest.mark.readonly
    def test_returns_valid_project_list(self):
        """正常終了し、gid・name を持つプロジェクト一覧を JSON 配列で返す。"""
        result = run_asana(["list-projects"])
        assert_success(result)
        data = parse_json_output(result)
        assert isinstance(data, list), f"JSON 配列を期待しましたが {type(data)} が返りました"
        assert len(data) > 0, "プロジェクトが 1 件以上存在することを期待します"
        for item in data:
            assert "gid" in item, f"gid キーがありません: {item}"
            assert "name" in item, f"name キーがありません: {item}"


class TestAsanaCreateTask:
    """create-task サブコマンドのテスト。ASANA_TEST_PROJECT_GID にのみ書き込む。"""

    def test_returns_gid_and_url(self, asana_test_task):
        assert "gid" in asana_test_task, f"gid キーがありません: {asana_test_task}"
        assert "url" in asana_test_task, f"url キーがありません: {asana_test_task}"
        assert asana_test_task["gid"], "gid が空です"

    def test_url_contains_project_gid(self, asana_test_task):
        assert ASANA_TEST_PROJECT_GID in asana_test_task["url"], (
            f"URL にテストプロジェクト GID が含まれていません: {asana_test_task['url']}"
        )

    def test_missing_description_file_exits_with_error(self):
        result = run_asana(
            [
                "create-task",
                "--project",
                ASANA_TEST_PROJECT_GID,
                "--title",
                "[TEST] 存在しないファイルのテスト",
                "--description-file",
                "/nonexistent/path/description.txt",
            ]
        )
        assert_failure(result)

    def test_missing_required_args_exits_with_error(self):
        result = run_asana(["create-task"])
        assert_failure(result)


class TestAsanaListSubtasks:
    """list-subtasks サブコマンドのテスト。"""

    @pytest.mark.readonly
    def test_returns_valid_subtask_list(self, asana_test_task, asana_test_subtask):
        """正常終了し、gid・name を持つサブタスク一覧を返す。作成済みサブタスクが含まれることも確認。"""
        result = run_asana(["list-subtasks", "--task", asana_test_task["gid"]])
        assert_success(result)
        data = parse_json_output(result)
        assert isinstance(data, list), f"JSON 配列を期待しましたが {type(data)} が返りました"
        assert len(data) > 0, "サブタスクが 1 件以上存在することを期待します"
        for item in data:
            assert "gid" in item, f"gid キーがありません: {item}"
            assert "name" in item, f"name キーがありません: {item}"
        gids = [item["gid"] for item in data]
        assert asana_test_subtask["gid"] in gids, (
            f"作成したサブタスク GID {asana_test_subtask['gid']} が一覧に含まれていません"
        )

    def test_missing_task_exits_with_error(self):
        result = run_asana(["list-subtasks"])
        assert_failure(result)


class TestAsanaCreateSubtask:
    """create-subtask サブコマンドのテスト。asana_test_task の GID を親として使用する。"""

    def test_creates_subtask_with_gid_and_url(self, asana_test_task, tmp_text_file):
        """サブタスクを作成し、gid・url が返却されることを確認する。"""
        desc_path = tmp_text_file("pytest による自動テスト用サブタスクです。")
        result = run_asana(
            [
                "create-subtask",
                "--parent",
                asana_test_task["gid"],
                "--title",
                "[TEST] pytest サブタスク",
                "--description-file",
                desc_path,
            ]
        )
        assert_success(result)
        data = parse_json_output(result)
        assert "gid" in data and data["gid"], f"gid が空またはありません: {data}"
        assert "url" in data, f"url キーがありません: {data}"

    def test_multiline_markdown_preserved(self, asana_test_task, tmp_text_file):
        """テーブル・見出し・リストを含む複数行マークダウンが改行込みで保持される。"""
        desc_path = tmp_text_file(MULTILINE_MARKDOWN, "subtask_md.txt")
        result = run_asana(
            [
                "create-subtask",
                "--parent",
                asana_test_task["gid"],
                "--title",
                "[TEST] pytest マルチライン検証",
                "--description-file",
                desc_path,
            ]
        )
        assert_success(result)
        data = parse_json_output(result)
        subtask_gid = data["gid"]
        # list-subtasks で取得した notes と比較
        list_result = run_asana(["list-subtasks", "--task", asana_test_task["gid"]])
        assert_success(list_result)
        subtasks = parse_json_output(list_result)
        matched = [s for s in subtasks if s["gid"] == subtask_gid]
        assert matched, f"作成したサブタスク {subtask_gid} が一覧にありません"
        assert matched[0]["notes"] == MULTILINE_MARKDOWN, (
            f"マークダウンが保持されていません:\n期待値:\n{MULTILINE_MARKDOWN!r}\n実際値:\n{matched[0]['notes']!r}"
        )

    def test_invalid_parent_exits_with_error(self, tmp_text_file):
        desc_path = tmp_text_file("テスト")
        result = run_asana(
            [
                "create-subtask",
                "--parent",
                "0000000000000000",
                "--title",
                "[TEST] 無効な親タスク",
                "--description-file",
                desc_path,
            ]
        )
        assert_failure(result)

    def test_missing_required_args_exits_with_error(self):
        result = run_asana(["create-subtask"])
        assert_failure(result)


class TestAsanaUpdateTask:
    """update-task サブコマンドのテスト。asana_test_task の GID を更新対象として使用する。"""

    def test_updates_task_and_returns_matching_gid(self, asana_test_task, tmp_text_file):
        """タスクを更新し、正常終了・gid 返却・入力 GID との一致を確認する。"""
        desc_path = tmp_text_file("pytest による更新テスト（GID 一致確認）")
        result = run_asana(
            [
                "update-task",
                "--task",
                asana_test_task["gid"],
                "--description-file",
                desc_path,
            ]
        )
        assert_success(result)
        data = parse_json_output(result)
        assert "gid" in data and data["gid"], f"gid が空またはありません: {data}"
        assert data["gid"] == asana_test_task["gid"], (
            f"返却 GID が一致しません: {data['gid']} != {asana_test_task['gid']}"
        )

    def test_multiline_markdown_preserved(self, asana_test_task, tmp_text_file):
        """テーブル・見出し・リストを含む複数行マークダウンが改行込みで保持される。"""
        desc_path = tmp_text_file(MULTILINE_MARKDOWN, "update_md.txt")
        result = run_asana(
            [
                "update-task",
                "--task",
                asana_test_task["gid"],
                "--description-file",
                desc_path,
            ]
        )
        assert_success(result)
        data = parse_json_output(result)
        assert data["notes"] == MULTILINE_MARKDOWN, (
            f"マークダウンが保持されていません:\n期待値:\n{MULTILINE_MARKDOWN!r}\n実際値:\n{data['notes']!r}"
        )

    def test_returned_notes_matches_input(self, asana_test_task, tmp_text_file):
        content = "pytest 内容検証テスト: notes が正しく保存されているか確認"
        desc_path = tmp_text_file(content)
        result = run_asana(
            [
                "update-task",
                "--task",
                asana_test_task["gid"],
                "--description-file",
                desc_path,
            ]
        )
        assert_success(result)
        data = parse_json_output(result)
        assert "notes" in data, f"notes キーがありません: {data}"
        assert data["notes"] == content, (
            f"保存された notes が一致しません:\n期待値: {content!r}\n実際値: {data['notes']!r}"
        )

    def test_updates_subtask_and_returns_matching_notes(self, asana_test_subtask, tmp_text_file):
        """サブタスクを更新し、正常終了・notes の一致を確認する。"""
        content = "pytest サブタスク内容検証テスト: notes が正しく保存されているか確認"
        desc_path = tmp_text_file(content)
        result = run_asana(
            [
                "update-task",
                "--task",
                asana_test_subtask["gid"],
                "--description-file",
                desc_path,
            ]
        )
        assert_success(result)
        data = parse_json_output(result)
        assert data.get("notes") == content, (
            f"サブタスクの notes が一致しません:\n期待値: {content!r}\n実際値: {data.get('notes')!r}"
        )

    def test_missing_description_file_exits_with_error(self, asana_test_task):
        result = run_asana(
            [
                "update-task",
                "--task",
                asana_test_task["gid"],
                "--description-file",
                "/nonexistent/path/description.txt",
            ]
        )
        assert_failure(result)

    def test_invalid_task_gid_exits_with_error(self, tmp_text_file):
        desc_path = tmp_text_file("無効な GID のテスト")
        result = run_asana(
            [
                "update-task",
                "--task",
                "0000000000000000",
                "--description-file",
                desc_path,
            ]
        )
        assert_failure(result)


@pytest.mark.unit
class TestAsanaGuardrails:
    """環境変数欠損時のガードレール動作を確認する。"""

    @pytest.mark.parametrize("env_var", ["ASANA_ACCESS_TOKEN", "ASANA_WORKSPACE_ID"])
    def test_missing_env_var_exits_with_error(self, env_var):
        env = os.environ.copy()
        env[env_var] = ""
        result = run_asana(["list-projects"], env=env)
        assert_failure(result)
        assert env_var in result.stderr, f"stderr に '{env_var}' が含まれていません: {result.stderr!r}"
