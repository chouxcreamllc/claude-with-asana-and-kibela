# タスク一覧

依存関係: スクリプト4本（T1〜T4）は並列実装可。スキル2本（T5〜T6）はスクリプト完成後。

## T1: `scripts/select-project.sh` ✅

- [x] `projects/` 直下を列挙（`_template` 除外）
- [x] 0件 → stderr + exit 1
- [x] 1件 → 自動選択して stdout に返す
- [x] 複数件 → 番号付き一覧 → `read` で入力 → 不正入力は再入力
- [x] 選択結果をプロジェクト名（1行）として stdout に出力

## T2: `scripts/create-issue.sh` ✅

- [x] 引数: `<project-name> <issue-name>`
- [x] `projects/{project-name}/` が存在しない → stderr + exit 1
- [x] ディレクトリ名を `$(date +%y%m%d-%H%M)-{issue-name}` で生成（スペース→ハイフン）
- [x] ディレクトリ作成 + 空の `session.md` を配置
- [x] 作成したパスを stdout に出力

## T3: `scripts/asana.py` ✅

環境変数: `ASANA_ACCESS_TOKEN`（`.env` を python-dotenv で読み込み）

- [x] 共通: stdout=JSON, stderr=エラー, exit 0/1。`completed:true` / DELETE は実装しない
- [x] `list-projects`: `GET /users/me` でワークスペース GID 取得 → `GET /projects` → JSON 配列
- [x] `create-task --project --title --description-file`: `POST /tasks`
- [x] `create-subtask --parent --title --description`: `POST /tasks/{parent}/subtasks`
- [x] `update-task --task --description-file`: `PUT /tasks/{task}`

出力フォーマット:
```
list-projects  → [{"gid": "...", "name": "..."}]
create-task    → {"gid": "...", "url": "..."}
create-subtask → {"gid": "...", "url": "..."}
update-task    → {"gid": "..."}
```

## T4: `scripts/kibela.py` ✅

環境変数: `KIBELA_ACCESS_TOKEN`, `KIBELA_TEAM`

- [x] 共通: stdout=JSON, stderr=エラー, exit 0/1。`deleteNote` / `archiveNote` は実装しない
- [x] `list-groups`: query `groups` → JSON 配列
- [x] `create-note --group-id --title --body-file [--folder]`: mutation `createNote`
- [x] `update-note --note-id --body-file`: mutation `updateNote`

出力フォーマット:
```
list-groups  → [{"id": "...", "name": "..."}]
create-note  → {"id": "...", "url": "..."}
update-note  → {"id": "..."}
```

## T5: `.claude/skills/project-setup.md` ✅

- [x] slug 入力 → `asana.py list-projects` → 番号選択
- [x] `kibela.py list-groups` → 番号選択
- [x] フォルダ名入力（省略可）
- [x] `projects/{slug}/config.yml` を Write ツールで生成
- [x] 完了メッセージを表示

## T6: `.claude/skills/create-issue.md` ✅

- [x] **フェーズ1**: `select-project.sh` 実行 → config.yml 読み込み → 既存 issue 確認（再開 or 新規）→ issue 名入力 → `create-issue.sh` 実行
- [x] **フェーズ2**: 壁打ち指示（段階1探索→2絞り込み→3一問一答→レビュー）。各段階後に session.md を更新
- [x] **フェーズ3**（任意）: レビューで修正あり時のみ要件を再提示
- [x] **フェーズ4**: Asana + Kibela 構成を提案。修正はテキストで受け付けて再提示
- [x] **フェーズ5**: `kibela.md` / `asana.md` 生成 → API 呼び出し順に実行 → 結果報告 → session.md クリア。失敗時は1回リトライ

---

## 動作確認チェックリスト

### スクリプト単体
- [x] `bash scripts/select-project.sh`
- [x] `bash scripts/create-issue.sh my-project test-issue`
- [x] `python scripts/asana.py list-projects`
- [x] `python scripts/kibela.py list-groups`

### E2E
- [x] `/project-setup` → config.yml 生成
- [x] `/create-issue` → 壁打ちが自然に進む
- [x] session.md が段階ごとに更新される
- [x] フェーズ5で Asana・Kibela に実際に作成される
- [x] asana.md / kibela.md が残り、session.md がクリアされる
