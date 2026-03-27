"""テスト用ユーティリティ。サブプロセス呼び出しと結果検証を共通化する。"""

import json
import os
import subprocess
import time
from typing import Any

from tests.config import ASANA_SCRIPT, KIBELA_SCRIPT, REPO_ROOT

_UV_BASE = ["uv", "run", "--with", "python-dotenv"]

# API 呼び出し間の最小間隔（秒）。TEST_API_INTERVAL=0 で無効化。
_INTERVAL = float(os.environ.get("TEST_API_INTERVAL", "0.3"))
_last_call: dict[str, float] = {}


def _wait(service: str) -> None:
    """前回呼び出しから _INTERVAL 秒未満の場合だけ sleep する。"""
    if _INTERVAL <= 0:
        return
    now = time.monotonic()
    elapsed = now - _last_call.get(service, 0.0)
    if elapsed < _INTERVAL:
        time.sleep(_INTERVAL - elapsed)
    _last_call[service] = time.monotonic()


def run_asana(args: list[str], env: dict | None = None) -> subprocess.CompletedProcess:
    """asana.py をサブプロセスで実行して CompletedProcess を返す。"""
    _wait("asana")
    cmd = [*_UV_BASE, "python", str(ASANA_SCRIPT), *args]
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
        timeout=30,
        env=env,
    )


def run_kibela(args: list[str], env: dict | None = None) -> subprocess.CompletedProcess:
    """kibela.py をサブプロセスで実行して CompletedProcess を返す。"""
    _wait("kibela")
    cmd = [*_UV_BASE, "python", str(KIBELA_SCRIPT), *args]
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
        timeout=30,
        env=env,
    )


def parse_json_output(result: subprocess.CompletedProcess) -> Any:
    """stdout を JSON パースして返す。失敗時は AssertionError を送出する。"""
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as e:
        raise AssertionError(
            f"stdout が JSON ではありません: {e}\nstdout: {result.stdout!r}\nstderr: {result.stderr!r}"
        ) from e


def assert_success(result: subprocess.CompletedProcess) -> None:
    """returncode == 0 を検証する。"""
    assert result.returncode == 0, (
        f"終了コード {result.returncode}（正常終了を期待）\nstdout: {result.stdout!r}\nstderr: {result.stderr!r}"
    )


def assert_failure(result: subprocess.CompletedProcess) -> None:
    """returncode != 0 を検証する。"""
    assert result.returncode != 0, (
        f"終了コード 0（エラー終了を期待）\nstdout: {result.stdout!r}\nstderr: {result.stderr!r}"
    )
