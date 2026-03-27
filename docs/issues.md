# Issues

このプロジェクトの未対応課題・改善案を管理する。

---

## #1 Asana カスタムフィールド対応

**ステータス**: 未着手

### 背景

Asana のプロジェクトには「ストーリーポイント」「カテゴリ」「優先度」等のカスタムフィールドが設定されていることがある。現在の `create-task` / `create-subtask` はこれらを一切設定できないため、作成後に手動で埋める必要がある。

### やりたいこと

`/create-issue` でタスク・サブタスクを作成する際に、プロジェクト固有のカスタムフィールドを自動的に入力できるようにする。

### 実装案

#### 1. カスタムフィールドの取得

Asana API `GET /projects/{gid}/custom_field_settings` でプロジェクトに紐づくカスタムフィールド一覧を取得できる。

レスポンス例:
```json
{
  "data": [
    {
      "custom_field": {
        "gid": "12345",
        "name": "ストーリーポイント",
        "type": "number"
      }
    },
    {
      "custom_field": {
        "gid": "67890",
        "name": "カテゴリ",
        "type": "enum",
        "enum_options": [
          {"gid": "111", "name": "バグ修正"},
          {"gid": "222", "name": "機能追加"}
        ]
      }
    }
  ]
}
```

#### 2. config.yml にフィールドマッピングを保存

`/project-setup` でプロジェクト登録時にカスタムフィールドを取得し、config.yml に保存する。

```yaml
name: "プロジェクト名"
asana:
  project_id: "1234567890"
  project_url: "https://app.asana.com/0/1234567890"
  custom_fields:               # 新規追加
    - gid: "12345"
      name: "ストーリーポイント"
      type: number
    - gid: "67890"
      name: "カテゴリ"
      type: enum
      options:
        - gid: "111"
          name: "バグ修正"
        - gid: "222"
          name: "機能追加"
kibela:
  group_id: "..."
  group_url: "..."
```

#### 3. タスク作成時にカスタムフィールドを送信

Asana API の `POST /tasks` で `custom_fields` パラメータを渡す:

```json
{
  "data": {
    "projects": ["1234567890"],
    "name": "タスク名",
    "notes": "...",
    "custom_fields": {
      "12345": 3,
      "67890": "111"
    }
  }
}
```

#### 4. スキル（SKILL.md）側の対応

- フェーズ4のチケット構成提案時に、config.yml のカスタムフィールド定義を読み、サブタスクごとに値を提案する
- enum 型は選択肢から選ぶ、number 型は値を提案する
- フェーズ5で `create-task` / `create-subtask` に `--custom-fields` オプション（JSON）を渡す

### 対象ファイル（想定）

| ファイル | 変更内容 |
|---------|---------|
| `scripts/asana.py` | `list-custom-fields` サブコマンド追加、`create-task` / `create-subtask` に `--custom-fields` オプション追加 |
| `projects/_template/config.yml` | `custom_fields` セクション追加 |
| `.claude/skills/create-issue/SKILL.md` | フェーズ4・5でカスタムフィールドを扱う手順追加 |
| `tests/test_asana.py` | カスタムフィールド関連テスト追加 |

### 参考

- https://developers.asana.com/docs/custom-fields
- https://developers.asana.com/reference/getCustomFieldSettingsForProject
