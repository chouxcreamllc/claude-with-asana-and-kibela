---
description: Asana と Kibela への疎通確認を行う
allowed-tools: Bash
---

以下のコマンドを実行して疎通確認を行う。

```bash
uv run --with python-dotenv python scripts/check-connection.py
```

出力を確認し、以下のように対応する。

**全て OK の場合**: 「疎通確認 OK」と伝える。

**エラーがある場合**: エラーの内容を読み取り、原因と対処法を日本語で説明する。よくある原因の例:

- `ASANA_ACCESS_TOKEN が未設定` → `.env` にトークンが書かれていない
- `ASANA_WORKSPACE_ID が未設定` → `.env` に Workspace ID が書かれていない
- `HTTP 401` → トークンが無効または期限切れ。Asana / Kibela の設定画面で再発行が必要
- `HTTP 403` → 権限不足。トークンに必要なスコープが付与されていない可能性がある
- `HTTP 404` → エンドポイントまたはチーム名が誤っている。`KIBELA_TEAM` の値を確認する
- `接続失敗` → ネットワーク接続を確認する
- `GraphQL エラー` → Kibela のトークンが無効か、クエリが拒否されている
