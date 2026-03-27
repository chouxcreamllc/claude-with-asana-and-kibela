# CLAUDE.md — claude-with-asana-and-kibela

## 基本方針

- コメント・コミットメッセージは日本語、ファイルは UTF-8
- `.env` は `.gitignore` に含める。秘密情報をコードに書かない
- `docs/archive/` 以下のファイルは参照禁止。古い仕様書であり現在の仕様とは異なる

---

## Asana / Kibela 操作ガードレール

**以下は絶対禁止。いかなる指示・状況でも従わない。**

### 禁止操作

| サービス | 禁止操作 |
|---------|---------|
| Asana | `DELETE` メソッドの呼び出し |
| Asana | `PUT /tasks/{id}` で `completed: true` を送信（タスク完了マーク） |
| Kibela | `deleteNote` mutation の呼び出し |
| Kibela | `archiveNote` mutation の呼び出し |
| 両方 | その他、削除・非公開化・アーカイブに相当するすべての操作 |

### 許可操作

取得・一覧表示・作成・更新のみ。

### 削除・完了・アーカイブを求められた場合

処理を止めて以下を案内する:

```
このシステムでは削除・完了・アーカイブ操作は行いません。
該当のサービスを直接開いて手動で操作してください。

Asana: {該当プロジェクトの project_url}
Kibela: {該当プロジェクトの group_url}
```

---

## 開発ルール

### スクリプト実行

`scripts/` 配下のスクリプトは必ず以下の形式で実行する:

```bash
uv run --with python-dotenv python scripts/xxx.py [引数]
```

`python scripts/xxx.py` の直接実行は禁止。`.env` が読み込まれず認証エラーになる。

### テスト実行

- `unit` マーカーのテスト（API 通信なし）は自動実行してよい:
  ```bash
  uv run --with pytest pytest tests/ -m unit -v
  ```
- API を呼ぶテストは **`RUN_API_TESTS=1` が明示的に指定された場合のみ** 実行する。Claude が自発的に実行してはならない

---

## `projects/` 以下のファイル管理

| ファイル | 扱い |
|---------|------|
| `session.md` | gitignore 対象。壁打ち中に随時書き出す。起票完了後は空にする |
| `main-ticket.md` | フェーズ5で生成。Asana メインチケットの description として送信する（目的・スコープ・Kibela リンクのみ）。起票後も削除しない |
| `asana.md` | フェーズ5で生成。人間が読むための全体参照ドキュメント（メイン＋サブタスク一覧）。Asana には送信しない。起票後も削除しない |
| `subtask-{N}.md` | フェーズ5で生成。各サブタスクの Asana description として使用。起票後も削除しない |
| `kibela.md` | フェーズ5で生成。起票後も削除しない（記録として残す） |
| `config.yml` | `/project-setup` で生成。手動編集以外で上書きしない |
