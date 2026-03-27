# API エンドポイント

このシステムが実装した外部 API の一覧と、設計時に参照したドキュメントをまとめた資料。

---

## 実装済みエンドポイント

### Asana REST API

ベース URL: `https://app.asana.com/api/1.0`
認証: `Authorization: Bearer {ASANA_ACCESS_TOKEN}`

| サブコマンド | メソッド | パス | 用途 |
|-------------|----------|------|------|
| *(check-connection)* | GET | `/users/me` | 認証確認・ログインユーザー取得 |
| `list-projects` | GET | `/projects?workspace={gid}` | プロジェクト一覧取得 |
| `create-task` | POST | `/tasks` | メインチケット作成 |
| `create-subtask` | POST | `/tasks/{gid}/subtasks` | サブタスク作成 |
| `update-task` | PUT | `/tasks/{gid}` | タスクの説明文を更新 |

**禁止操作（実装しない・呼ばない）:**

| メソッド | パス | 理由 |
|----------|------|------|
| DELETE | `/tasks/{gid}` | タスク削除禁止 |
| PUT | `/tasks/{gid}` に `completed: true` | タスク完了マーク禁止 |

---

### Kibela GraphQL API

エンドポイント: `https://{KIBELA_TEAM}.kibe.la/api/v1`（POST のみ）
認証: `Authorization: Bearer {KIBELA_ACCESS_TOKEN}`

| サブコマンド | 種別 | 操作名 | 用途 |
|-------------|------|--------|------|
| *(check-connection)* | Query | `currentUser` | 認証確認・ログインユーザー取得 |
| `list-groups` | Query | `groups` | グループ一覧取得 |
| `create-note` | Mutation | `createNote` | ドキュメント作成 |
| `update-note` | Mutation | `updateNote` | ドキュメント更新 |

**禁止操作（実装しない・呼ばない）:**

| 種別 | 操作名 | 理由 |
|------|--------|------|
| Mutation | `deleteNote` | ドキュメント削除禁止 |
| Mutation | `archiveNote` | ドキュメントアーカイブ禁止 |

---

## 参照ドキュメント

### Asana

| ドキュメント | URL |
|-------------|-----|
| API ドキュメント（トップ） | https://developers.asana.com/docs |
| レートリミット | https://developers.asana.com/docs/rate-limits |
| ページネーション | https://developers.asana.com/docs/pagination |

### Kibela

| ドキュメント | URL |
|-------------|-----|
| API v1 ドキュメント（GitHub） | https://github.com/kibela/kibela-api-v1-document |
| GraphQL スキーマ | https://github.com/kibela/kibela-api-v1-document/blob/master/schema.graphql |
| インタラクティブコンソール（要ログイン） | https://my.kibe.la/api/console |

---

## API 仕様メモ

### Asana レートリミット

| プラン | リクエスト数 |
|--------|------------|
| 有料 | 1,500 req/分 |
| 無料 | 150 req/分 |
| 検索 API（別枠） | 60 req/分 |
| 並列 GET | 最大 50 同時 |
| 並列 POST/PUT/DELETE | 最大 15 同時 |

超過時: HTTP 429 + `Retry-After` ヘッダー（秒数）

### Kibela レートリミット（コストベース）

| 項目 | 制限 |
|------|------|
| リクエスト数 | 10 req/秒 |
| 1リクエストのコスト上限 | 10,000 cost |
| ユーザー予算 | 300,000 cost/時 |
| チーム予算 | 3,000,000 cost/時 |

GraphQL フィールド 1 つ = 1 cost（基本）。全文検索・`contentHtml` は高コスト。
予算は 1ms あたり 1 cost で回復。

| エラーコード | 意味 | 対処 |
|-------------|------|------|
| `REQUEST_LIMIT_EXCEEDED` | 1リクエストのコスト超過 | HTTP 200 で返る。クエリを分割する |
| `TOKEN_BUDGET_EXHAUSTED` | ユーザー予算超過 | `errors.extensions.waitMilliseconds` 分待機 |
| `TEAM_BUDGET_EXHAUSTED` | チーム予算超過 | 同上 |

> 制限値は予告なく変更される場合があると公式に明記されている。

### Kibela `createNote` 必須フィールド

```graphql
mutation CreateNote($input: CreateNoteInput!) {
  createNote(input: $input) { note { id url } }
}
# 必須: title, content, coediting (Boolean!), groupIds ([ID!]!)
```

### Kibela `updateNote` の仕様

楽観的ロック方式。`baseNote`（更新前の内容）と `newNote`（更新後の内容）を両方渡す必要がある。

```graphql
mutation UpdateNote($input: UpdateNoteInput!) {
  updateNote(input: $input) { note { id } }
}
# 必須: id (ID!), baseNote (NoteInput!), newNote (NoteInput!), draft (Boolean)
# NoteInput: title, content, groupIds ([ID!]!), coediting (Boolean!), folders (オプション)
```
