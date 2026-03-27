"""テスト定数。値は .env で設定する。"""

import os
from pathlib import Path

from dotenv import load_dotenv

# リポジトリルートの .env を読み込む
REPO_ROOT = Path(__file__).parent.parent
load_dotenv(REPO_ROOT / ".env")

# ──────────────────────────────────────────────
# スクリプトパス
# ──────────────────────────────────────────────

ASANA_SCRIPT = REPO_ROOT / "scripts" / "asana.py"
KIBELA_SCRIPT = REPO_ROOT / "scripts" / "kibela.py"

# ──────────────────────────────────────────────
# テスト専用 Asana（.env に設定する）
# ──────────────────────────────────────────────

# テスト用タスクの作成先プロジェクト GID
# 本番プロジェクトとは分離した「テスト用」ボードを指定する
ASANA_TEST_PROJECT_GID: str = os.environ.get("TEST_ASANA_PROJECT_GID", "")

# テスト用タスクのタイトルプレフィックス（目視で識別・手動削除に使う）
ASANA_TEST_TASK_TITLE_PREFIX: str = "[TEST]"

# ──────────────────────────────────────────────
# テスト専用 Kibela（.env に設定する）
# ──────────────────────────────────────────────

# テスト用ノートの作成先グループ ID（GraphQL の opaque ID）
# kibela.py list-groups で確認できる
KIBELA_TEST_GROUP_ID: str = os.environ.get("TEST_KIBELA_GROUP_ID", "")

# テスト用ノートを格納するフォルダ名（空文字でフォルダなし）
KIBELA_TEST_FOLDER: str | None = os.environ.get("TEST_KIBELA_FOLDER", "テスト自動作成") or None

# テスト用ノートのタイトルプレフィックス
KIBELA_TEST_NOTE_TITLE_PREFIX: str = "[TEST]"

# ──────────────────────────────────────────────
# マルチラインマークダウン（内容保持テスト用）
# ──────────────────────────────────────────────

# 実際のスキルが生成するサブタスク説明文に準拠したフォーマット
MULTILINE_MARKDOWN: str = """\
## 見積もり
| | SP |
|---|---|
| 通常工数 | 2 |
| AI工数 | 1 |
| SP根拠 | 画面1つ、API変更なし |

## 作業内容
- 設定画面のUIを実装する
- バリデーションロジックを追加する
- 既存コンポーネントとの結合テストを書く

## 完了条件
- 設定値の保存・読み込みが動作すること
- バリデーションエラーが表示されること
- 既存の単体テストが全て通ること

## 補足
既存の設定画面コンポーネントを流用可能。
デザインは Figma の「設定画面 v2」を参照。"""
