---
name: Code Jump
description: 让回复中的代码行引用（如 path/to/file.tsx:48）变成可点击、点击后在编辑器中定位到对应行的链接。触发词：代码跳转、可点击、code-jump、引用代码行时自动生效。
---

# Code Jump：代码行引用可点击跳转

## 目标

凡是回复中引用**具体代码位置**（文件 + 行号，如 `web/src/pages/kb-graph/CardViews.tsx:48`），
一律不输出裸文本，而是输出 markdown 链接，让用户点击后在编辑器中打开并定位到该行。

## 每个会话执行一次：探测编辑器 scheme

会话中第一次需要输出代码引用时，先运行一次：

```sh
bash {base}/scripts/detect-editor.sh
```

脚本输出 URL scheme 前缀，整个会话记住并复用，不要重复探测：

| 输出 | 含义 | 链接格式 |
|---|---|---|
| `vscode://file` | VS Code | `vscode://file/{绝对路径}:{行}` |
| `cursor://file` | Cursor | `cursor://file/{绝对路径}:{行}` |
| `windsurf://file` | Windsurf | `windsurf://file/{绝对路径}:{行}` |
| `jetbrains` | JetBrains 系 | 见下节 |
| `none` | 无法确定宿主 | **降级为纯文本**，不产生死链接 |

用户可用环境变量 `CODE_JUMP_EDITOR` 强制指定（取值 `vscode` / `cursor` / `windsurf` / `jetbrains` / `none`）。

## 链接书写规则

**显示短、跳转长**——显示文本用项目相对路径，链接目标用绝对路径：

```markdown
[web/src/pages/kb-graph/CardViews.tsx:48](vscode://file/Users/me/proj/web/src/pages/kb-graph/CardViews.tsx:48)
```

1. **绝对路径绝不允许凭记忆或猜测拼装**（猜错会导致点击静默无响应）。必须来自本会话中工具返回的真实路径：read/grep/glob 等工具结果里的绝对路径可直接用；只有相对路径时，用 `pwd` 或对项目根执行一次 `ls` 确认后再拼。拼好后必须真实存在，不确定就先验证再输出链接；
2. 路径含非 ASCII 字符（如中文目录名）或空格时原样写入 href，不要手动编码；
3. 行号锚点紧跟路径，冒号分隔；可选列号 `:{行}:{列}`；
4. 引用连续多行时写成 `file.tsx:48-52` 的显示形式，链接目标取起始行 `file.tsx:48`；
5. 路径中的 `#`、`?` 必须转义（`%23`、`%3F`）；
6. 反引号代码块里的引用**不会**被渲染成链接，可点击引用必须放在正文或行内代码外的位置。

## JetBrains 系格式

scheme 为 `jetbrains` 时，需要产品名和项目名：

```markdown
[jwt-auth.ts:42](jetbrains://idea/navigate/reference?project=my-proj&path/Users/me/proj/jwt-auth.ts:42)
```

- 产品名按探测结果映射：`idea` / `pycharm` / `webstorm` / `goland`；
- 项目名 = 项目根目录名；
- 无法确定产品名时降级为纯文本。

## 降级规则

出现以下任一情况，输出普通纯文本（保持 `路径:行号` 格式，多数终端和编辑器有自己的识别机制）：

- 探测结果为 `none`；
- 文件是临时文件、不在任何项目根下，无法给出稳定绝对路径；
- 输出渠道不是 markdown 渲染环境（如写进纯文本文件的内容）。

## 反例

```text
错误：CardViews.tsx:48 里 PurposePicker 是 checkbox 平铺
正确：[web/src/pages/kb-graph/CardViews.tsx:48](vscode://file/Users/me/proj/web/src/pages/kb-graph/CardViews.tsx:48) 里 PurposePicker 是 checkbox 平铺
```
