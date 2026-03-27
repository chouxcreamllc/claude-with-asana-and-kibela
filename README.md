# claude-with-asana-and-kibela

ClaudeCode をインターフェースとして、壁打ちで要件を整理し、Asana チケットと Kibela ドキュメントを自動生成するシステム。

---

## 概念図

```mermaid
flowchart LR
    User(["あなた"])
    CC["🤖 ClaudeCode\n壁打ちパートナー"]

    subgraph Asana["Asana"]
        AT["メインチケット"]
        AS["└ サブタスク群"]
        AT --> AS
    end

    subgraph Kibela["Kibela"]
        KD["要件ドキュメント"]
    end

    User  <-->|壁打ち・承認| CC
    CC    -->|自動作成| Asana
    CC    -->|自動作成| Kibela
    AT   <-->|URL連携| KD
```

Claude が「壁打ち相手」として要件を整理し、承認後に **Asana と Kibela に同時作成** します。
アイデアを話すだけで、チケット設計・ドキュメント構成まで一気通貫で完結します。

---

## 使い方の流れ

### Step 1 — 初回のみ

```
/check-connection   ← Asana・Kibela への API 接続を確認する
```

### Step 2 — Asana・Kibela の組み合わせを追加するたびに

```bash
uv run --with python-dotenv python scripts/project_setup.py
```

対話形式で Asana ボード・Kibela グループ・フォルダを選んで `projects/{name}/config.yml` を生成する。

### Step 3 — 起票するたびに

```
/create-issue       ← 壁打ちから起票まで一気通貫
```

---

## `/create-issue` の詳細フロー

```
/create-issue
    │
    ├─ [フェーズ1] プロジェクト選択・issue 名の入力
    │       ↓
    ├─ [フェーズ2] 壁打ち（Claude が3段階で自動的に深掘り）
    │       │
    │       ├─ 段階1「探索」    ← 課題の背景・目的を自由に話す
    │       ├─ 段階2「絞り込み」 ← スコープを Claude と合意する
    │       └─ 段階3「詳細設計」 ← Must/Want 要件を1問1答で確定する
    │               ↓
    │       [レビュー] 不足情報の補完 & 批判的観点の確認
    │               ↓
    ├─ [フェーズ3] 要件の再確認（修正があった場合のみ）
    │       ↓
    ├─ [フェーズ4] チケット構成の提案 → あなたが承認する
    │       │
    │       │   【Asana】メインチケット + サブタスク（種別・見積もり付き）
    │       │   【Kibela】ドキュメント構成（ゴール/背景/リスク/要件…）
    │       ↓
    └─ [フェーズ5] 一括作成
            │
            ├─ Kibela にドキュメントを作成
            ├─ Asana にメインチケットを作成
            ├─ Asana にサブタスクを作成
            └─ メインチケットに Kibela URL を貼付
                    ↓
            ✅ Kibela URL と Asana URL が返ってくる
```

---

## ディレクトリ構造

```
projects/
└── {asana-board}/
    ├── config.yml                    # Asana・Kibela の設定
    └── {YYMMDD-HHMM-issue-name}/
        ├── session.md    # 壁打ちメモ（自動生成・gitignore 対象）
        ├── asana.md      # Asana チケットドラフト（自動生成）
        └── kibela.md     # Kibela ドキュメントドラフト（自動生成）
```

---

## スキル一覧

| スキル | タイミング | 説明 |
|--------|-----------|------|
| `/check-connection` | 初回・疎通確認 | Asana・Kibela への接続を確認する |
| `/create-issue` | 毎回 | 壁打ち → 要件整理 → Asana + Kibela の一括作成 |

---


## テスト

詳細なテスト観点は [docs/test-scenarios.md](docs/test-scenarios.md) を参照。

### API 通信なし（ユニットテスト）

```bash
uv run --with pytest pytest tests/ -m unit -v
```

### API あり（実際の Asana・Kibela に接続）

```bash
# 全テスト
RUN_API_TESTS=1 uv run --with python-dotenv --with pytest pytest tests/ -v

# 読み取りのみ（書き込みなし）
RUN_API_TESTS=1 uv run --with python-dotenv --with pytest pytest tests/ -m readonly -v

# Kibela だけ
RUN_API_TESTS=1 uv run --with python-dotenv --with pytest pytest tests/test_kibela.py -v

# Asana だけ
RUN_API_TESTS=1 uv run --with python-dotenv --with pytest pytest tests/test_asana.py -v
```

### lint / format

```bash
uv run ruff check scripts/ tests/       # lint チェック
uv run ruff format scripts/ tests/     # フォーマット（自動修正）
```

---

## スクリプトコマンド

`scripts/` 配下は `uv run --with python-dotenv python scripts/xxx.py` の形式で実行する。

### 疎通確認

```bash
# Asana・Kibela への接続確認（認証情報が正しいか確認したいときに）
uv run --with python-dotenv python scripts/check-connection.py
```

### Asana

```bash
# プロジェクト一覧（config.yml に書く project_id を調べるときに）
uv run --with python-dotenv python scripts/asana.py list-projects

# タスク作成
uv run --with python-dotenv python scripts/asana.py create-task \
  --project {PROJECT_GID} \
  --title "タスクタイトル" \
  --description-file path/to/description.md

# サブタスク作成
uv run --with python-dotenv python scripts/asana.py create-subtask \
  --parent {TASK_GID} \
  --title "サブタスクタイトル" \
  --description "サブタスクの説明"
```

### Kibela

```bash
# グループ一覧（config.yml に書く group_id を調べるときに）
uv run --with python-dotenv python scripts/kibela.py list-groups

# フォルダ一覧（グループ内のフォルダを確認するときに）
uv run --with python-dotenv python scripts/kibela.py list-folders \
  --group-id {GROUP_ID}

# ノート作成
uv run --with python-dotenv python scripts/kibela.py create-note \
  --group-id {GROUP_ID} \
  --title "ドキュメントタイトル" \
  --body-file path/to/body.md \
  --folder "フォルダ名"              # 省略可
```

---

## ドキュメント

| ドキュメント | 内容 |
|-------------|------|
| [セットアップ手順](docs/setup.md) | 環境構築・認証情報の設定 |
| [API エンドポイント](docs/api-endpoint.md) | 実装済みエンドポイント一覧・参照ドキュメント |

---

## 注意事項

削除・完了・アーカイブ操作はこのシステムでは行いません。
該当操作が必要な場合は、各サービスを直接操作してください。

- Asana: 対象プロジェクトのボードを直接開く
- Kibela: 対象グループのノートを直接開く
