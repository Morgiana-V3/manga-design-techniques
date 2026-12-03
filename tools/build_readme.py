"""根据 index.html 中的 catalog 自动生成展示全部简体注释图的 README.md。

示例：
  python tools/build_readme.py              # 默认：首组展开，其余分类折叠，3 列网格
  python tools/build_readme.py --expand-all # 全部 7 个分类直接展开
  python tools/build_readme.py --cols 2     # 改为 2 列大图网格
"""

import argparse
from collections import OrderedDict
import html
from pathlib import Path
import sys
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import validate


def encode_path(rel_path: str) -> str:
    return quote(rel_path, safe="/")


def render_grid(items: list[dict], cols: int) -> str:
    img_width = {2: 400, 3: 270, 4: 205}.get(cols, 270)
    lines = ["<table>"]
    for i in range(0, len(items), cols):
        chunk = items[i:i + cols]
        lines.append("  <tr>")
        for item in chunk:
            noted_url = encode_path(item["notedSrc"])
            plain_url = encode_path(item["src"])
            num = f"#{item['n']:02d}"
            term = html.escape(item["term"])
            orig_term = item.get("originalTerm")
            sub = f"<br><sub>{html.escape(orig_term)}</sub>" if orig_term and orig_term != item["term"] else ""
            cell = (
                f'    <td align="center" valign="top" width="{100 // cols}%">'
                f'<a href="{noted_url}"><img src="{noted_url}" alt="{num} {term}" width="{img_width}"></a>'
                f'<br><b>{num} {term}</b>{sub}'
                f'<br><sub><a href="{noted_url}">注释图</a> · <a href="{plain_url}">原图</a></sub>'
                f"</td>"
            )
            lines.append(cell)
        for _ in range(cols - len(chunk)):
            lines.append("    <td></td>")
        lines.append("  </tr>")
    lines.append("</table>")
    return "\n".join(lines)


def build_markdown(rows: list[dict], cols: int, expand_all: bool) -> str:
    groups: OrderedDict[str, list[dict]] = OrderedDict()
    for row in rows:
        groups.setdefault(row["group"], []).append(row)

    total_cases = len(rows)
    total_groups = len(groups)

    toc_links = " · ".join(
        f"[{name}（{len(items)}）](#group-{idx})"
        for idx, (name, items) in enumerate(groups.items(), 1)
    )

    sections = []
    for idx, (name, items) in enumerate(groups.items(), 1):
        grid = render_grid(items, cols)
        header = f'<a id="group-{idx}"></a>\n\n### {idx}. {name}（{len(items)} 个案例）'
        if expand_all or idx == 1:
            sections.append(f"{header}\n\n{grid}")
        else:
            sections.append(
                f"{header}\n\n"
                f"<details>\n"
                f"<summary>点击展开本分类全部 {len(items)} 张注释图</summary>\n\n"
                f"{grid}\n\n"
                f"</details>"
            )

    gallery_body = "\n\n---\n\n".join(sections)

    return f"""# 漫画分镜技巧

一份**可离线使用**的简体中文漫画分镜技法图册，目前收录 **{total_groups} 大分类、{total_cases} 个案例**。

每个案例都包含：**整页黑白分镜示范图** + **三类可迁移的常用叙事场景**（部分含原语术语、画法要点与文献出处）+ **完整可复现的 NovelAI V5 正负提示词与种子**。

> **交互浏览提示**：本 README 直接展示全部 {total_cases} 张简体注释图（点击任意图片可看高清大图）。如果需要**关键词搜索、按分类筛选、一键复制正负提示词、查看拼版各镜头原词**，请下载仓库后直接双击打开 [`index.html`](index.html)（开启 GitHub Pages 后也可直接在线访问）。

**快速跳转**：{toc_links} · [目录与使用说明](#usage) · [用 Agent 自主拓展](#extend) · [声明与协议](#license)

---

## 全部技法图鉴（{total_cases} 例）

{gallery_body}

---

<a id="usage"></a>

## 目录结构与离线使用

```text
.
├── index.html          # 单文件离线交互式图册（支持搜索、切原图/提示词、放大与保存；同时适配 GitHub Pages）
├── 简体注释图/          # 带简体中文图签与常用场景的成品 PNG（适合直接查阅与分享）
├── 无注释原图/          # 完整画页原图（单镜头保留 NovelAI V5 原生 PNG 元数据）
├── 制作用源图/          # 多镜头拼版案例（#60/#61/#67/#72）的原生回图，用于校验与像素级重建
├── tools/              # 维护与校验脚本（catalog.py / annotate.py / validate.py / build_readme.py）
├── AGENTS.md           # 给 AI Coding Agent（Codex / Claude Code / Cursor / Antigravity）的拓展规范
├── requirements.txt    # Python 依赖（Pillow）
└── LICENSE             # 代码 MIT + 图册内容 CC BY-NC-SA 4.0
```

### 离线浏览与取图

1. **交互式查词与看图**：下载仓库压缩包或 `git clone` 后，直接用浏览器双击打开 `index.html`（无需启动后端服务器；按 `/` 可直接聚焦搜索框，支持按编号、技法名、别名、场景检索）。
2. **直接取带注释成品图**：进入 `简体注释图/` 按编号与名称获取对应 PNG。
3. **复用生成参数**：`无注释原图/` 中单镜头 PNG 均保留原始内嵌元数据，可直接拖入 NovelAI 读取参数；多镜头拼版案例可在网页卡片的「提示词」视图中按镜头切换并复制原词。

---

<a id="extend"></a>

## 用 AI Agent 自主拓展新案例

本仓库附带完整的 [`AGENTS.md`](AGENTS.md)，拉取仓库后可直接让你的编程 Agent（Codex、Claude Code、Cursor、Antigravity 等）按规范扩充新的分镜技巧，或 Fork 后改造成你自己的画风/模型图册。

### 1. 安装环境（Python 3.9+）

```bash
pip install -r requirements.txt
```

> 注释图渲染依赖简体中文字体（Windows 默认自动使用微软雅黑 / 思源宋体；macOS / Linux 可安装 Noto CJK SC，或通过环境变量 `MANGA_FONT_DIR` 指定字体目录）。

### 2. 常用维护命令

```bash
# 1. 从 HTML 导出可编辑的目录 JSON（临时文件，勿提交）
python tools/catalog.py export catalog.json

# 2. 按 catalog.json 为新增条目生成简体注释图，并自动回填图片宽高
python tools/annotate.py --catalog catalog.json --update-size <new-case-id>

# 3. 校验并写回 index.html（Fork 后若使用其他模型或手绘，可追加 --allow-custom-source）
python tools/catalog.py import catalog.json

# 4. 全量离线校验（核对目录、尺寸、注释图逐像素一致性、PNG 元数据与拼版重建）
python tools/validate.py

# 5. 同步更新本 README 图鉴（加 --expand-all 可生成全展开版本）
python tools/build_readme.py
```

---

<a id="license"></a>

## 声明与开源协议

- **代码与工具**：[`index.html`](index.html) 及 `tools/` 脚本采用 **MIT License**。
- **图册内容与中文解说**：图片、目录编排与教学文案采用 **CC BY-NC-SA 4.0**（详见 [`LICENSE`](LICENSE)）。
- **AI 生成与参考说明**：示例画面使用 NovelAI Diffusion V5 生成，部分提示词包含画师风格标签，仅用于漫画分镜构图与叙事技法学习，请勿用于商业用途或冒充画师原作；部分条目的术语定义与例页参考了公开漫画教材、创作者访谈与学术论文，原始出处均附于对应卡片内。
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="从 index.html 生成展示全部简体注释图的 README.md")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1],
                        help="含 index.html 的项目根目录。")
    parser.add_argument("--output", type=Path, default=None,
                        help="输出 Markdown 路径，默认为项目根目录下的 README.md。")
    parser.add_argument("--cols", type=int, default=3, choices=(2, 3, 4),
                        help="网格列数，默认 3 列。")
    parser.add_argument("--expand-all", action="store_true",
                        help="展开所有分类（默认仅首分类展开，其余分类折叠以控制首屏加载体积）。")
    args = parser.parse_args()

    root = args.root.expanduser().resolve()
    output = (args.output or (root / "README.md")).expanduser().resolve()
    rows = validate.read_catalog(root)
    content = build_markdown(rows, cols=args.cols, expand_all=args.expand_all)
    output.write_text(content, encoding="utf-8")
    mode = "全展开" if args.expand_all else "首组展开 + 其余折叠"
    print(f"已生成 {output}（{len(rows)} 个案例 · {args.cols} 列网格 · {mode}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
