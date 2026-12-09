#!/usr/bin/env python3
"""code-jump 本地跳转服务。

GET /open?path=<绝对路径>&line=<行号>
    调用系统 open 命令通过编辑器 URL scheme 打开并定位，返回 200。
GET /health
    返回 ok，供探活。

配置（环境变量）：
    CODE_JUMP_PORT          监听端口，默认 8790，只绑 127.0.0.1
    CODE_JUMP_EDITOR_SCHEME 强制指定 scheme 前缀（如 vscode://file）
    CODE_JUMP_EDITOR        强制指定编辑器名（vscode/cursor/windsurf）

仅信任本机请求；path 必须是已存在的文件。
"""

import json
import os
import shutil
import subprocess
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("CODE_JUMP_PORT", "8790"))

CLI_SCHEMES = {"cursor": "cursor://file", "code": "vscode://file", "windsurf": "windsurf://file"}
APP_SCHEMES = {
    "/Applications/Visual Studio Code.app": "vscode://file",
    "/Applications/Cursor.app": "cursor://file",
    "/Applications/Windsurf.app": "windsurf://file",
}


def detect_scheme() -> str:
    forced = os.environ.get("CODE_JUMP_EDITOR_SCHEME")
    if forced:
        return forced.rstrip("/")
    name = os.environ.get("CODE_JUMP_EDITOR")
    if name:
        return {"vscode": "vscode://file", "cursor": "cursor://file", "windsurf": "windsurf://file"}.get(name, "")
    for cli, scheme in CLI_SCHEMES.items():
        if shutil.which(cli):
            return scheme
    if sys.platform == "darwin":
        for app, scheme in APP_SCHEMES.items():
            if os.path.isdir(app):
                return scheme
    return ""


SCHEME = detect_scheme()


def open_in_editor(path: str, line) -> tuple[bool, str]:
    if not path or path != os.path.abspath(path):
        return False, "path 必须是绝对路径"
    if not os.path.exists(path):
        return False, f"文件不存在: {path}"
    if not SCHEME:
        return False, "未探测到可用编辑器，设置 CODE_JUMP_EDITOR 后重启服务"
    target = SCHEME + path
    if line:
        try:
            target += f":{int(line)}"
        except (TypeError, ValueError):
            return False, f"line 必须是整数，收到: {line!r}"
    cmd = ["open", target] if sys.platform == "darwin" else ["xdg-open", target]
    try:
        subprocess.run(cmd, check=True, capture_output=True, timeout=10)
    except Exception as e:  # noqa: BLE001
        return False, f"打开失败: {e}"
    return True, f"已打开 {target}"


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, payload: dict):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/health":
            self._send(200, {"ok": True, "scheme": SCHEME, "port": PORT})
            return
        if parsed.path == "/open":
            q = urllib.parse.parse_qs(parsed.query)
            path = urllib.parse.unquote(q.get("path", [""])[0])
            line = q.get("line", [None])[0]
            ok, msg = open_in_editor(path, line)
            self._send(200 if ok else 400, {"ok": ok, "message": msg})
            return
        self._send(404, {"ok": False, "message": "仅支持 /open 与 /health"})

    def log_message(self, fmt, *args):  # 静默默认访问日志
        pass


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"code-jump listening on 127.0.0.1:{PORT} scheme={SCHEME or '(未探测到)'}", flush=True)
    server.serve_forever()
