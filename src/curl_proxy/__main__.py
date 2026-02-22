import os

import uvicorn


def main() -> None:
    """本番起動 (uv run serve)"""
    uvicorn.run(
        "curl_proxy.main:app",
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 8000)),
        reload=False,
    )


def dev() -> None:
    """開発起動・ファイル変更時に自動リロード (uv run dev)"""
    uvicorn.run(
        "curl_proxy.main:app",
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 8000)),
        reload=True,
    )


if __name__ == "__main__":
    main()
