#!/usr/bin/env bash
set -euo pipefail

# 引数チェック
if [[ $# -ne 2 ]]; then
  echo "Usage: $0 <project-name> <issue-name>" >&2
  exit 1
fi

PROJECT_NAME="$1"
ISSUE_NAME="$2"

PROJECT_DIR="projects/${PROJECT_NAME}"

# プロジェクトディレクトリの存在確認
if [[ ! -d "${PROJECT_DIR}" ]]; then
  echo "エラー: プロジェクトディレクトリが存在しません: ${PROJECT_DIR}" >&2
  exit 1
fi

# issue-name を英数字・アンダースコア・ハイフン・スペースのみに絞り、スペースをハイフンに変換
# スラッシュ等パストラバーサルに使われる文字を排除する
ISSUE_NAME_SANITIZED="$(echo "${ISSUE_NAME}" | tr -cd 'A-Za-z0-9 _-' | tr ' ' '-')"
if [[ -z "${ISSUE_NAME_SANITIZED}" ]]; then
  echo "エラー: issue-name に使用できる文字（英数字・ハイフン・アンダースコア）が含まれていません: ${ISSUE_NAME}" >&2
  exit 1
fi

# ディレクトリ名を生成
TIMESTAMP="$(date +%y%m%d-%H%M)"
ISSUE_DIR_NAME="${TIMESTAMP}-${ISSUE_NAME_SANITIZED}"

ISSUE_PATH="${PROJECT_DIR}/${ISSUE_DIR_NAME}"

# issue ディレクトリと session.md を作成
mkdir -p "${ISSUE_PATH}"
touch "${ISSUE_PATH}/session.md"

# 作成したパスを stdout に出力
echo "${ISSUE_PATH}"
