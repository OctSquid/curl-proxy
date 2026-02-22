from __future__ import annotations

import asyncio
import json
import re
import shlex
import tempfile
from pathlib import Path

from .models import ProxyRequest, ProxyResponse


def build_curl_command(req: ProxyRequest) -> list[str]:
    """ProxyRequest から curl コマンドの引数リストを構築する"""
    cmd: list[str] = ["curl", "--silent", "--include"]

    # メソッド
    cmd += ["-X", req.method.upper()]

    # タイムアウト
    cmd += ["--max-time", str(req.timeout)]

    # リダイレクト追跡
    if req.follow_redirects:
        cmd.append("-L")

    # TLS 検証スキップ
    if req.insecure:
        cmd.append("--insecure")

    # ヘッダー
    for key, value in req.headers.items():
        cmd += ["-H", f"{key}: {value}"]

    # ボディ
    if req.json_data is not None:
        body = json.dumps(req.json_data)
        cmd += ["--data", body, "-H", "Content-Type: application/json"]
    elif req.data is not None:
        cmd += ["--data", req.data]

    # 追加オプション
    cmd += req.extra_args

    # URL（最後）
    cmd.append(req.url)

    return cmd


def parse_curl_output(raw: str) -> tuple[int, dict[str, str], str]:
    """
    curl --include の出力を解析して (status_code, headers, body) を返す。
    リダイレクトが複数回ある場合は最後のレスポンスを使う。
    """
    # レスポンスブロックを分割（HTTP/x.x で始まる行を区切りとする）
    blocks = re.split(r"(?=HTTP/[\d.]+\s)", raw)
    blocks = [b for b in blocks if b.strip()]

    if not blocks:
        return 0, {}, raw

    last_block = blocks[-1]

    # ヘッダー部とボディ部に分割
    if "\r\n\r\n" in last_block:
        header_part, body = last_block.split("\r\n\r\n", 1)
    elif "\n\n" in last_block:
        header_part, body = last_block.split("\n\n", 1)
    else:
        header_part, body = last_block, ""

    lines = header_part.splitlines()
    status_code = 0
    headers: dict[str, str] = {}

    for i, line in enumerate(lines):
        if i == 0:
            m = re.match(r"HTTP/[\d.]+ (\d+)", line)
            if m:
                status_code = int(m.group(1))
        else:
            if ": " in line:
                k, _, v = line.partition(": ")
                headers[k.strip()] = v.strip()

    return status_code, headers, body


async def execute_curl(req: ProxyRequest) -> ProxyResponse:
    """curl コマンドを非同期で実行し ProxyResponse を返す"""
    cmd = build_curl_command(req)
    curl_command_str = shlex.join(cmd)

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout_bytes, stderr_bytes = await asyncio.wait_for(
        proc.communicate(), timeout=req.timeout + 5
    )

    stdout = stdout_bytes.decode("utf-8", errors="replace")
    stderr = stderr_bytes.decode("utf-8", errors="replace")

    status_code, headers, body = parse_curl_output(stdout)

    return ProxyResponse(
        status_code=status_code,
        headers=headers,
        body=body,
        curl_command=curl_command_str,
        stderr=stderr,
    )
