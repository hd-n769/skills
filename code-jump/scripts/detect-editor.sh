#!/usr/bin/env bash
# 探测输出链接格式，stdout 单行返回：
#   plain              IDE 集成终端（OPENCODE_CALLER=vscode），用纯文本路径:行号，
#                      VS Code 终端自带文件识别，点击在编辑器打开
#   vscode://file 等   编辑器 scheme 直连
#   none               无法确定，降级纯文本
# 优先级：$CODE_JUMP_EDITOR > $OPENCODE_CALLER > PATH 中的 CLI > macOS /Applications > none

set -euo pipefail

# 0) IDE 集成终端：OpenCode VS Code 扩展会设置 OPENCODE_CALLER=vscode
if [ "${OPENCODE_CALLER:-}" = "vscode" ]; then
  echo "plain"
  exit 0
fi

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
