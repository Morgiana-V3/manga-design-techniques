# 漫画分镜技巧 · Agent 维护与拓展指南

本仓库是一份可离线使用的简体中文漫画分镜技法图册。每个案例回答两个问题：**这个画面手法适合哪些叙事情境**，以及**如何画出/用什么提示词生成了这张示范图**。

如果你是拉取本仓库进行拓展的开发者或 AI Coding Agent（Codex / Claude Code / Cursor / Antigravity 等），请按本指南执行新增、修订与验收。

---

## 1. 仓库结构与红线约束

### 核心文件说明
- `index.html`：单文件离线交互式图册，内置 `script#catalog`（JSON 目录），按分类展示卡片、正负提示词、拼版镜头切换、放大与原图保存。
- `无注释原图/`：完整画页原图。单镜头默认保存 NovelAI V5 返回的原始 PNG（含内嵌元数据）；拼版案例保存核准后的完整拼版。
- `简体注释图/`：同编号、同名的 PNG。保留原图像素，在下方的白底注释区只列技法名和三类常用场景。构图、画法和案例对照留在网页折叠区。
- `制作用源图/<案例id>/`：可重建多镜头拼版案例（如 `#60/#61/#67/#72`）的原生单镜回图，供 `tools/validate.py` 核对 SHA-256、提示词与逐像素重建。
- `tools/`：维护工具链：
  - `tools/catalog.py`：在 `index.html` 与临时 JSON 之间导出/导入目录。
  - `tools/annotate.py`：依据 HTML 或外部 JSON 目录生成 `简体注释图/`（支持 `--catalog` 与 `--update-size`）。复刻历史版带组合用法的底注时可加 `--legacy-methods`。
  - `tools/validate.py`：离线全量校验工具。
  - `tools/build_readme.py`：依据 `index.html` 自动重建 `README.md` 中的全部注释图鉴。

### 红线约束（禁止事项）
1. **禁止删除 `制作用源图/`**：校验脚本依赖它重建并核验拼版案例。
2. **禁止破坏既有编号与稳定 `id`**：新增案例必须使用下一个连续编号 `n`，保留已有案例顺序、稳定 `id`、别名与链接。
3. **禁止提交敏感信息与临时文件**：服务 API Key 只在运行时通过环境变量提供，严禁写入代码、JSON 或文档；`catalog.json`、日常试抽、退稿与局部裁图只留在本地临时工作区（如 `workspace/`、`drafts/`），不得提交。
4. **禁止将某次发布的案例总数写死在文档中**：数量以 `index.html` 中实际 `catalog` 为准（`build_readme.py` 会自动统计）。

---

## 2. 两种拓展模式（先确认当前目标）

本仓库不包含内置的生图客户端，图片可以由你接入本地生图工具/MCP、手动提供，或由用户自行生成后交由 Agent 完成整理、拼版、注释与入库。

- **模式 A：主仓库标准模式（NovelAI Diffusion V5，默认）**
  - 默认运行的 `tools/catalog.py import` 与 `tools/validate.py` 会**严格核验**单镜头 PNG 与拼版源图的 `Software == "NovelAI"`、`Source` 前缀为 `NovelAI Diffusion V5`，以及目录正负原词、种子与 PNG 内嵌 `Description`/`Comment` 逐字一致。
  - 适用于向主仓库贡献或希望严格保持原画风与可复现校验的拓展。
- **模式 B：Fork 自定义拓展模式（其他 AI 模型或手绘）**
  - 如果你 Fork 本仓库并用 Flux / SD / Midjourney / Gemini / 手绘来搭建自己的分镜图册，可在导入与校验时追加 `--allow-custom-source`：
    - `python tools/catalog.py import catalog.json --allow-custom-source`
    - `python tools/validate.py --allow-custom-source`
  - 该模式会跳过 NovelAI V5 元数据核验，但仍完整检查目录字段、编号连续性、文件尺寸、注释图原画区域 RGBA 逐像素一致与拼版重建。

---

## 3. 分类体系与基础风格模板

### 现有 7 大分类
新增案例时优先归入现有分类：
1. `格框与版式`
2. `景别与机位`
3. `动作与视线`
4. `节奏与信息`
5. `时空与蒙太奇`
6. `对白与声音`
7. `多人场面与密集分镜`

> 若确需新增第 8 个分类，须同步在 `index.html` 的 `<style>` 中补充对应的 `[data-group="新分类名"] { --glyph: url("data:image/svg+xml,..."); }` 图标样式。

### NovelAI V5 基准画风与角色提示词（模式 A 推荐沿用）

**基础画风段（正向词开头）**：
```text
0.7::artist:wool bl::, 0.8::artist:saeki shun::, greyscale, comic, screentones, high contrast,

A black-and-white manga page with clean finished ink linework and crisp tapered contours. The drawing uses solid black shapes with distinct mid-gray screentones and clean paper white. Expressive anime-style faces with economical facial lines.

Use fine regular screentones selectively for flat tones and selected shadows. Use structural hatching only where useful. Keep the deepest shadows solid black. Render reflected light on dark hair and dark materials as restrained gray highlights formed by fine screentones or closely spaced ink strokes following the surface. Keep these gray highlights darker than the white paper. Reserve pure white highlights on dark surfaces for a few small glints.

Vary detail and background density to support each panel's focus. Keep important expressions and actions unobstructed.

very aesthetic, masterpiece
```

**常驻主人公设定（需要人物出镜时沿用；环境或物件即可说明手法时可省略人物）**：
```text
The only recurring schoolgirl is an ordinary Japanese high school student, unadorned bare head, one simple low dark ponytail tied with a plain elastic, a few uneven straight bangs and longer strands beside her cheeks, calm half-lidded eyes (jitome) with relaxed horizontal upper lids. She wears a plain white short-sleeve sailor blouse with dark sailor collar and two narrow white stripes, simple dark neckerchief, plain dark pleated skirt, school loafers. Keep the same face, ponytail and sailor uniform in every one of her shots.
```

**全局负向词**：
```text
lowres, blurry, worst quality, very displeasing, jpeg artifacts, unfinished, sketch, watermark, signature, logo, 3d, photorealistic, painterly, watercolor (medium), shiny skin, spot color, bad anatomy, bad hands
```

---

## 4. 选题、出图与视觉验收标准

### 4.1 选题与考据
1. **先查重与溯源**：检查现有目录中是否已有同类技法。若可以更清楚地回答同一个教学问题，优先修订旧条目并沿用原编号与 `id`；若立项新条目，须明确它与最接近旧例的可见差别。
2. **外语与学术术语规范**：为已有学名或行业原词的技法立项时，记入 `originalTerm` 和可搜索的 `aliases`，并在 `originLabel` 标明出处类型（如 `日语原词`、`英语原词`、`研究原词`），在 `sources` 中附可访问的原始参考链接与它支持的具体判断（`claim`）。
3. **写清范围边界**：若原词涵盖多种画法、本页只示范其中一种（例如变形替代格有多种形式，烟团只是其中一种），须在 `methods` 中明确说明。

### 4.2 生图前先定“可检验画面条件”
写提示词之前，先列出能从成品图直接核对的硬条件。例如：
- 过肩正反打：必须有两个机位、前景肩膀归属明确、相向视线对应；
- 无框格：能辨认格间阅读关系，同时人物背/肩/腰保持连贯；
- 明确写清谁在画内、谁在画外、动作的前后状态，以及需要留白的位置。

### 4.3 画面与表情复核
1. **原尺寸 + 缩略图双检**：打开原尺寸检查整页读序、身形与手的归属、视线和镜头连续性；再缩小到卡片尺寸，确认目标技法能否一眼读出。
2. **表情专门检查**：先明确角色刚看见或听见了什么，再单独看脸与整格。抬眼要能沿瞳孔找到目标，倾听要能认出说话人，反应格能看出情绪变化。半垂眼是常态，配合眉峰、眼睑、嘴角表现惊讶、松气或克制。出现**双眼失焦、嘴与下巴粘连、情绪与剧情相反**时退回重画。剪影则重点看侧脸轮廓与肢体姿态是否清晰。
3. **如实记录参数**：采用哪张图，就保存哪张图的实际正向、负向、种子和模型（模式 A 须与 PNG `Description`/`Comment` 交叉核对；保留大小写、权重、换行与标点）。

### 4.4 多镜头拼版制作规范
- 适用于单次生成难以稳定控制的多人场面、跨格叠置或分镜组合（注：`#07`、`#22` 为早期 `.webp` 拼版格式，**新增拼版一律采用下述可重建格式**）。
- 将各镜头的原始回图放入 `制作用源图/<案例id>/`。
- 使用 Pillow 在纯白 `RGB` 画布上按顺序合成，每个镜头记录：
  - `sourceFile`：相对路径（如 `制作用源图/overlap-panels/overlap-panels-r3.png`）
  - `sourceSha256`：源图文件的 64 位小写 SHA-256
  - `layout.crop`：`[left, top, right, bottom]`（源图裁切框，像素整数，右下不含）
  - `layout.dest`：`[left, top, right, bottom]`（目标画布落版框，像素整数，右下不含）
- **关键算法要求**：缩放裁切块时**必须使用 `Image.Resampling.LANCZOS`**，以便与 `tools/validate.py` 的重建校验逐像素一致：
  ```python
  page = Image.new("RGB", (page_w, page_h), "white")
  for shot in shots:
      with Image.open(shot["sourceFile"]) as donor:
          crop = tuple(shot["layout"]["crop"])
          dest = tuple(shot["layout"]["dest"])
          tile = donor.convert("RGB").crop(crop)
          resized = tile.resize((dest[2] - dest[0], dest[3] - dest[1]), Image.Resampling.LANCZOS)
          page.paste(resized, dest[:2])
  page.save(f"无注释原图/{n:02d} {term}.png", format="PNG")
  ```
- 同一张源图裁出多个区域时，对应镜头沿用同一 `sourceFile`、`sourceSha256` 与生成记录，分别保存各自的 `layout.crop` 与 `layout.dest`。

---

## 5. Catalog JSON 结构与模板

### 字段说明
| 字段 | 必填 | 说明 |
| :--- | :---: | :--- |
| `n` | 是 | 连续正整数，从 `1` 开始并与数组顺序一致 |
| `id` | 是 | 唯一 URL 安全标识符（仅限 `A-Za-z0-9._~-`，如 `radio-balloon`） |
| `term` | 是 | 简体中文技法名（可带括号副标题，如 `电波气泡` 或 `主格（大格揭示）`） |
| `group` | 是 | 所属分类名（须与现有分类一致或已在 HTML 中注册图标） |
| `aliases` | 是 | 非空字符串数组，用于网页搜索（别名、英文/日语原词等） |
| `scenes` | 是 | **严格 3 项**非空字符串，描述可迁移的叙事情境，如「受惊后开口」「强忍眼泪作答」。不写排版和绘制步骤 |
| `src` | 是 | 无注释原图相对路径（`无注释原图/<两位编号> <技法名>.png`） |
| `notedSrc` | 是 | 简体注释图相对路径（`简体注释图/<两位编号> <技法名>.png`，须与 `src` 同名且为 `.png`） |
| `width` / `height` | 是 | 无注释原图实际宽高（像素整数） |
| `notedWidth` / `notedHeight` | 是 | 简体注释图实际宽高（像素整数） |
| `prompts` | 是 | 非空镜头数组；每项必填 `key`（页内唯一）、`label`、`positive`、`negative`；模式 A 另须提供 `seed`、`sourceModel`，拼版另须提供 `sourceFile`、`sourceSha256`、`layout` |
| `originalTerm` / `originLabel` | 否 | 文献/外语原词及其出处标签（如 `日语原词`、`英语原词`、`研究原词`） |
| `methods` | 否 | 2～3 条可照着画的简体中文画法或组合用法说明（展示于网页折叠区） |
| `sources` | 否 | 参考出处数组，每项含 `title`、`url`（`http://` 或 `https://`）、`claim`（该出处支持的具体判断） |

### 单镜头新增模板
```json
{
  "n": 77,
  "id": "example-technique",
  "term": "示例技法名",
  "originalTerm": "Example Term",
  "originLabel": "研究原词",
  "group": "格框与版式",
  "aliases": ["示例别名", "Example Term"],
  "scenes": ["适用场景一", "适用场景二", "适用场景三"],
  "methods": [
    "第一条可照着画的构图或分格要点。",
    "第二条视线、节奏或避坑要点。"
  ],
  "sources": [
    {
      "title": "作者或机构 · 文章/论文标题",
      "url": "https://example.com/reference",
      "claim": "说明该出处支持了哪一条具体判断。"
    }
  ],
  "src": "无注释原图/77 示例技法名.png",
  "notedSrc": "简体注释图/77 示例技法名.png",
  "width": 832,
  "height": 1216,
  "notedWidth": 832,
  "notedHeight": 1480,
  "prompts": [
    {
      "key": "example-technique",
      "label": "整页",
      "model": "nai-diffusion-5-full",
      "sourceModel": "NovelAI Diffusion V5 0ADF9AB7",
      "sourceSha256": "<64位小写sha256，可选>",
      "seed": 1234567890,
      "positive": "<完整正向提示词原文>",
      "negative": "<完整负向提示词原文>"
    }
  ]
}
```

---

## 6. 标准更新流水线（CLI 闭环）

依赖环境：Python 3.9+，`pip install -r requirements.txt`（Pillow）。Linux/macOS 如缺少中文字体，可将环境变量 `MANGA_FONT_DIR` 指向思源宋体 / Noto CJK SC 所在目录。

按以下顺序在仓库根目录执行：

```bash
# 1. 导出当前 HTML 目录到临时 JSON
python tools/catalog.py export catalog.json

# 2. 将无注释原图放入 无注释原图/（若是拼版，同时将原生回图放入 制作用源图/<id>/）
#    并在 catalog.json 末尾追加新条目（width/height/notedWidth/notedHeight 可先填 0 占位）

# 3. 依据 catalog.json 生成简体注释 PNG，并自动回填实际宽高到 catalog.json
python tools/annotate.py --catalog catalog.json --update-size <new-id>

# 4. 校验并写回 index.html（Fork 自定义非 NAI 图像时追加 --allow-custom-source）
python tools/catalog.py import catalog.json

# 5. 删除临时 catalog.json（勿提交）
# Windows PowerShell: Remove-Item catalog.json
# macOS / Linux:      rm catalog.json

# 6. 运行全量离线校验（Fork 自定义来源时追加 --allow-custom-source）
python tools/validate.py

# 7. 同步更新 README.md 图鉴（需要全部展开时追加 --expand-all）
python tools/build_readme.py
```

> 替换已有定稿时，先在本地工作区保留旧图与旧词的可恢复副本，再同步更新原图、注释图、HTML 目录与 README。

---

## 7. 交付前浏览器验收清单

命令行校验通过后，在本地浏览器离线打开 `index.html`，逐项确认：
1. 沿画册滚动到最后一个分类，确认新案例图片正常加载、无比例变形。
2. 通过左侧分类导航与搜索框（快捷键 `/`）检索新案例的编号、技法名、别名和场景，确认命中准确。
3. 选两张卡片分别切换「原图 / 提示词」，确认状态相互独立；验证正负原词复制内容完整无截断；拼版案例验证下拉切换各镜头正常。
4. 点击原图放大查看，确认离线状态下「打开原图」正常、关闭弹窗后回到原阅读位置。
5. 分别在桌面宽屏与移动端窄屏宽度下核对排版、图名、三类场景与「辨认与画法 / 组合用法」折叠区显示完整。
