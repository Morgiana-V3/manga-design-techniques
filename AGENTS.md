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
- `docs/` 存放通用分镜技巧手册。从 [docs/README.md](docs/README.md) 可直接读到全文。附图优先引用正式图册，只有便于并排检查的补充图才另存 `docs/images/`。
- `docs/README.md` 是手册的唯一 Markdown 原文。`tools/build_notes.py` 从中生成离线手册和三个专题。图册的“读技法手册”通过稳定的案例 id 跳转。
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
  - 默认运行的 `tools/catalog.py import` 与 `tools/validate.py` 会**严格核验**单镜头 PNG 与仓库随附拼版源图的 `Software == "NovelAI"`、`Source` 前缀为 `NovelAI Diffusion V5`，以及目录正负原词、种子与 PNG 内嵌 `Description`/`Comment` 逐字一致。
  - 适用于向主仓库贡献或希望严格保持原画风与可复现校验的拓展。
- **模式 B：Fork 自定义拓展模式（其他 AI 模型或手绘）**
  - 如果你 Fork 本仓库并用 Flux / SD / Midjourney / Gemini / 手绘来搭建自己的分镜图册，可在导入与校验时追加 `--allow-custom-source`：
    - `python tools/catalog.py import catalog.json --allow-custom-source`
    - `python tools/validate.py --allow-custom-source`
  - 该模式会跳过 NovelAI V5 元数据核验，但仍完整检查目录字段、编号连续性、文件尺寸、注释图原画区域 RGBA 逐像素一致与拼版重建。

---

## 3. 分类体系与基础风格模板

### 现有分类
新增案例时优先归入现有分类：
1. `格框与版式`
2. `景别与机位`
3. `动作与视线`
4. `节奏与信息`
5. `时空与蒙太奇`
6. `对白与声音`
7. `多人场面与密集分镜`
8. `排线与光影`
9. `调优方案`（同一段情节的原稿与改稿，或多种试排）

> 若确需新增其他分类，须同步在 `index.html` 的 `<style>` 中补充对应的 `[data-group="新分类名"] { --glyph: url("data:image/svg+xml,..."); }` 图标样式。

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
4. **选题重在可迁移的画法**。颤动线、脸部竖线等可以比较落笔位置、方向和疏密，观察动作或表情的变化。只需认出一个常见图标就能讲完的内容，留作场景细节，不单独立项。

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

### 4.5 调优方案与分镜技巧手册

- 先保留原稿。一个具体问题对应一个条目，同一问题的几种改法放在一起。按 A、B、C 等顺序排列，各版内部注明读序。把保留条件和改动写清楚，例如固定台词和格框，只换第二格。替换的是单格时，复查其余格子是否一致。
- 缩到整页检查上下、左右、斜向的近似构图，再摊开对页检查站位、视线与道具。需要读者发现某个小变化时，可以保留相似镜头。
- 一节只解决一个能迁移到其他漫画的分镜问题。在 `docs/README.md` 内，每节先写 `<a id="案例id"></a>`，空一行，再用“## 两位序号　技法标题”起头，紧接对比图。先指出读者会看到什么、为什么产生这种阅读效果，再给能照着画的方案、应避免的误区和适用例外。用另一种情境或一个可操作的自检方法验证。具体版本、台词和格号仅供定位举例，正文不写单篇改稿记录。
- 对比图优先使用图册原图。新增教学拼版时尽量只改要讲的变量，保持原画比例，核对人物方向、手部、道具、气泡与读序。比较的对象或故事不同，明确比较的条件。教学拼版只用于手册，正式图签继续遵守场景注释约定。
- 每篇以相对链接标出图册原例和可核查的外部出处，区分教材观点与练习。手册目录根据分节锚点生成。通过 `tools/build_notes.py` 的 `STORIES`、`SPREADS`、`SCRIPTS` 分别维护格间叙事、跨页编排、剧本转分镜的顺序和试读题名。版名和问题取自图册。独立教学图可在 `FIGURES` 登记布局。
- 跨页例页的左右两版应等宽，各自中央是装订线。`tools/spreads.js` 与 `tools/spreads.css` 提供逐页查看和模拟中缝。剧本案例在原图后用“**原剧本**”标注原段，`tools/script-reader.js` 根据各版读序和 `layout.dest` 逐格揭示或遮挡。
- 修改手册后运行 `python tools/build_notes.py`，用 `--check` 核对同步状态。要导出带图、可独立分发的专题，使用 `python tools/export_topic.py script 剧本转分镜.html`，首个参数可取 `continuity`、`spreads` 或 `script`。
- 调优案例的制作用源图和透明植字层保存在仓库外。`comparison.sourceStorage` 为 `local` 时，`sourceFile` 相对于备份根目录，并以 `制作用源图/<案例id>/` 开头。将无注释成图的 SHA-256 记入 `comparison.artSha256`。仅公开成图、图文说明和重建所需的文字记录。保留原版随附的源图。
- 默认校验核对本机归档案例的成图哈希、注释图、分格位置、来源记录和章节。维护者另用 `python tools/validate.py --source-root "备份根目录"` 检查原生镜头的哈希、模型数据及拼版重建。缺少或损坏的备份会使该命令失败。
- “调优方案”仍按 4.4 为每个画格保留原生镜头和整数裁切框，同图复用时共享同一路径。将标题、格线、气泡和文字排成同尺寸的透明 RGBA PNG，保存在本机备份中本例的制作用源图目录。不要在植字层内混入底画。对照图可标出版本名和格号，页底仍只加名称和三个场景。
- 复原顺序见 `tools/validate.py` 的 `apply_comparison`。先按原生镜头重建 RGB 版面，再转灰阶，最后以透明度通道作为蒙版合入植字层。这样无需读者安装原排版字体即可核对印稿。普通案例沿用原流程。

```python
page = page.convert("L").convert("RGB")
with Image.open(lettering["sourceFile"]) as ink:
    page.paste(ink, (0, 0), ink.getchannel("A"))
```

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

### 调优方案附加字段

仅在 `group` 为 `调优方案` 时登记 `comparison` 对象。可导出目录后检索 `dialogue-angles` 查看实例。

| 字段 | 内容 |
| --- | --- |
| `question`、`summary` | 卡片提问与并排阅读时的观察提示 |
| `doc` | `docs/README.md#案例id`，锚点应对应本例 |
| `inset` | 可选的局部对照图。填写 `term`、`src`、`width`、`height` 及 `sourceSha256`。 |
| `lettering` | 透明植字层的 `sourceFile` 和 `sourceSha256` |
| `variants` | 至少两个版本，按版面顺序登记。每项含唯一名称 `label`、单版提示 `note` 和整图中的 `rect`。坐标与 `layout.dest` 同制，各版不重叠，每个画格完整落在一个版本内。 |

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

依赖环境：Python 3.9+，`pip install -r requirements.txt`（Pillow，生成笔记阅读页另用 markdown-it-py）。Linux/macOS 如缺少中文字体，可将环境变量 `MANGA_FONT_DIR` 指向思源宋体 / Noto CJK SC 所在目录。

按以下顺序在仓库根目录执行：

```bash
# 1. 导出当前 HTML 目录到临时 JSON
python tools/catalog.py export catalog.json

# 2. 将无注释原图放入 无注释原图/（本机归档的调优方案见 4.5，其他拼版同时将原生回图放入 制作用源图/<id>/）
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

# 8. 新增或修订技法章节后，重建 Markdown 全文与图文阅读页
python tools/build_notes.py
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
6. 有调优方案时，检查并排看、逐版试读和放大切换。打开完整对照图，核对技法手册、返回图册的链接和配图。
