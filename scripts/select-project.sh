#!/usr/bin/env bash
# projects/ 以下のプロジェクト一覧を表示してユーザーに選ばせ、選択結果を stdout に返す

PROJECTS_DIR="projects"

# _template を除いたディレクトリ一覧を取得
mapfile -t projects < <(
  find "$PROJECTS_DIR" -mindepth 1 -maxdepth 1 -type d \
    ! -name '_template' \
    -exec basename {} \; | sort
)

count=${#projects[@]}

# 0件: エラー終了
if [ "$count" -eq 0 ]; then
  echo "エラー: $PROJECTS_DIR にプロジェクトが見つかりません（_template を除く）" >&2
  exit 1
fi

# 1件: 自動選択
if [ "$count" -eq 1 ]; then
  echo "${projects[0]}"
  exit 0
fi

# 複数件: 選択プロンプト
while true; do
  echo "プロジェクトを選択してください:" >&2
  for i in "${!projects[@]}"; do
    echo "  $((i + 1))) ${projects[$i]}" >&2
  done
  printf "番号を入力 [1-%d]: " "$count" >&2

  read -r input

  # 数字かどうか確認
  if ! [[ "$input" =~ ^[0-9]+$ ]]; then
    echo "無効な入力です。数字を入力してください。" >&2
    continue
  fi

  # 範囲チェック
  if [ "$input" -lt 1 ] || [ "$input" -gt "$count" ]; then
    echo "範囲外です。1 から $count の数字を入力してください。" >&2
    continue
  fi

  echo "${projects[$((input - 1))]}"
  exit 0
done
