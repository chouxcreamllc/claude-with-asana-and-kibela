# アーキテクチャ設計

Claude がオーケストレーターとして振る舞い、deterministic な操作はスクリプトに委譲するパターンB を採用。

---

## 役割分担

```
[ユーザー]
    ↕ 会話
[Claude（スキル実行中）]
    ├── 壁打き・要件整理・ドラフト生成
    ├── Bash ツールでスクリプトを呼び出す
    │       ├── scripts/select-project.sh   ← プロジェクト選択
    │       ├── scripts/create-issue.sh     ← issue ディレクトリ作成
    │       ├── scripts/asana.py            ← Asana API
    │       └── scripts/kibela.py           ← Kibela API
    └── Read / Write ツールで session.md / asana.md / kibela.md を操作
```

---

## スクリプト仕様

### `scripts/select-project.sh`

`projects/` 以下のプロジェクト一覧を番号付きで表示し、ユーザーに選択させる。

**引数:** なし

**動作:**
1. `projects/` 直下のディレクトリを列挙（`_template` は除外）
2. 番号付き一覧を表示してユーザー入力を待つ
3. 選択されたプロジェクト名を標準出力に返す

**出力例（stdout）:**
```
my-project
```

**終了コード:**
- `0`: 正常
- `1`: キャンセル / projects/ が空 / エラー

---

### `scripts/create-issue.sh`

issue ディレクトリを作成して `session.md` を初期化する。

**引数:** `<project-name> <issue-name>`

**動作:**
1. 現在時刻から `YYMMDD-HHMM` を生成
2. `projects/{project-name}/YYMMDD-HHMM-{issue-name}/` を作成
3. 空の `session.md` を配置

**出力例（stdout）:**
```
projects/my-project/260327-1430-elasticsearch-search
```

**終了コード:**
- `0`: 正常
- `1`: プロジェクトディレクトリが存在しない / 作成失敗

---

### `scripts/asana.py`

Asana REST API のラッパー。標準入出力で Claude と連携する。

**実行形式:** `python scripts/asana.py <action> [options]`

**環境変数:** `ASANA_ACCESS_TOKEN`（`.env` から読み込む）

#### actions

| action | 説明 |
|--------|------|
| `list-projects` | ワークスペース内のプロジェクト一覧を返す |
| `create-task` | メインチケットを作成する |
| `create-subtask` | サブタスクを作成する |
| `update-task` | タスクの Description を更新する（Kibela URL 貼り付け用） |

#### `list-projects`

```bash
python scripts/asana.py list-projects
```

stdout（JSON）:
```json
[
  {"gid": "123456789", "name": "プロジェクトA"},
  {"gid": "987654321", "name": "プロジェクトB"}
]
```

#### `create-task`

```bash
python scripts/asana.py create-task \
  --project GID \
  --title "タスクタイトル" \
  --description-file path/to/asana.md
```

stdout（JSON）:
```json
{"gid": "111222333", "url": "https://app.asana.com/0/.../111222333"}
```

#### `create-subtask`

```bash
python scripts/asana.py create-subtask \
  --parent GID \
  --title "[調査/コード] 現状の実装を把握する" \
  --description "## 見積もり\n| | SP |\n|---|---|\n| 通常 | 3 |\n| AI | 1 |"
```

stdout（JSON）:
```json
{"gid": "444555666", "url": "https://app.asana.com/0/.../444555666"}
```

#### `update-task`

```bash
python scripts/asana.py update-task \
  --task GID \
  --description-file path/to/asana.md
```

stdout（JSON）:
```json
{"gid": "111222333"}
```

**エラー時（共通）:**
- stderr にエラーメッセージを出力
- 終了コード `1`
- stdout には何も出力しない

---

### `scripts/kibela.py`

Kibela GraphQL API のラッパー。

**実行形式:** `python scripts/kibela.py <action> [options]`

**環境変数:** `KIBELA_ACCESS_TOKEN`, `KIBELA_TEAM`（`.env` から読み込む）

#### actions

| action | 説明 |
|--------|------|
| `list-groups` | グループ一覧を返す |
| `create-note` | ドキュメントを作成する |
| `update-note` | ドキュメントを更新する |

#### `list-groups`

```bash
python scripts/kibela.py list-groups
```

stdout（JSON）:
```json
[
  {"id": "group-abc", "name": "チームA"},
  {"id": "group-def", "name": "チームB"}
]
```

#### `create-note`

```bash
python scripts/kibela.py create-note \
  --group-id "group-abc" \
  --title "Elasticsearch で検索パフォーマンスを改善する" \
  --body-file path/to/kibela.md \
  [--folder "フォルダ名"]
```

stdout（JSON）:
```json
{"id": "note-xyz", "url": "https://your-team.kibe.la/notes/xyz"}
```

#### `update-note`

```bash
python scripts/kibela.py update-note \
  --note-id "note-xyz" \
  --body-file path/to/kibela.md
```

stdout（JSON）:
```json
{"id": "note-xyz"}
```

**エラー時（共通）:**
- stderr にエラーメッセージを出力
- 終了コード `1`
- stdout には何も出力しない

---

## Claude からの呼び出し方（スキルファイル内の記述例）

```markdown
# プロジェクト選択
プロジェクトを選択するため、以下を実行してください:
```bash
bash scripts/select-project.sh
```
出力されたプロジェクト名を使って次のステップに進む。

# issue ディレクトリ作成
```bash
bash scripts/create-issue.sh {project-name} {issue-name}
```
出力されたパスを `ISSUE_DIR` として記録する。

# Kibela ドキュメント作成
```bash
python scripts/kibela.py create-note \
  --group-id "{group_id}" \
  --title "{issue_name}" \
  --body-file "{ISSUE_DIR}/kibela.md"
```
出力の `url` を `KIBELA_URL` として記録する。

# Asana メインチケット作成
```bash
python scripts/asana.py create-task \
  --project "{project_gid}" \
  --title "{issue_name}" \
  --description-file "{ISSUE_DIR}/asana.md"
```
出力の `gid` を `MAIN_TASK_GID` として記録する。
```

---

## エラーハンドリング方針

- スクリプトが終了コード `1` を返した場合、Claude は処理を止めてユーザーに報告する
- 自動リトライは1回のみ（再失敗したら手動対応を促す）
- 作成済みリソースの URL は必ず表示する（部分完了を伝える）
