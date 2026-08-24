# OmniFood8K 讲义 PDF 生成实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将 `reports/OmniFood8K学习讲义.md`（已定稿的中文讲义，10 章 + 2 附录）生成一份排版优美、中文显示正常、适合教学与复习的 PDF，输出到 `reports/OmniFood8K学习讲义.pdf`。

**Architecture:** Markdown → 结构化 HTML（带定制 CSS）→ WeasyPrint 渲染 PDF → Poppler（pdftoppm）转 PNG 逐页视觉检查。WeasyPrint 对中文字体、表格、代码块、页眉页脚的 CSS 控制最灵活，是本任务首选；若环境无法安装 WeasyPrint，退而使用 reportlab 手工排版（需自行处理中文字体注册）。

**Tech Stack:** Python 3.10+、weasyprint（首选）、markdown 库或 pandoc（MD→HTML）、Poppler 的 pdftoppm（视觉检查）、Windows 自带中文字体（`C:\Windows\Fonts\msyh.ttc` 微软雅黑 / `msyhbd.ttc` 粗体 / `consola.ttf` 等宽）。

## Global Constraints

- 源文件：`reports/OmniFood8K学习讲义.md`（UTF-8，勿改动内容；如需微调排版可在 HTML/CSS 层解决）。
- 输出文件：`reports/OmniFood8K学习讲义.pdf`，A4 纵向。
- 中文必须正常显示：禁止豆腐块/乱码。优先使用系统已装字体；使用 `@font-face` 或 CSS `font-family` 指定微软雅黑；如用思源黑体需确认文件存在。
- 结构要求（按优先级）：封面页 → 目录 → 章节标题层级（H1/H2/H3）→ 表格 → 代码块（等宽字体 + 浅色底 + 边框）→ 每章"本章小结" → 页眉（讲义名）/页脚（页码）。
- 页面排版：页边距约 2cm；行距 1.5 左右；标题与正文对比清晰；表格不溢出页边。
- 必须执行"渲染 + 视觉验证"：用 pdftoppm 至少抽查 6 页 PNG（封面、目录、含表格页、含代码页、含中文正文页、附录页），人工/视觉模型确认无乱码、无截断、无溢出。
- 验证通过后提交 git：`git add reports/OmniFood8K学习讲义.pdf docs/superpowers/plans/2026-08-24-omnifood8k-lecture-pdf.md`。
- 执行本计划前，先完整读取 `pdf` 技能的 `SKILL.md`（C:/Users/wym/.codex/plugins/cache/openai-primary-runtime/pdf/<version>/skills/pdf/SKILL.md，路径可按实际版本调整），并遵循其 render-and-verify 工作流。

---

## Task 1: 准备环境、字体与工作目录

**Files:**
- Create: `pdfwork/`（临时工作目录，生成后删除或保留均可）

**Interfaces:**
- Produces: 可用的 Python 环境（`omnifood8k` 或新建 `pdfbuild` 环境）与中文字体清单。

- [ ] **Step 1: 确认 Python 环境**

```powershell
conda activate omnifood8k
python -c "import sys; print(sys.version)"
```

- [ ] **Step 2: 安装 WeasyPrint**

```powershell
pip install weasyprint
```

若报 GTK/系统依赖错误（Windows 下 weasyprint ≥ 53 需 `GTK3 Runtime`），fallback：安装报告推荐版本或改用 reportlab（见 Global Constraints）。记录实际安装结果。

- [ ] **Step 3: 确认中文字体存在**

```powershell
Test-Path C:\Windows\Fonts\msyh.ttc
Test-Path C:\Windows\Fonts\msyhbd.ttc
Test-Path C:\Windows\Fonts\consola.ttf
```

Expected: 至少 `msyh.ttc` 为 True。若都不存在，用 `Get-ChildItem C:\Windows\Fonts\*.tt* | Select-Object Name` 列出可用的中文字体并记入笔记。

- [ ] **Step 4: 创建工作目录**

```powershell
mkdir pdfwork
```

- [ ] **Step 5: Commit 环境准备记录（可选）**

```bash
git add pdfwork/ 2>/dev/null || true
```

---

## Task 2: Markdown → HTML 转换

**Files:**
- Create: `pdfwork/讲义.html`
- Create: `pdfwork/convert.py`

**Interfaces:**
- Consumes: `reports/OmniFood8K学习讲义.md`
- Produces: `pdfwork/讲义.html`（含目录锚点、代码块、表格的语义化 HTML）

- [ ] **Step 1: 安装 markdown 转换依赖**

```powershell
pip install markdown
```

- [ ] **Step 2: 编写转换脚本 `pdfwork/convert.py`**

```python
import markdown
from pathlib import Path

src = Path(r"reports/OmniFood8K学习讲义.md")
html_body = markdown.markdown(
    src.read_text(encoding="utf-8"),
    extensions=["tables", "fenced_code", "toc"],
)
html_body = html_body.replace("<table>", '<table class="nice-table">')
html_body = html_body.replace("<pre>", '<pre class="code-block">')
Path("pdfwork/讲义.html").write_text(html_body, encoding="utf-8")
print("html written, length:", len(html_body))
```

注意：若 `toc` 扩展生成的目录不符合要求，可在 Task 3 里手写目录（从讲义"目录"一节抽取锚点）。

- [ ] **Step 3: 运行并检查输出**

```powershell
python pdfwork/convert.py
```

Expected: 打印 `html written`，`pdfwork/讲义.html` 存在且包含 `<table>`、`<pre>`、`<h2>` 等标签。

---

## Task 3: 编写 CSS 与封面

**Files:**
- Create: `pdfwork/style.css`
- Modify: `pdfwork/讲义.html`（注入 CSS 与封面结构）

**Interfaces:**
- Produces: 带完整样式的 HTML，Task 4 直接渲染。

- [ ] **Step 1: 编写 `pdfwork/style.css`**

核心要求：A4 页面、中文字体、封面、目录、表格、代码块、页眉页脚。参考骨架：

```css
@page {
  size: A4;
  margin: 2cm 2cm 2.2cm 2cm;
  @top-center { content: "OmniFood8K 食物营养估计讲义"; font-size: 9pt; color: #888; }
  @bottom-center { content: counter(page) " / " counter(pages); font-size: 9pt; color: #888; }
}
@page cover { @top-center { content: none; } @bottom-center { content: none; } }

body {
  font-family: "Microsoft YaHei", "微软雅黑", sans-serif;
  font-size: 11pt;
  line-height: 1.6;
  color: #222;
}

h1 { font-size: 20pt; color: #1a5276; border-bottom: 3px solid #1a5276; padding-bottom: 6px; }
h2 { font-size: 16pt; color: #1a5276; margin-top: 1.2em; }
h3 { font-size: 13pt; color: #2c3e50; }

.cover {
  page: cover;
  text-align: center;
  margin-top: 6cm;
}
.cover h1 { font-size: 26pt; border: none; }
.cover p { color: #555; font-size: 12pt; }

table.nice-table {
  border-collapse: collapse;
  width: 100%;
  font-size: 10pt;
  margin: 0.6em 0;
}
table.nice-table th { background: #1a5276; color: #fff; padding: 6px 8px; }
table.nice-table td { border: 1px solid #bbb; padding: 5px 8px; }
table.nice-table tr:nth-child(even) { background: #f4f8fb; }

pre.code-block {
  background: #f6f8fa;
  border: 1px solid #ddd;
  border-radius: 4px;
  padding: 10px;
  font-family: Consolas, "Courier New", monospace;
  font-size: 9.5pt;
  white-space: pre-wrap;
  page-break-inside: avoid;
}

blockquote {
  border-left: 4px solid #1a5276;
  margin: 0.8em 0;
  padding: 4px 12px;
  background: #f0f6fb;
  color: #333;
}
```

- [ ] **Step 2: 修改 `pdfwork/讲义.html` 注入 CSS 与封面**

在 `<head>` 中加入 `<link rel="stylesheet" href="style.css">`，在 `<body>` 最前面插入封面：

```html
<div class="cover">
  <h1>OmniFood8K 食物营养估计</h1>
  <p>从论文到 Demo 的完整讲义</p>
  <p>—— 单张 RGB 图像预测营养值的端到端框架 ——</p>
  <p style="margin-top:2cm; font-size:10pt;">教学 / 复习讲义 · 2026-08</p>
</div>
<div style="page-break-after: always;"></div>
```

- [ ] **Step 3: 手工处理目录锚点**

若 markdown `toc` 扩展的链接不生效，从讲义"目录"一节生成带锚点的列表：

```html
<h2>目录</h2>
<ul>
  <li><a href="#第-1-章-背景与任务我们到底在解决什么问题">第 1 章 背景与任务</a></li>
  <li><a href="#第-2-章-数据集omnifood8k-与-nutritionsynth-115k">第 2 章 数据集</a></li>
  <!-- 其余章节同理，锚点规则：小写、空格转 -、去标点 -->
</ul>
```

验证：在浏览器打开 `pdfwork/讲义.html`，确认中文显示、表格、代码块样式正常。

---

## Task 4: WeasyPrint 渲染 PDF

**Files:**
- Create: `reports/OmniFood8K学习讲义.pdf`

**Interfaces:**
- Consumes: `pdfwork/讲义.html` + `pdfwork/style.css`
- Produces: 初版 PDF。

- [ ] **Step 1: 运行渲染**

```powershell
python -m weasyprint pdfwork/讲义.html reports/OmniFood8K学习讲义.pdf
```

若 HTML 中 CSS 用相对路径引用失败，改用 `base_url`：

```python
from weasyprint import HTML
HTML("pdfwork/讲义.html", base_url="pdfwork").write_pdf("reports/OmniFood8K学习讲义.pdf")
```

- [ ] **Step 2: 检查 PDF 基本信息**

```powershell
python -c "import pypdf; r=pypdf.PdfReader(r'reports/OmniFood8K学习讲义.pdf'); print('pages:', len(r.pages))"
```

Expected: 页数约 15–25 页（若远少于预期说明内容被截断）。

---

## Task 5: 渲染 PNG 视觉检查并修复

**Files:**
- Create: `pdfwork/pages/`（PNG 预览）

**Interfaces:**
- Produces: 至少 6 张抽查页 PNG；修复清单（如有问题）。

- [ ] **Step 1: 用 Poppler 转 PNG**

```powershell
mkdir pdfwork\pages
pdftoppm -png -r 80 reports/OmniFood8K学习讲义.pdf pdfwork/pages/page
```

若系统没有 pdftoppm，用 pymupdf（fitz）：

```powershell
pip install pymupdf
python -c "import fitz; d=fitz.open(r'reports/OmniFood8K学习讲义.pdf'); [p.get_pixmap(dpi=80).save(f'pdfwork/pages/page-{i+1:03d}.png') for i,p in enumerate(d)]"
```

- [ ] **Step 2: 抽查关键页**

至少检查：第 1 页（封面）、第 2 页（目录）、任一含表格页、任一含代码页、任一含中文正文页、附录页。检查点：

- 中文无豆腐块/乱码；
- 表格未溢出页边、表头不重复导致错乱；
- 代码块完整、无截断、无跨页断裂；
- 标题层级清晰；页眉/页码正常；无大片空白。

- [ ] **Step 3: 修复问题并重渲染**

常见修复：
- 中文乱码 → 检查字体名是否匹配系统字体（`msyh.ttc` 对应 "Microsoft YaHei"）；
- 代码块断裂 → CSS 加 `page-break-inside: avoid;`；
- 表格溢出 → 字号调小或 `table { table-layout: fixed; word-break: break-all; }`；
- 目录锚点失效 → 手动写目录。

每修一次重新执行 Task 4 Step 1 并回到本步复查，直到抽查页全部通过。

---

## Task 6: 最终交付与提交

**Files:**
- Modify: `reports/OmniFood8K学习讲义.pdf`（终版）

- [ ] **Step 1: 终检**

确认 `reports/OmniFood8K学习讲义.pdf` 存在、可打开、页数合理、抽查页无问题。

- [ ] **Step 2: 提交 git**

```powershell
git add reports/OmniFood8K学习讲义.pdf docs/superpowers/plans/2026-08-24-omnifood8k-lecture-pdf.md
git commit -m "docs: add formatted lecture PDF and generation plan"
```

- [ ] **Step 3: 清理临时文件（可选）**

```powershell
Remove-Item -Recurse -Force pdfwork
```

（若保留 `pdfwork` 供后续改版复用，则跳过并在交付说明中注明。）

---

## Self-Review 记录

- 源文件与输出路径已明确；中文字体、A4、页眉页脚、封面、目录、表格、代码块均有约束。
- 渲染后必须做 PNG 视觉检查（至少 6 页），符合 pdf 技能的 render-and-verify 要求。
- 若 WeasyPrint 不可用，任务 1 中已给出 reportlab fallback 提示；执行 agent 应据实际环境选择并记录。
- 讲义内容不得改动，排版问题一律在 HTML/CSS 层解决。
