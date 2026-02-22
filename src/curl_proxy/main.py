from __future__ import annotations

import json

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, Response

from .executor import execute_curl
from .models import ProxyRequest, ProxyResponse

app = FastAPI(
    title="curl-proxy",
    description="ホスト上で curl を実行するプロキシサーバー",
    version="0.1.0",
)


@app.post("/proxy", response_model=ProxyResponse)
async def proxy(req: ProxyRequest) -> ProxyResponse:
    """
    指定した URL に対して curl を実行し、レスポンスを返す。

    - **url**: 転送先 URL（必須）
    - **method**: HTTP メソッド（デフォルト: GET）
    - **headers**: 送信するヘッダーの辞書
    - **data**: リクエストボディ（文字列）
    - **json**: JSON ボディ（指定すると Content-Type: application/json が自動付与）
    - **extra_args**: 追加の curl オプション（例: `["-v", "--compressed"]`）
    - **timeout**: タイムアウト秒数（デフォルト: 30）
    - **follow_redirects**: リダイレクト追跡（デフォルト: true）
    - **insecure**: TLS 検証スキップ（デフォルト: false）
    """
    try:
        return await execute_curl(req)
    except TimeoutError:
        raise HTTPException(status_code=504, detail="curl がタイムアウトしました")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.api_route(
    "/forward/{path:path}",
    methods=["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"],
)
async def forward(path: str, request: Request) -> Response:
    """
    透過プロキシエンドポイント。

    `X-Proxy-Target` ヘッダーにベース URL を指定するか、
    クエリパラメータ `target` にベース URL を指定すると、
    リクエストをそのまま転送して生のレスポンスを返す。

    例:
        curl -X POST http://localhost:8000/forward/api/v1/users \\
             -H "X-Proxy-Target: https://example.com" \\
             -H "Content-Type: application/json" \\
             -d '{"name": "Alice"}'
    """
    # ターゲットベース URL を取得
    target_base = request.headers.get("X-Proxy-Target") or request.query_params.get("target")
    if not target_base:
        raise HTTPException(
            status_code=400,
            detail="X-Proxy-Target ヘッダーまたは target クエリパラメータでターゲット URL を指定してください",
        )

    target_base = target_base.rstrip("/")
    target_url = f"{target_base}/{path}"

    # クエリ文字列を引き継ぐ（target 自体は除く）
    query_params = {k: v for k, v in request.query_params.items() if k != "target"}
    if query_params:
        qs = "&".join(f"{k}={v}" for k, v in query_params.items())
        target_url = f"{target_url}?{qs}"

    # ヘッダーを引き継ぐ（プロキシ専用ヘッダーは除外）
    skip_headers = {"host", "x-proxy-target", "content-length", "transfer-encoding"}
    forward_headers = {
        k: v for k, v in request.headers.items() if k.lower() not in skip_headers
    }

    # ボディを取得
    body_bytes = await request.body()
    data: str | None = body_bytes.decode("utf-8", errors="replace") if body_bytes else None

    proxy_req = ProxyRequest(
        url=target_url,
        method=request.method,
        headers=forward_headers,
        data=data,
        timeout=30,
        follow_redirects=True,
    )

    try:
        result = await execute_curl(proxy_req)
    except TimeoutError:
        raise HTTPException(status_code=504, detail="curl がタイムアウトしました")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    return Response(
        content=result.body,
        status_code=result.status_code,
        headers={
            k: v
            for k, v in result.headers.items()
            if k.lower() not in {"transfer-encoding", "content-encoding"}
        },
    )


@app.get("/health")
async def health() -> dict[str, str]:
    """ヘルスチェック"""
    return {"status": "ok"}
