#!/usr/bin/env bash
# 探测宿主编辑器，输出该编辑器跳转 URL 的 scheme 前缀。
# 优先级：$CODE_JUMP_EDITOR > PATH 中的 CLI > macOS /Applications > 默认 none
# 输出（stdout，单行）：vscode://file | cursor://file | windsurf://file | jetbrains | none

set -euo pipefail

normalize() {
  case "$1" in
    vscode|code|vscode-insiders) echo "vscode://file" ;;
    cursor)                      echo "cursor://file" ;;
    windsurf)                    echo "windsurf://file" ;;
    jetbrains|idea|pycharm|webstorm|goland|phpstorm|rider|clion|rubymine)
      echo "jetbrains" ;;
    *) echo "none" ;;
  esac
}

# 1) 用户显式指定
if [ -n "${CODE_JUMP_EDITOR:-}" ]; then
  normalize "$CODE_JUMP_EDITOR"
  exit 0
fi

# 2) PATH 中的编辑器 CLI（编号即优先级）
for c in cursor code windsurf idea; do
  if command -v "$c" >/dev/null 2>&1; then
    normalize "$c"
    exit 0
  fi
done

# 3) macOS 应用兜底
if [ "$(uname -s)" = "Darwin" ]; then
  for app in "Visual Studio Code.app:vscode" "Cursor.app:cursor" "Windsurf.app:windsurf"; do
    name="${app%%:*}"
    if [ -d "/Applications/$name" ]; then
      normalize "${app##*:}"
      exit 0
    fi
  done
fi

echo "none"
