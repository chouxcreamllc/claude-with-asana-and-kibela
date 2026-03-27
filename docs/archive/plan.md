# 実装プラン: ClaudeCode × Asana × Kibela 統合チケット起票システム

## 作るもの一覧

```
scripts/
├── select-project.sh   # プロジェクト選択メニュー
├── create-issue.sh     # issue ディレクトリ作成
├── asana.py            # Asana REST API ラッパー
└── kibela.py           # Kibela GraphQL API ラッパー

skills/
├── project-setup.md    # project-setup スキル
└── 要件整理.md          # メインスキル（壁打ち→起票）
```

既存ファイル（変更不要）:
- `CLAUDE.md` — ガードレール済み
- `projects/_template/config.yml` — テンプレート済み
- `.env.example` — 済み
- `.gitignore` — 済み

---

## フェーズ1: スクリプト実装

### 1-A. `scripts/select-project.sh`

**役割:** `projects/` 以下を一覧表示してユーザーに選ばせ、選択結果を stdout に返す

**実装ポイント:**
- `_template` ディレクトリを除外
- プロジェクトが0件 → エラーメッセージを stderr に出して exit 1
- プロジェクトが1件 → 自動選択して stdout に返す（選択不要）
- 複数件 → 番号付き一覧を表示して `read` で入力を受け付ける
- 不正な入力 → 再入力を促す

**出力（stdout）:** プロジェクト名（1行）
**終了コード:** 0=正常, 1=エラー

---

### 1-B. `scripts/create-issue.sh`

**役割:** issue ディレクトリを作成し、空の `session.md` を置く

**引数:** `<project-name> <issue-name>`

**実装ポイント:**
- `projects/{project-name}/` が存在しない → stderr + exit 1
- ディレクトリ名: `$(date +%y%m%d-%H%M)-{issue-name}`（スペースはハイフンに変換）
- `session.md` を空ファイルとして作成
- 作成したディレクトリのパスを stdout に返す

**出力（stdout）:** 作成したディレクトリパス（例: `projects/my-project/260327-1430-elasticsearch`）

---

### 1-C. `scripts/asana.py`

**役割:** Asana REST API のラッパー。サブコマンド形式。

**環境変数:** `ASANA_ACCESS_TOKEN`（`.env` を `python-dotenv` で読み込む、なければ環境変数から取得）

**ベース URL:** `https://app.asana.com/api/1.0`

**実装するサブコマンド:**

| サブコマンド | HTTP | エンドポイント |
|-------------|------|--------------|
| `list-projects` | GET | `/projects?workspace={ws_gid}&opt_fields=gid,name` |
| `create-task` | POST | `/tasks` |
| `create-subtask` | POST | `/tasks/{parent_gid}/subtasks` |
| `update-task` | PUT | `/tasks/{task_gid}` |

**`list-projects` の補足:**
- ワークスペース GID は `GET /users/me?opt_fields=workspaces` で取得（最初の1件を使用）

**`create-task` の引数:**
```
--project GID
--title STR
--description-file PATH   # ファイルの内容を notes フィールドに
```

**`create-subtask` の引数:**
```
--parent GID
--title STR
--description STR         # 直接文字列で渡す（見積もり表）
```

**`update-task` の引数:**
```
--task GID
--description-file PATH   # Kibela URL 追記後の asana.md
```

**共通ルール:**
- stdout: JSON のみ（成功時）
- stderr: エラーメッセージ（失敗時）
- 終了コード: 0=成功, 1=失敗
- `completed: true` を含む PUT は送らない（ガードレール）
- DELETE は実装しない

---

### 1-D. `scripts/kibela.py`

**役割:** Kibela GraphQL API のラッパー。サブコマンド形式。

**環境変数:** `KIBELA_ACCESS_TOKEN`, `KIBELA_TEAM`

**エンドポイント:** `https://{KIBELA_TEAM}.kibe.la/api/v1`

**実装するサブコマンド:**

| サブコマンド | GraphQL操作 |
|-------------|------------|
| `list-groups` | query `groups` |
| `create-note` | mutation `createNote` |
| `update-note` | mutation `updateNote` |

**`list-groups` の出力:**
```json
[{"id": "...", "name": "チームA"}]
```

**`create-note` の引数:**
```
--group-id ID
--title STR
--body-file PATH    # kibela.md の内容を body_md に
[--folder STR]      # config.yml の folder 値
```

**`update-note` の引数:**
```
--note-id ID
--body-file PATH
```

**共通ルール:**
- `deleteNote` / `archiveNote` は実装しない（ガードレール）
- stdout: JSON のみ（成功時）
- stderr: エラーメッセージ（失敗時）
- 終了コード: 0=成功, 1=失敗

---

## フェーズ2: スキルファイル実装

### 2-A. `.claude/skills/project-setup.md`

**役割:** 新しい Asana ボードをプロジェクトとして登録する

**Claude への指示内容（スキルファイルに書く）:**

```
1. プロジェクトのディレクトリ名（slug）をユーザーに入力させる
2. scripts/asana.py list-projects を実行 → 番号付き一覧を表示
3. ユーザーが選んだプロジェクトの gid と name を記録
4. scripts/kibela.py list-groups を実行 → 番号付き一覧を表示
5. ユーザーが選んだグループの id を記録
6. フォルダ名を入力させる（省略可・Enter でスキップ）
7. projects/{slug}/config.yml を Write ツールで生成
8. 「セットアップ完了。/要件整理 を起動して壁打ちを始めてください」と案内
```

**config.yml 生成フォーマット:**
```yaml
name: {asana_project_name}
asana:
  project_id: "{gid}"
  project_url: "https://app.asana.com/0/{gid}"
kibela:
  group_id: "{group_id}"
  group_url: "https://{KIBELA_TEAM}.kibe.la/groups/{group_id}"
  folder: "{folder_or_empty}"
```

---

### 2-B. `skills/要件整理.md`

**役割:** 壁打ち → 要件確認 → チケット/ドキュメント提案 → 一括作成

スキルファイルは Claude へのフェーズ別指示書として構成する。

#### フェーズ1指示: プロジェクト選択・issue 作成

```
1. bash scripts/select-project.sh を実行
   - 結果を PROJECT_NAME として記録
   - config.yml を Read ツールで読み込む
2. projects/{PROJECT_NAME}/ 以下の issue ディレクトリを列挙
   - ある場合: 「前回の続きがあります。再開しますか？」と表示
     → 再開: session.md を読み込み、保存されていた段階から再開
     → 新規: 次のステップへ
3. 「この要件のタイトルを教えてください」とユーザーに入力させる
   → ISSUE_NAME として記録
4. bash scripts/create-issue.sh {PROJECT_NAME} {ISSUE_NAME} を実行
   → 出力を ISSUE_DIR として記録
```

#### フェーズ2指示: 壁打ち（エスカレーション方式）

```
段階1「探索」: オープンな質問で背景・目的・スコープを把握する
  - 情報が揃ったら段階2へ
  - スコープが大きすぎたら絞り込みを促す

段階2「絞り込み」: 仮説をユーザーに確認する
  - ずれがあれば段階1に戻る
  - 合意できたら段階3へ

段階3「詳細設計」: AskUserQuestion で一問一答
  - 「なんとなく輪郭が見えてきました。もう少し具体的に詰めていきます。」と一言添えて切り替え
  - 未決事項は記録してスキップ

[各段階の終わりに session.md を更新する（現在の段階・収集情報を保存）]

レビューフェーズ:
  ① テンプレート充足チェック: Kibela 各セクションの情報が揃っているか確認
     - 空きセクションを AskUserQuestion で 1 つずつ確認（仮説付き・スキップ可）
  ② 批判的観点 2〜4 点を AskUserQuestion で提示
  → すべて処理完了 → フェーズ4へ
```

#### フェーズ3指示（任意）: 要件再確認

```
レビューで修正が出た場合のみ実行。
要件をまとめて再提示 → OK ならフェーズ4へ
```

#### フェーズ4指示: チケット構成提案

```
以下の構成を提案としてチャットに表示する:

【Asana メインチケット】
タイトル: {ISSUE_NAME}
Description:
  ## ゴール
  {ゴール}
  ## Must 要件
  {Must要件リスト}
  ## 関連ドキュメント
  [Kibela: {ISSUE_NAME}]({後で追記})

【サブタスク】（プレフィックス付き・見積もり付き）
1. [{種別}] {タイトル} — 通常: Xpt / AI: Xpt
...

【Kibela ドキュメント】
タイトル: {ISSUE_NAME}
グループ: {config.yml の設定}
構成: ゴール / 背景 / リスク / 期待効果 / 意義（任意）/ 要件 / 未決事項（任意）/ 参考リンク（任意）

「承認しますか？修正があればテキストで教えてください。」

→ 修正が来た場合: 提案を更新して再提示
→ OK が来た場合: フェーズ5へ
```

#### フェーズ5指示: 一括作成

```
1. {ISSUE_DIR}/kibela.md を Write ツールで生成（Kibela ドキュメントの全文）
2. {ISSUE_DIR}/asana.md を Write ツールで生成（メインチケット + サブタスク構成）

3. Kibela ドキュメント作成:
   python scripts/kibela.py create-note \
     --group-id {group_id} \
     --title "{ISSUE_NAME}" \
     --body-file {ISSUE_DIR}/kibela.md \
     [--folder {folder}]
   → 出力の url を KIBELA_URL として記録

4. Asana メインチケット作成:
   python scripts/asana.py create-task \
     --project {project_id} \
     --title "{ISSUE_NAME}" \
     --description-file {ISSUE_DIR}/asana.md
   → 出力の gid を MAIN_TASK_GID、url を ASANA_URL として記録

5. asana.md の「関連ドキュメント」に KIBELA_URL を追記して Write ツールで上書き

6. Asana メインチケットの Description を更新:
   python scripts/asana.py update-task \
     --task {MAIN_TASK_GID} \
     --description-file {ISSUE_DIR}/asana.md

7. サブタスクを順次作成:
   python scripts/asana.py create-subtask \
     --parent {MAIN_TASK_GID} \
     --title "{プレフィックス付きタイトル}" \
     --description "{見積もり表}"
   （サブタスクの数だけ繰り返す）

8. 結果を報告:
   ✅ Kibela: {KIBELA_URL}
   ✅ Asana: {ASANA_URL}

9. session.md をクリア（asana.md / kibela.md は残す）

[失敗時: stderr のエラーを表示、1回リトライ、再失敗なら処理停止・手動対応を促す]
```

---

## 実装順序と依存関係

```
[1] scripts/select-project.sh    ← 依存なし
[2] scripts/create-issue.sh      ← 依存なし
[3] scripts/asana.py             ← .env が必要
[4] scripts/kibela.py            ← .env が必要
    ↓ スクリプト完成後
[5] .claude/skills/project-setup.md      ← [3][4] に依存
[6] skills/要件整理.md            ← [1][2][3][4] に依存
```

---

## 動作確認チェックリスト

### スクリプト単体

- [ ] `bash scripts/select-project.sh` — projects/ 一覧が出て選択できる
- [ ] `bash scripts/create-issue.sh my-project test-issue` — ディレクトリが作成される
- [ ] `python scripts/asana.py list-projects` — JSON でプロジェクト一覧が返る
- [ ] `python scripts/kibela.py list-groups` — JSON でグループ一覧が返る

### スキル E2E

- [ ] `/project-setup` → config.yml が正しく生成される
- [ ] `/要件整理` → 壁打ちが段階1→2→3→レビューと自然に進む
- [ ] session.md が各段階後に更新されている
- [ ] フェーズ4の提案が正しい構成で出る
- [ ] フェーズ5実行後、Asana と Kibela に実際に作成される
- [ ] `asana.md` / `kibela.md` が issue ディレクトリに残っている
- [ ] `session.md` がクリアされている
