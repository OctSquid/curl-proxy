from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ProxyRequest(BaseModel):
    """curl で転送するリクエストのパラメータ"""

    url: str = Field(..., description="転送先 URL")
    method: str = Field("GET", description="HTTP メソッド")
    headers: dict[str, str] = Field(default_factory=dict, description="送信するヘッダー")
    data: str | None = Field(None, description="リクエストボディ（文字列）")
    json_data: Any | None = Field(None, alias="json", description="JSON リクエストボディ")
    extra_args: list[str] = Field(default_factory=list, description="追加の curl オプション")
    timeout: int = Field(30, description="タイムアウト秒数")
    follow_redirects: bool = Field(True, description="リダイレクトを追跡するか")
    insecure: bool = Field(False, description="TLS 検証をスキップするか")

    model_config = {"populate_by_name": True}


class ProxyResponse(BaseModel):
    """curl 実行結果"""

    status_code: int = Field(..., description="HTTP ステータスコード")
    headers: dict[str, str] = Field(..., description="レスポンスヘッダー")
    body: str = Field(..., description="レスポンスボディ")
    curl_command: str = Field(..., description="実行した curl コマンド")
    stderr: str = Field("", description="curl の標準エラー出力")
