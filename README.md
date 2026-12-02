<h1 align="center">Chatgpt Offline Chat Export</h1>

<p align="center"><strong>把Chatgpt网页端的完整对话（包含对话中的一切信息）归档成一个可交互的离线 HTML</strong></p>
<p align="center">在浏览器里搜索、查公式、操作计算器，随时下载原文和附件。</p>
<p align="center"><strong>简体中文</strong> · <a href="README.en.md">English</a></p>

<p align="center">
  <a href="#在-chatgpt-中使用">ChatGPT 使用指南</a> ·
  <a href="#效果预览">效果预览</a> ·
  <a href="#本地命令行">本地命令行</a> ·
  <a href="#支持范围">支持范围</a> ·
  <a href="LICENSE">MIT</a>
</p>

## 效果预览

以下两张截图展示同一段对话。导出的 HTML 保留了这段回复和「Drawer」界面，并提供左侧目录和顶部搜索。点击图片可查看原尺寸。

### 原始 ChatGPT 对话

[![原始 ChatGPT 回复中的 Drawer 界面示意](docs/chatgpt-original.png)](docs/chatgpt-original.png)

### 导出的离线 HTML

[![导出后的离线页面，包含左侧对话目录、顶部工具栏和 Drawer 界面](docs/exported-html.png)](docs/exported-html.png)

### 可下载示例

| 下载 | 打开后可以体验 |
| --- | --- |
| [交互示例 HTML](examples/demo.html) | 两条示例消息、两处数学公式、一张表、一个滑块计算器和一个可下载的文本附件。移动滑块，观察停车距离随速度变化。 |
| [图形回归示例 HTML](examples/visual-regression.html) | 四张重建的 SVG 图，展示关系图、虚线、交集和迁移箭头。 |

在 GitHub 文件页点 **Download raw file**，将 HTML 保存到本地，然后用浏览器打开。示例使用项目内附的演示数据。

## 在 ChatGPT 中使用

1. 下载[技能包 ZIP](https://github.com/zwq-uestc/chatgpt-chat-export/archive/refs/heads/main.zip)。
2. 打开要归档的那条对话，在对话末尾上传 ZIP。包内包含 [SKILL.md](SKILL.md)、导出脚本和示例。
3. 复制下面的完整提示词并发送。生成后下载 HTML，双击即可离线浏览。

```text
按照附件中的 Offline Chat Export Skill v1.1，导出当前完整对话为高保真、可交互、单文件离线 HTML。

严格保留原始正文、公式、表格、代码、附件、引用和交互组件。

特别注意视觉保真：

- 原始 SVG 和图片优先直接嵌入，禁止不必要的重绘。
- 不得简化流程图、依赖图、几何图和数据图表。
- 完整保留所有箭头、连线、节点、虚线、颜色、边界、图层及标注。
- 无法获取原始图形时，按原始结构进行高保真重建，并逐图对照验收。
- 不得以图形数量一致代替视觉完整性验证。
- 如存在无法恢复的内容或未完成的验收，必须明确报告。

优先复用 Skill 中的脚本，完成后直接提供 HTML 下载文件。
```

默认范围是当前会话中可访问的消息，包含本次导出请求。归档旧对话时，在原对话里执行，或随请求一并提供有权访问的聊天导出文件及原始附件。使用 ZIP 可以复用包内脚本。只有 `SKILL.md` 时，助手需要按文档在当前环境实现相应步骤。

## 本地命令行

构建需要 Python 3.10+。包含公式时，再准备 Node.js 和 MathJax 3。生成的 HTML 可直接在浏览器中打开。

```bash
git clone https://github.com/zwq-uestc/chatgpt-chat-export.git
cd chatgpt-chat-export
python -m pip install -r requirements.txt
npm install --no-save --no-package-lock mathjax-full@3

python scripts/export_chat.py examples/demo.json examples/demo.html
python scripts/verify.py examples/demo.html --source examples/demo.json
```

可选的断网 Chromium 测试会实际打开本地 HTML，并检查主题切换、搜索、计算器和文件下载。

```bash
python -m pip install playwright
python -m playwright install chromium
python scripts/verify.py examples/demo.html --source examples/demo.json --browser --demo
```

对自己的对话执行导出时，可用严格模式和独立报告路径。

```bash
python scripts/export_chat.py conversation.json archive.html --report archive.report.json --strict
python scripts/verify.py archive.html --source conversation.json
```

导出器默认在 HTML 旁写入同名的 `.report.json`。严格模式在出现保真提醒时返回退出码 `2`，同时保存 HTML 和报告。两个示例含待确认的重建项，因此也会触发这个退出码。验证脚本用 `errors` 记录结构或运行检查失败，用 `fidelity_warnings` 记录保真提醒。

### 输入格式

创建 UTF-8 JSON，按对话顺序填入消息。附件和图形路径以 JSON 文件所在目录为基准。完整样例见 [demo.json](examples/demo.json) 和 [visual-regression.json](examples/visual-regression.json)。

```json
{
  "title": "研究笔记",
  "scope": "当前可访问的对话",
  "messages": [
    {"role": "user", "content": "请保留公式和参考资料。"},
    {"role": "assistant", "content": "公式为 \\(E=mc^2\\)。\n\n[[attachment:paper]]\n\n[[cite:paper#page=3]]"}
  ],
  "attachments": [
    {"id": "paper", "path": "files/paper.pdf", "name": "参考资料.pdf"}
  ]
}
```

| 写法 | 用途 |
| --- | --- |
| `[[attachment:paper]]` | 在正文里插入附件下载按钮。支持内嵌常见图片。 |
| `[[cite:paper#page=3]]` | 在支持 PDF 预览的浏览器里打开原附件并定位到物理第 3 页。 |
| `[[widget:diagram]]` | 在对应位置插入 `widgets` 中同 ID 的本地图形或交互组件。 |

静态图形使用 `kind` 与 `source` 指定格式和文件。交互组件使用 `html` 与可选 `js` 指定经过审查的本地代码。用 `fidelity`、`reference`、`review` 记录来源及验收状态。更完整的字段示例见 [SKILL.md](SKILL.md)。

## 支持范围

| 内容 | 导出方式 |
| --- | --- |
| 原消息和代码 | 按角色和顺序渲染 Markdown，将源 JSON 一并内嵌，可复制单条原文或保存整个 JSON。 |
| 数学公式和表格 | 构建时将 LaTeX 预渲染为 SVG；未能渲染的公式保留源码并记录提醒。 |
| 图片和静态图形 | 内嵌已取得的图形文件字节。SVG 会检查内部引用与外部资源。远程图片需要提供本地文件才能嵌入。 |
| 附件和 PDF 引用 | 原附件可按原字节下载。PDF 页码预览取决于浏览器的 PDF 查看器。 |
| 交互组件 | 可嵌入经审查的本地 HTML 和 JavaScript。重建依赖可访问的原组件、源码或明确的行为规则。 |
| 归档阅读 | 支持目录、搜索高亮、浅色和深色主题、复制原文以及打印。搜索覆盖可见正文，需要检索原始文本时可下载源 JSON。 |

导出范围取决于实际提供的源消息和资源。编辑历史、不可访问的分支、账号功能和依赖远程服务的组件仍受原平台限制。大型附件会增加 HTML 的体积和浏览器内存占用。分享 HTML 时，接收者也能提取内嵌的源 JSON 和附件。

## 验收记录

| 示例 | 已通过 | 保真记录 |
| --- | --- | --- |
| [交互示例](examples/demo.verify.json) | 源 JSON 与附件字节、两处公式、表格、搜索、滑块与重置、主题切换、离线下载。 | 组件标记为重建，原始界面对照待完成。 |
| [图形回归](examples/visual-regression.verify.json) | 四张 SVG 与样例源文件字节一致，内部引用检查通过，Chromium 可离线打开。 | 图形相对于原平台界面的逐图人工对照仍为 `pending`。 |

两个示例都在离线 Chromium 会话中运行，测试期间无 HTTP(S) 请求及 JavaScript 页面异常。PDF 页码定位需要使用实际 PDF 在目标浏览器上验证。

## 项目文件

| 文件 | 内容 |
| --- | --- |
| [SKILL.md](SKILL.md) | 导出流程、输入约定和验收标准 |
| [scripts/export_chat.py](scripts/export_chat.py) | 将源 JSON 与本地资源打包为 HTML |
| [scripts/render_math.cjs](scripts/render_math.cjs) | 构建期公式渲染 |
| [scripts/visual.py](scripts/visual.py) | 静态图资源检查与嵌入 |
| [scripts/verify.py](scripts/verify.py) | 字节、文档结构和可选浏览器验证 |
| [examples/](examples/) | 可下载 HTML、构建输入与验证报告 |

## 许可证

本项目采用 [MIT License](LICENSE)。
