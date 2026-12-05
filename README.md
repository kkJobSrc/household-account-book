# 家計簿アプリ

家庭内 LAN で完結する家計簿アプリ。収支の登録とレポート集計ができます。

## スタック

| レイヤー | 技術 |
|---|---|
| フロントエンド | React / TypeScript / Vite |
| バックエンド | Python 3.12 / FastAPI |
| DB | SQLite |
| MCP サーバー | fastmcp (Streamable HTTP) |

## 起動方法

```bash
docker compose up -d
```

| サービス | URL |
|---|---|
| フロントエンド | http://localhost:3000 |
| バックエンド API | http://localhost:8000 |
| MCP サーバー | http://localhost:8001/mcp |

## DB バックアップ

backend コンテナの起動時（マイグレーション適用前）に、SQLite の backup API で DB を自動バックアップします（WAL 未反映の書き込みも含まれます）。

| 項目 | 内容 |
|---|---|
| 保存先 | `app/backend/backups/kakeibo.db.bak.<YYYYmmddHHMMSS>`（コンテナ内 `/app/backups`、Docker ボリュームの外） |
| 保持世代 | 直近 10 個（`docker-compose.yml` の `BACKUP_KEEP` で変更可）。超えた分は古い順に自動削除 |
| 時刻 | コンテナの時刻（UTC） |

### 復元手順

```bash
# 1. backend を停止する（停止時に WAL がチェックポイントされる）
docker compose stop backend

# 2. 復元したいバックアップを DB ボリュームへ上書きコピーし、古い WAL/SHM を削除する
#    （--entrypoint で起動時バックアップ・マイグレーションを通さずに実行する）
docker compose run --rm --no-deps --entrypoint sh backend -c \
  "cp /app/backups/kakeibo.db.bak.<YYYYmmddHHMMSS> /app/data/kakeibo.db \
   && rm -f /app/data/kakeibo.db-wal /app/data/kakeibo.db-shm"

# 3. backend を起動する（起動時に必要なマイグレーションが適用される）
docker compose start backend
```

復元前の DB も残しておきたい場合は、手順 1 の後に次のコマンドで手動バックアップを取ってください。

```bash
docker compose run --rm --no-deps --entrypoint python backend scripts/backup_db.py
```

## MCP サーバー

Claude Code や VS Code Copilot Chat から家計簿の操作ができる MCP サーバーを同梱しています。

### 利用できるツール

| カテゴリ | ツール |
|---|---|
| 収支 | get_transactions, get_transaction, create_transaction, update_transaction, delete_transaction |
| メンバー | get_members, get_member, create_member, update_member |
| カテゴリ | get_categories, create_category, update_category |
| 定期取引 | get_scheduled_transactions, create_scheduled_transaction, update_scheduled_transaction, apply_scheduled_transactions |

### Claude Code の設定

`.claude/settings.json` にすでに設定済みです。`docker compose up -d` 後に `/mcp` コマンドで接続確認できます。

```json
{
  "mcpServers": {
    "household-mcp": {
      "type": "http",
      "url": "http://localhost:8001/mcp"
    }
  }
}
```

### VS Code の設定

`.vscode/mcp.json` にすでに設定済みです。Copilot Chat を Agent モードにすると利用できます。

### デバッグ・開発

→ [mcp/README.md](mcp/README.md) を参照

## E2E テスト（Playwright）

```bash
docker compose --profile test up -d
docker exec -it kakeibo-playwright bash
# コンテナ内でテストを実行
```
