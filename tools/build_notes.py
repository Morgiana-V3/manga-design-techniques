"""从 docs/README.md 生成手册和各专题的离线阅读页。"""

import argparse
import html
import json
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

import catalog
import validate

TITLE = "漫画分镜技巧手册"
TOPIC = "漫画格叙事连续性"
# 专题以此处的顺序编排。情境名用于试读，问题及各版名称取自正式图册。
STORIES = {
    "action-outcome": "最后一投",
    "shared-space": "面对面",
    "turn-back": "海边的呼唤",
    "time-trace": "快到了",
    "character-knowledge": "门铃",
    "reaction-first": "夏夜",
    "sound-overlap": "鲸鱼飞过屋顶",
}

SPREAD_TITLE = "漫画跨页编排"
SPREADS = {
    "spread-separation": "倒数",
    "spread-handoff": "渡口",
    "spread-emphasis": "头顶的影子",
    "spread-binding": "雪原",
}
SCRIPT_TITLE = "从剧本到漫画分镜"
SCRIPTS = {
    "script-misread": "三个数字",
    "script-contrast": "年夜饭",
    "script-goal": "放学以后",
    "script-depth": "雨巷"
}
ALL_STORIES = {**STORIES, **SPREADS, **SCRIPTS}

# 图版是等分并排或上下排列。普通插图不必登记。
FIGURES = {
    "dialogue-angles": ("横", ("侧脸近景", "远近变化")),
}


def chapters(root):
    text = (root / "docs" / "README.md").read_text(encoding="utf-8-sig")
    parts = re.split(r'(?m)^<a id="([a-z0-9-]+)"></a>\s*$', text)
    found = []
    for key, section in zip(parts[1::2], parts[2::2]):
        heading, _, body = section.strip().partition("\n")
        m = re.fullmatch(r"##\s+([0-9]{2,})\s+(.+)", heading)
        if not m or not body.strip():
            raise ValueError(f"{key} 的章节应以「## 01　技法标题」开头，下面写正文")
        body = re.sub(r"^#(#{2,5}) ", r"\1 ", body.strip(), flags=re.M)
        found.append((int(m[1]), key, m[2], body))
    if not found or len({k for _, k, *_ in found}) != len(found):
        raise ValueError("手册必须有章节，且锚点唯一")
    if [n for n, *_ in found] != list(range(1, len(found) + 1)):
        raise ValueError("手册章节须从 01 开始依次编号")
    return found


def selected(root, topic=False):
    parts = chapters(root)
    if not topic:
        return parts
    by_id = {key: (key, title, body) for _, key, title, body in parts}
    if topic == "script":
        keys = SCRIPTS
    elif topic == "spreads":
        keys = SPREADS
    else:
        keys = STORIES
    return [(i, *by_id[key]) for i, key in enumerate(keys, 1)]


def figure(image, key, width, height, comparison=None):
    direction, labels = FIGURES.get(key, ("横", ()))
    if comparison:
        labels = [v["label"] for v in comparison["variants"]]
        if width % len(labels):
            raise ValueError(f"{key} 的并排图未等分")
        unit = width // len(labels)
        for i, v in enumerate(comparison["variants"]):
            x, _, r, _ = v["rect"]
            if not i * unit <= x < r <= (i + 1) * unit:
                raise ValueError(f"{key} 的图版切换范围与原图不一致")
    bar = []
    if labels:
        for i, name in enumerate(("对照", *labels)):
            tag = "" if i == 0 else chr(64 + i)
            caption = html.escape(name if not tag else f"{tag} {name}")
            label = "对照" if i == 0 else tag
            pressed = "true" if i == 0 else "false"
            bar.append(
                f'<button type="button" data-part="{i}" aria-pressed="{pressed}" '
                f'title="{caption}"><span>{label}</span>'
                f'<span class="long">{(" " + html.escape(name)) if tag else ""}</span></button>'
            )
    src = html.escape(image.attrGet("src"), quote=True)
    group = "".join(bar)
    axis = "y" if direction == "竖" else "x"
    return (
        f'<figure data-axis="{axis}" data-count="{len(labels)}" '
        f'style="--ratio:{width}/{height}">'
        f'<a class="view" href="{src}" aria-label="放大对比图" '
        f'title="放大对比图"><span class="sheet">'
        f'<img src="{src}" width="{width}" height="{height}" '
        f'alt="{html.escape(image.content, quote=True)}"></span></a>'
        f'<div class="bar"><div class="modes" role="group" aria-label="切换图版">{group}</div>'
        '<button type="button" class="enlarge"><svg width="16" height="16" viewBox="0 0 20 20" '
        'fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">'
        '<path d="M2 8V2h6m4 0h6v6m0 4v6h-6m-4 0H2v-6"/></svg> 放大</button></div></figure>'
    )


def render(root, topic=False):
    try:
        from markdown_it import MarkdownIt
        from PIL import Image
    except ImportError as error:
        raise SystemExit("生成图文手册需要 markdown-it-py 和 Pillow，请运行 pip install -r requirements.txt。") from error

    root = root.resolve()
    docs = root / "docs"
    parts = selected(root, topic)
    name = SCRIPT_TITLE if topic == "script" else SPREAD_TITLE if topic == "spreads" else TOPIC if topic else TITLE
    mode = "topic script-topic" if topic == "script" else "topic spreads" if topic == "spreads" else "topic" if topic else "manual"
    all_ids = {key for _, key, _, _ in chapters(root)}
    rows = validate.read_catalog(root)
    cards = {r["id"]: r for r in rows}
    for row in rows:
        if "comparison" in row and (row["id"] not in all_ids or row["comparison"]["doc"] != "docs/README.md#" + row["id"]):
            raise ValueError(f'{row["id"]} 的技法章节不存在')
    md = MarkdownIt("commonmark", {"html": False}).enable("table")
    pages, toc, options = [], [], []
    for number, key, title, body in parts:
        title = html.escape(title)
        num = f"{number:02d}"
        compare = cards[key]["comparison"] if key in ALL_STORIES else None
        section = []
        tokens = md.parse(body)
        index = 0
        while index < len(tokens):
            token = tokens[index]
            if token.type == "paragraph_open":
                inline = tokens[index + 1]
                children = inline.children or []
                if len(children) == 1 and children[0].type == "image":
                    item = children[0]
                    src = item.attrGet("src")
                    local = (docs / unquote(src)).resolve()
                    if not local.is_relative_to(root) or not local.is_file() or not item.content:
                        raise ValueError(f"{key} 的插图或文字说明缺失 {src}")
                    with Image.open(local) as image:
                        block = figure(item, key, *image.size, compare)
                    token.type = "html_block"
                    token.content = block
                    token.nesting = 0
                    section.append(token)
                    index += 3
                    continue
                if key in SCRIPTS and inline.content.startswith("**原剧本**"):
                    token.attrSet("class", "manuscript")
                if inline.content.startswith("图例 "):
                    token.attrSet("class", "credits")
            for item in token.children or []:
                if item.type != "link_open":
                    continue
                url = urlsplit(item.attrGet("href") or "")
                if url.scheme in ("https", "http"):
                    item.attrSet("target", "_blank")
                    item.attrSet("rel", "noopener noreferrer")
                    item.attrSet("class", "ref")
                    continue
                filename = unquote(url.path).removeprefix("./")
                if filename == "../index.html" and url.fragment and unquote(url.fragment) not in cards:
                    raise ValueError(f"{key} 的图例不存在 {url.fragment}")
                # 输出页可同时生成，章节及插图必须先存在。
                dest = (docs / filename).resolve()
                expected = (docs / "continuity.html", docs / "spreads.html", docs / "script.html", docs / "index.html")
                if filename and (not dest.is_relative_to(root) or
                                 (not dest.is_file() and dest not in expected)):
                    raise ValueError(f"{key} 的本地链接无效 {filename}")
                if filename == "README.md" and url.fragment in {k for _, k, _, _ in parts}:
                    item.attrSet("href", "#" + url.fragment)
            section.append(token)
            index += 1
        content = md.renderer.render(section, md.options, {})
        content = content.replace("<h2>", "<h3>").replace("</h2>", "</h3>")
        content = content.replace("<table>", '<div class="matrix"><table>').replace("</table>", "</table></div>")
        facts = ""
        if compare:
            style = "pair scripted" if key in SCRIPTS else "pair spread" if key in SPREADS else "pair"
            facts = (f' class="{style}" data-story="{html.escape(ALL_STORIES[key], quote=True)}"'
                     f' data-question="{html.escape(compare["question"], quote=True)}"')
        if key in SCRIPTS:
            # 只传递每版当前格的位置。按提示词清单的原有读序，使用整格或嵌入格的落版坐标。
            row = cards[key]
            pagesize = row["width"] // 2
            frames = [[], []]
            for prompt in row["prompts"]:
                x, y, r, b = prompt["layout"]["dest"]
                version = x // pagesize
                if not (version in (0, 1) and x < r <= (version + 1) * pagesize and 0 <= y < b <= row["height"]):
                    raise ValueError(f"{key} 的逐格坐标跨出本版")
                frames[version].append([x % pagesize, y, r - x, b - y])
            if not all(frames):
                raise ValueError(f"{key} 缺少逐格试读区域")
            facts += ' data-frames="' + json.dumps(frames, separators=(",", ":")) + '"'
        if not topic and key == next(iter(STORIES)):
            toc.append('<strong class="divider">格间叙事</strong>')
        if not topic and key == next(iter(SPREADS)):
            toc.append('<strong class="divider">跨页编排</strong>')
        if not topic and key == next(iter(SCRIPTS)):
            toc.append('<strong class="divider">剧本转分镜</strong>')
        stamp = f"<em>{num}</em>"
        display = f"{num}　{title}"
        toc.append(f'<a href="#{key}">{stamp}<span>{title}</span></a>')
        options.append(f'<option value="{key}">{display}</option>')
        pages.append(
            f'<section id="{key}" aria-labelledby="t-{key}"{facts}>'
            f'<div class="running"><strong>{name}</strong><span>分镜与画格设计</span></div>'
            f'<h2 id="t-{key}">{stamp}<span class="regular">{title}</span></h2>'
            f'<div class="text">{content}</div>'
            f'<div class="folio"><span>{title}</span><b>{num}</b></div></section>'
        )

    if topic:
        if topic == "script":
            page, eyebrow, keys = "script", "从文字走到画面", SCRIPTS
        elif topic == "spreads":
            page, eyebrow, keys = "spreads", "两页一起看", SPREADS
        else:
            page, eyebrow, keys = "continuity", "格间叙事与转场", STORIES
        actions = ('<button type="button" class="trial" aria-pressed="false" hidden>先试读</button>'
                   '<a href="index.html">手册</a>'
                   f'<a href="README.md#{next(iter(keys))}" class="hide">Markdown</a>')
        foot = (f'<a href="../index.html#{next(iter(keys))}">配套图册</a>'
                f'<a href="README.md#{next(iter(keys))}">手册原文</a>')
    else:
        actions = ('<a href="script.html" class="to-topic">剧本转分镜</a>'
                   '<a href="spreads.html">跨页编排</a>'
                   '<a href="continuity.html">格间叙事</a>'
                   '<a href="../index.html#dialogue-angles">图册</a>'
                   '<a href="README.md" class="full hide" target="_blank" rel="noopener">Markdown</a>')
        eyebrow = "分镜与画格设计"
        foot = '<a href="../index.html">图册首页</a><a href="README.md">手册原文</a>'
    data = {"TITLE": name, "MODE": mode, "ACTIONS": actions, "EYEBROW": eyebrow, "MORE": foot,
            "OPTIONS": "".join(options), "NAV": "\n".join(toc), "PAGES": "\n".join(pages)}
    template = Path(__file__).with_name("handbook.html").read_text(encoding="utf-8")
    # 仅在用到对页的文档中嵌入试读工具。分发时不需要网络或额外脚本文件。
    data.update(EXTRACSS="", CUSTOMPREVIEW="", CUSTOMPICK="", READER="")
    if any(key in SPREADS for _, key, _, _ in parts):
        tools = Path(__file__).parent
        data.update(
            EXTRACSS=(tools / "spreads.css").read_text("utf-8") + "\n",
            READER=(tools / "spreads.js").read_text("utf-8") + "\n",
            CUSTOMPICK="    if (f.proof) f.proof.select(part)\n",
            CUSTOMPREVIEW="  if (preview.fig.proof) return preview.fig.proof.enlarged(preview.index)\n",
        )
    if any(key in SCRIPTS for _, key, _, _ in parts):
        tools = Path(__file__).parent
        data["EXTRACSS"] += (tools / "script.css").read_text("utf-8") + "\n"
        data["CUSTOMPICK"] += "    if (f.sequence) f.sequence.reset(part)\n"
        data["READER"] += (tools / "script-reader.js").read_text("utf-8") + "\n"
    return re.sub(r"@@([A-Z]+)@@", lambda match: data[match[1]], template)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    cli.add_argument("--check", action="store_true", help="检查离线页是否与手册原文同步")
    args = cli.parse_args()
    root = args.root.resolve()
    outputs = {
        "index.html": render(root),
        "continuity.html": render(root, True),
        "script.html": render(root, "script"),
        "spreads.html": render(root, "spreads"),
    }
    for name, data in outputs.items():
        path = root / "docs" / name
        previous = path.read_bytes() if path.exists() else None
        if previous != data.encode("utf-8"):
            if args.check:
                raise SystemExit(f"需要运行 python tools/build_notes.py 更新 {path}")
            catalog.replace_file(path, data.encode("utf-8"), previous)
    print(f'已{"校验" if args.check else "生成"} {len(chapters(root))} 节手册 · 剧本转分镜专题 · 跨页编排专题 · 格间叙事专题')


if __name__ == "__main__":
    main()
