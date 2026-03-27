# セットアップ手順

## 前提条件

以下がすべて満たされていることを確認してください。

- Claude Code がインストールされていること
- Python 3.11 以上（確認・インストール方法は後述）
- `uv` がインストールされていること（インストール方法は後述）
- Asana のパーソナルアクセストークンを持っていること
- Kibela のアクセストークンを持っていること

---

## 0. Python と uv のセットアップ

### Python のバージョン確認

```bash
python3 --version
```

`Python 3.11.x` 以上が表示されれば問題ありません。

**3.11 未満または `command not found` の場合:**

```bash
# Homebrew でインストール（推奨）
brew install python@3.11

# インストール確認
python3 --version
```

Homebrew が入っていない場合は先に [https://brew.sh](https://brew.sh) からインストールしてください。

---

### uv のインストール

```bash
# 公式インストーラー（推奨）
curl -LsSf https://astral.sh/uv/install.sh | sh

# または Homebrew
brew install uv
```

インストール後、ターミナルを再起動して確認します。

```bash
uv --version
```

---

## 1. インストール

リポジトリをクローンします。

```bash
git clone {リポジトリURL}
cd claude-with-asana-and-kibela
```

スクリプトに実行権限を付与します。

```bash
chmod +x scripts/select-project.sh scripts/create-issue.sh
```

---

## 2. 環境変数の設定

`.env.example` をコピーして `.env` を作成します。

```bash
cp .env.example .env
```

`.env` を編集して各値を設定します。

```
ASANA_ACCESS_TOKEN=your_asana_personal_access_token
ASANA_WORKSPACE_ID=your_asana_workspace_id
KIBELA_ACCESS_TOKEN=your_kibela_access_token
KIBELA_TEAM=your-team-name   # {team}.kibe.la の team 部分
```

`ASANA_WORKSPACE_ID` は**必須**です。未設定の場合、スクリプトはエラーで停止します。誤ったワークスペースへの情報送信を防ぐため、自動検出は行いません。

Workspace ID の確認方法: Asana にログインした状態で `https://app.asana.com/api/1.0/users/me?opt_fields=workspaces` にアクセスすると `workspaces[].gid` として確認できます。

各トークンの取得方法:

- **Asana**: [アカウント設定] → [アプリ] → [パーソナルアクセストークン] で発行
- **Kibela**: [設定] → [個人用アクセストークン] で発行

---

## 3. Python 依存パッケージの確認

スクリプトは `uv run --with python-dotenv` で実行するため、事前インストールは不要です。
動作確認したい場合は以下を実行してください。

```bash
uv run --with python-dotenv python scripts/asana.py list-projects
uv run --with python-dotenv python scripts/kibela.py list-groups
```

---

## 4. Claude Code へのスキル登録

`skills/` ディレクトリのスキルファイルは、Claude Code で `/project-setup` や `/create-issue` と入力すると自動的に読み込まれます。

追加設定なしで使えます。

---

## 5. 初回セットアップ（プロジェクト登録）

Claude Code を起動して、このリポジトリのディレクトリで以下を実行します。

```
/project-setup
```

画面の指示に従って Asana ボードと Kibela グループを選択すると、`projects/{name}/config.yml` が生成されます。

---

## 6. 疎通確認

環境変数の設定が完了したら、Claude Code で以下を実行して接続を確認します。

```
/check-connection
```

Asana・Kibela 両方の接続が確認できれば準備完了です。

---

## 利用可能なスキル

| スキル | 説明 |
|--------|------|
| `/check-connection` | Asana・Kibela への疎通確認（セットアップ後に最初に実行） |
| `/project-setup` | 新しい Asana ボードをプロジェクトとして登録する（初回のみ） |
| `/create-issue` | 壁打ち → 要件整理 → Asana チケット + Kibela ドキュメントの一括作成 |

---

## 補足

- `.env` は `.gitignore` に含まれているため、誤ってコミットされません。
- Python スクリプトは標準ライブラリ + `python-dotenv` のみ使用しているため、依存関係は最小限です。

---

## 参考: ID の確認方法

> `config.yml` に ID を直接記入する必要があるときに参照してください。

### Asana プロジェクト ID（GID）

Asana のプロジェクト URL から確認できます:

```
https://app.asana.com/0/{PROJECT_GID}/list
                        ↑ここが GID
```

またはコマンドで一覧取得:

```bash
uv run --with python-dotenv python scripts/asana.py list-projects
```

### Kibela グループ ID

コマンドで一覧取得（`id` 列が GraphQL API で使う opaque ID）:

```bash
uv run --with python-dotenv python scripts/kibela.py list-groups
```

出力例:
```json
[{"id": "R3JvdXAvMzIzMw", "name": "開発チーム"}, ...]
```

この `id` をそのまま `config.yml` の `group_id` に設定してください。
