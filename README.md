# curl-proxy

ホスト上で `curl` を実行するプロキシサーバー。FastAPI + uvicorn で動作します。

## 起動

```bash
uv run uvicorn curl_proxy.main:app --host 0.0.0.0 --port 10808
```

または：

```bash
uv run python -m curl_proxy
```

## エンドポイント

### `POST /proxy`

JSON ボディで curl パラメータを指定してリクエストを転送します。

**リクエストボディ:**

| フィールド | 型 | デフォルト | 説明 |
|---|---|---|---|
| `url` | string | 必須 | 転送先 URL |
| `method` | string | `"GET"` | HTTP メソッド |
| `headers` | object | `{}` | 送信するヘッダー |
| `data` | string | `null` | リクエストボディ（文字列） |
| `json` | any | `null` | JSON ボディ（自動で `Content-Type: application/json` 付与） |
| `extra_args` | list[string] | `[]` | 追加の curl オプション |
| `timeout` | int | `30` | タイムアウト秒数 |
| `follow_redirects` | bool | `true` | リダイレクト追跡 |
| `insecure` | bool | `false` | TLS 検証スキップ |

**レスポンスボディ:**

```json
{
  "status_code": 200,
  "headers": { "content-type": "application/json" },
  "body": "...",
  "curl_command": "curl --silent --include ...",
  "stderr": ""
}
```

**使用例:**

```bash
# GET リクエスト
curl -X POST http://localhost:8000/proxy \
  -H "Content-Type: application/json" \
  -d '{"url": "https://httpbin.org/get"}'

# POST with JSON
curl -X POST http://localhost:8000/proxy \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://httpbin.org/post",
    "method": "POST",
    "json": {"key": "value"}
  }'

# カスタムヘッダー + 追加 curl オプション
curl -X POST http://localhost:8000/proxy \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com/api",
    "method": "GET",
    "headers": {"Authorization": "Bearer TOKEN"},
    "extra_args": ["--compressed"]
  }'
```

### `{METHOD} /forward/{path}`

透過プロキシエンドポイント。`X-Proxy-Target` ヘッダーにベース URL を指定すると、リクエストをそのまま転送してレスポンスを返します。

```bash
# GET を透過転送
curl http://localhost:8000/forward/get \
  -H "X-Proxy-Target: https://httpbin.org"

# POST を透過転送
curl -X POST http://localhost:8000/forward/post \
  -H "X-Proxy-Target: https://httpbin.org" \
  -H "Content-Type: application/json" \
  -d '{"hello": "world"}'
```

### `GET /health`

ヘルスチェック。

```bash
curl http://localhost:8000/health
# {"status":"ok"}
```

## API ドキュメント

サーバー起動後、ブラウザで確認できます：

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
