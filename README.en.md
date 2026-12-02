<h1 align="center">Offline Chat Export</h1>

<p align="center"><strong>Archive a chat, its formulas, and its attachments in one interactive HTML file.</strong></p>
<p align="center">Search the conversation, read equations, use embedded calculators, and recover source messages and attachments offline.</p>
<p align="center"><a href="README.md">简体中文</a> · <strong>English</strong></p>

<p align="center">
  <a href="#use-in-chatgpt">ChatGPT guide</a> ·
  <a href="#preview">Preview</a> ·
  <a href="#command-line">Command line</a> ·
  <a href="#supported-content">Supported content</a> ·
  <a href="LICENSE">MIT</a>
</p>

## Preview

These screenshots show the same part of a conversation. The exported HTML keeps the response and its Drawer mockup, with a table of contents on the left and search at the top. Select either image to view it at full size.

### Original ChatGPT conversation

[![Drawer mockup in the original ChatGPT response](docs/chatgpt-original.png)](docs/chatgpt-original.png)

### Exported offline HTML

[![Exported offline page with the navigation sidebar, toolbar, and Drawer mockup](docs/exported-html.png)](docs/exported-html.png)

### Downloadable examples

| Download | What to try |
| --- | --- |
| [Interactive HTML demo](examples/demo.html) | Browse two messages, two equations, and a table. Move the calculator slider and download the embedded text attachment. |
| [Graphics regression demo](examples/visual-regression.html) | Inspect four reconstructed SVGs with relationships, dashed outlines, intersections, and an arrow showing movement. |

On each GitHub file page, select **Download raw file**, save the HTML, and open it in a browser. The demos use the bundled sample data and show the exporter's Chinese interface.

## Use in ChatGPT

1. Download the [skill ZIP](https://github.com/zwq-uestc/chatgpt-chat-export/archive/refs/heads/main.zip).
2. Open the conversation you want to archive and upload the ZIP at the end. It includes [SKILL.md](SKILL.md), the export scripts, and the examples.
3. Send the prompt below. Download the resulting HTML and open it locally. The [original Chinese prompt](README.md#在-chatgpt-中使用) is also available.

```text
Follow the attached Offline Chat Export Skill v1.1 to export the complete current conversation as a high-fidelity, interactive, single-file offline HTML document.

Preserve the original text, math formulas, tables, code, attachments, citations, and interactive components.

Pay particular attention to visual fidelity:

- Embed original SVGs and images directly whenever possible. Avoid unnecessary redrawing.
- Preserve the full structure of flowcharts, dependency diagrams, geometric diagrams, and data charts.
- Keep all arrows, connections, nodes, dashed lines, colors, boundaries, layers, and labels.
- If an original graphic is unavailable, reconstruct its original structure at high fidelity and review each graphic against the reference.
- Verify visual completeness for each graphic, including its details and relationships.
- Clearly report anything that could not be recovered or verified.

Prefer reusing scripts from the skill package. After validation, provide the HTML file directly for download.
```

The default scope includes the accessible messages in the active conversation through the export request. For an older conversation, run the prompt in that conversation or provide an export and any original attachments you can access. Use the ZIP to reuse the bundled scripts. If you upload only `SKILL.md`, execution depends on the assistant's available tools.

## Command line

Use Python 3.10 or newer to build archives. For conversations with equations, install Node.js and MathJax 3. Once built, the HTML opens directly in a browser.

```bash
git clone https://github.com/zwq-uestc/chatgpt-chat-export.git
cd chatgpt-chat-export
python -m pip install -r requirements.txt
npm install --no-save --no-package-lock mathjax-full@3

python scripts/export_chat.py examples/demo.json examples/demo.html
python scripts/verify.py examples/demo.html --source examples/demo.json
```

Optional offline Chromium checks test search, theme switching, calculator behavior, and downloads in the local HTML.

```bash
python -m pip install playwright
python -m playwright install chromium
python scripts/verify.py examples/demo.html --source examples/demo.json --browser --demo
```

For your own archive, you can enable strict mode and specify a report path.

```bash
python scripts/export_chat.py conversation.json archive.html --report archive.report.json --strict
python scripts/verify.py archive.html --source conversation.json
```

By default, the exporter writes a matching `.report.json` beside the HTML. Strict mode exits with code `2` when it records a fidelity warning and still writes the HTML and report. Both examples return this code because they contain reconstructions awaiting review against the original interface. The verifier records failed checks in `errors` and fidelity warnings in `fidelity_warnings`.

### Input format

Create a UTF-8 JSON file with messages in conversation order. Attachment and graphic paths are relative to the JSON file. See [demo.json](examples/demo.json) and [visual-regression.json](examples/visual-regression.json) for complete examples.

```json
{
  "title": "Research notes",
  "scope": "Accessible conversation messages",
  "messages": [
    {"role": "user", "content": "Please keep the equation and reference."},
    {"role": "assistant", "content": "The equation is \\(E=mc^2\\).\n\n[[attachment:paper]]\n\n[[cite:paper#page=3]]"}
  ],
  "attachments": [
    {"id": "paper", "path": "files/paper.pdf", "name": "Reference.pdf"}
  ]
}
```

| Marker | Purpose |
| --- | --- |
| `[[attachment:paper]]` | Insert a download button for the original file. Common image formats can also display inline. |
| `[[cite:paper#page=3]]` | Open the attached PDF at physical page 3 in browsers with a compatible PDF viewer. |
| `[[widget:diagram]]` | Insert the local graphic or interactive component with the matching ID in `widgets`. |

Use `kind` and `source` for static graphics. For interactive components, point `html` and optional `js` to reviewed local code. Record provenance and review status in `fidelity`, `reference`, and `review`. [SKILL.md](SKILL.md) contains additional field examples.

## Supported content

| Content | Export behavior |
| --- | --- |
| Messages and code | Renders Markdown in role and message order. Copy individual messages or save the embedded source JSON. |
| Math and tables | Pre-renders LaTeX to SVG at build time. Formulas that fail to render retain their source and are reported. |
| Images and graphics | Embeds the bytes of available static assets. SVGs are checked for internal references and external resources. Remote images need local copies for offline embedding. |
| Attachments and PDF citations | Downloads original attachment bytes. Page previews depend on the browser's PDF viewer. |
| Interactive components | Embeds reviewed local HTML and JavaScript. Reconstruction depends on accessible source code, behavior rules, or a working reference. |
| Offline reading | Includes navigation, search highlighting, light and dark themes, original-text copying, and printing. Search covers visible text. Download the JSON to search the underlying source. |

Coverage depends on the supplied messages and assets. Edit history, inaccessible branches, account features, and remote components remain subject to the original platform's access limits. Large attachments increase file size and browser memory use. People you share an archive with can recover its embedded JSON and attachments.

## Verification

| Example | Verified | Fidelity status |
| --- | --- | --- |
| [Interactive demo](examples/demo.verify.json) | Source and attachment bytes, two equations, the table, search, slider and reset, theme switching, and offline downloads. | Calculator marked as reconstructed. Comparison with the original interface is pending. |
| [Graphics regression](examples/visual-regression.verify.json) | All four SVGs match the bundled source bytes. Internal references pass inspection and the HTML opens in offline Chromium. | Manual comparison to the original platform remains `pending`. |

Both demos ran in offline Chromium with zero HTTP(S) requests or JavaScript page errors. Test PDF page links with the actual PDF and the target browser.

## Project files

| Path | Purpose |
| --- | --- |
| [SKILL.md](SKILL.md) | Export workflow, input format, and verification criteria |
| [scripts/export_chat.py](scripts/export_chat.py) | Packages source JSON and local assets into HTML |
| [scripts/render_math.cjs](scripts/render_math.cjs) | Build-time equation rendering |
| [scripts/visual.py](scripts/visual.py) | Static asset inspection and embedding |
| [scripts/verify.py](scripts/verify.py) | Byte, structure, and optional browser checks |
| [examples/](examples/) | Downloadable HTML, build inputs, and verification reports |

## License

This project is licensed under the [MIT License](LICENSE).
