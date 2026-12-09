---
name: Code Jump
description: 让回复中的代码文件引用（含无行号的路径，如 path/to/file.tsx:48 或 server/harness/run.py）变成可点击、点击后在编辑器中打开并定位的链接；论文位置引用（某篇论文第 N 页）则输出 Paper Reader 深链。触发词：代码跳转、可点击、code-jump、引用代码文件时自动生效。
---

# Code Jump：代码行引用可点击跳转

## 目标

凡是回复中引用**具体代码位置**，一律不输出裸文本，而是输出 markdown 链接，让用户点击后在编辑器中打开：

1. **文件 + 行号**（如 `web/src/pages/kb-graph/CardViews.tsx:48`）→ 链接目标带 `:行号`，定位到该行；
2. **仅文件路径**（如 `server/harness/run.py`）→ 同样要转链接，目标不带行号，点击打开该文件；
3. 行内代码里的路径（`` `server/harness/run.py` ``）不会被渲染成链接——**转链接时去掉反引号**，用普通文本作显示部分。

显示文本保留原有的相对路径和反引号排版习惯之外的一切；链接目标一律用绝对路径。

## 格式选择：先看运行环境

会话中第一次需要输出代码引用时，运行一次：

```sh
bash {base}/scripts/detect-editor.sh
```

按输出选择格式，整个会话记住，不要重复探测：

### 输出 `plain` —— IDE 集成终端（VS Code 扩展，OPENCODE_CALLER=vscode）

**输出纯文本 `相对路径:行号`，不要任何 markdown 链接、不要反引号包裹**：

```text
packages/process-harness/src/levelfield_harness/runtime.py:217
```

- VS Code 终端自带文件路径识别：悬停出现下划线，点击后**直接在编辑器打开并定位到行**——
  终端保持在左侧，文件在右侧编辑区，不弹浏览器、不经过任何服务；
- 路径必须是**工作区相对路径**（VS Code 终端按工作区根解析）；行号用 `:行号` 后缀；
- 仅文件路径（无行号）同样输出纯文本即可，点击打开文件。

### 输出 scheme（vscode://file 等）或 none —— 桌面端/Web/独立窗口

走「本机跳转服务」，见下节。

## 链接格式：本机跳转服务

所有代码引用的链接目标统一指向本机跳转服务（launchd 常驻，127.0.0.1:8790），
由服务负责调用编辑器 scheme。**http(s) 链接在所有客户端都能打开**（IDE 扩展 webview 只放行 http/https）：

```markdown
[web/src/pages/kb-graph/CardViews.tsx:48](http://127.0.0.1:8790/open?path=%2FUsers%2Fme%2Fproj%2Fweb%2Fsrc%2Fpages%2Fkb-graph%2FCardViews.tsx&line=48)
```

- `path`：绝对路径，**必须 URL 编码**（`/` → `%2F`，中文、空格一并编码）；
- `line`：可选，整数行号；无行号时省略该参数；
- 服务探活：`GET http://127.0.0.1:8790/health`；服务未运行时按「降级规则」处理。

### 服务未运行时的降级

先提示用户执行：

```sh
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.lanwo.code-jump.plist
```

仍失败（非 macOS / 无法常驻），则回退到**编辑器 scheme 直连**（仅终端等放行自定义协议的环境有效）：
运行 `bash {base}/scripts/detect-editor.sh` 得到 scheme 前缀，拼 `scheme{绝对路径}:{行}`。
探测输出 `none` 时降级为纯文本。

## 链接书写规则

**显示短、跳转长**——显示文本用项目相对路径，链接目标（服务 URL）用绝对路径：

1. **绝对路径绝不允许凭记忆或猜测拼装**（猜错会导致点击静默无响应）。必须来自本会话中工具返回的真实路径：read/grep/glob 等工具结果里的绝对路径可直接用；只有相对路径时，用 `pwd` 或对项目根执行一次 `ls` 确认后再拼。拼好后必须真实存在，不确定就先验证再输出链接；
2. `path` 参数值整体做 URL 编码（含 `/` 与非 ASCII 字符），`line` 为纯数字；
3. 引用连续多行时写成 `file.tsx:48-52` 的显示形式，链接目标取起始行 `line=48`；
4. 反引号代码块里的引用**不会**被渲染成链接，可点击引用必须放在正文或行内代码外的位置。

## 论文位置引用（Paper Reader 深链）

引用**论文位置**（某篇论文第 N 页的结论、图表、公式）时不走编辑器 scheme，输出 Paper Reader 深链，
点击后浏览器会打开该论文并滚动到对应页、短暂高亮：

```markdown
[SKILLTIDE p.12](http://127.0.0.1:8787/paper/SKILLTIDE%3A%20Managing%20the%20Tencent%20Machine%20Learning%20Platform%20Agent%20with%20Evolving%20Skills%20%282612.04441v1%29#p12)
```

规则：

1. paper_id = 笔记目录名 = 论文标题原文。**必须来自真实返回**：MCP `paper-reader.list_papers` / `search_library`，或 `GET http://127.0.0.1:8787/api/papers`；拼 URL 前对 paper_id 做 URL 编码（空格 `%20`、冒号 `%3A`、括号 `%28%29`）；
2. 锚点 `#p<页码>`：应用打开后滚动到该页第一个块并短暂高亮；
3. 页码必须来自你真实读到的内容（`paper.md` 里的 `<!-- page: N -->` 标记、MCP `read_paper` 返回的 `[p.N]`），不要猜；
4. 显示文本用「短标题 p.页码」；同一篇论文多处引用复用同一个 base URL；
5. 服务未运行（`/api/health` 检查失败）时降级为纯文本 `标题 p.页码`，并提示用户启动 `~/通用项目/Projects/paper-reader/start.sh`；
6. 深链可与代码行引用混用：代码走编辑器 scheme，论文走 Paper Reader 深链，互不影响。

## JetBrains 系格式

跳转服务目前只支持 VS Code 系（vscode/cursor/windsurf）的 scheme。探测到 JetBrains 时，
按旧格式拼直连链接（仅在放行自定义协议的客户端有效）：

```markdown
[jwt-auth.ts:42](jetbrains://idea/navigate/reference?project=my-proj&path/Users/me/proj/jwt-auth.ts:42)
```

- 产品名按探测结果映射：`idea` / `pycharm` / `webstorm` / `goland`；
- 项目名 = 项目根目录名；
- 无法确定产品名时降级为纯文本。

## 降级规则

出现以下任一情况，输出普通纯文本（保持 `路径:行号` 格式，多数终端和编辑器有自己的识别机制）：

- 跳转服务不可用且 scheme 探测为 `none`；
- 文件是临时文件、不在任何项目根下，无法给出稳定绝对路径；
- 输出渠道不是 markdown 渲染环境（如写进纯文本文件的内容）。

## 反例

```text
错误：CardViews.tsx:48 里 PurposePicker 是 checkbox 平铺
正确：[web/src/pages/kb-graph/CardViews.tsx:48](http://127.0.0.1:8790/open?path=%2FUsers%2Fme%2Fproj%2Fweb%2Fsrc%2Fpages%2Fkb-graph%2FCardViews.tsx&line=48) 里 PurposePicker 是 checkbox 平铺

错误：`server/harness/run.py` 是入口脚本
正确：[server/harness/run.py](http://127.0.0.1:8790/open?path=%2FUsers%2Fme%2Fproj%2Fserver%2Fharness%2Frun.py) 是入口脚本
```

注意第 2 组：即使无行号、即使原文本在反引号里，也必须转成链接（反引号要去掉）。
