"""按手册目录中的技法名和三类常用场景制作简体注释 PNG。

需要 Python 3.9 或更高版本，以及 Pillow。Windows 优先沿用原版的思源宋体和微软雅黑。
示例：python tools/annotate.py --root . open-border over-shoulder
"""

import argparse
from functools import lru_cache
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
import warnings

from PIL import Image, ImageDraw, ImageFont


_SERIF = [("NotoSerifSC-VF.ttf", 0), ("SourceHanSerifSC-Regular.otf", 0),
          ("NotoSerifCJK-Regular.ttc", 2), ("simsun.ttc", 0)]
_SANS = [("msyh.ttc", 0), ("NotoSansSC-VF.ttf", 0), ("SourceHanSansSC-Regular.otf", 0),
         ("NotoSansCJK-Regular.ttc", 2), ("Deng.ttf", 0)]
_BOLD = [("msyhbd.ttc", 0), ("SourceHanSansSC-Bold.otf", 0),
         ("NotoSansCJK-Bold.ttc", 2), ("Dengb.ttf", 0)]


@lru_cache(maxsize=64)
def _font(role, size):
    directories = [
        Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts",
        Path("/usr/share/fonts/opentype/noto"), Path("/Library/Fonts"),
        Path.home() / "Library/Fonts", Path.home() / ".local/share/fonts",
    ]
    if os.environ.get("MANGA_FONT_DIR"):
        directories.insert(0, Path(os.environ["MANGA_FONT_DIR"]))
    candidates = {"title": _SERIF + _BOLD + _SANS, "alias": _SERIF + _SANS,
                  "label": _BOLD + _SANS, "body": _SANS + _SERIF}[role]
    for name, index in candidates:
        for file in [d / name for d in directories] + [name]:
            try:
                face = ImageFont.truetype(str(file), size, index=index)
            except OSError:
                continue
            if name != candidates[0][0]:
                warnings.warn(f"没有找到 {candidates[0][0]}，已改用 {name} 绘制注释。", stacklevel=1)
            if name.endswith("-VF.ttf"):
                weight = {"title": "SemiBold", "alias": "Regular", "body": "Regular", "label": "Bold"}[role]
                try:
                    face.set_variation_by_name(weight)
                except (OSError, ValueError):
                    pass
            return face
    raise ValueError("找不到简体中文字体。请安装微软雅黑、思源宋体或 Noto Sans CJK SC；"
                     "也可将 MANGA_FONT_DIR 指向这些字体文件所在的目录。")


def _wrap(value, face, limit):
    lines, line = [], ""
    for char in value:
        if line and face.getlength(line + char) > limit:
            lines.append(line)
            line = ""
        line += char
    if line:
        lines.append(line)
    return lines


def _method_lines(value, face, limit):
    # 将中文标点与相邻文字一起排，英文词组中的单词也尽量保持完整。
    units = re.findall(r"[（「『《【“‘]*(?:[A-Za-z0-9]+(?:[-'’][A-Za-z0-9]+)*|.)[，。、；：！？）》」』】”’…]*",
                       " ".join(value.split()))
    line = ""
    for unit in units:
        if line and face.getlength(line + unit) > limit:
            yield line.rstrip()
            line = ""
        parts = _wrap(unit, face, limit) if face.getlength(unit) > limit else [unit]
        for part in parts[:-1]:
            yield part
        line += parts[-1] if line else parts[-1].lstrip()
    if line:
        yield line.rstrip()


def _footer(width, case, *, legacy_methods=False):
    name = case.get("term") or case.get("name")
    scenes = case.get("scenes") or case.get("lesson", {}).get("scene")
    if not isinstance(name, str) or not name.strip():
        raise ValueError("条目需要简体标题 term。")
    if not isinstance(scenes, (list, tuple)) or len(scenes) != 3 or not all(
        isinstance(s, str) and s.strip() for s in scenes
    ):
        raise ValueError(f"「{name}」需要三条非空常用场景。")
    methods = case.get("methods") if legacy_methods else None
    if methods is not None and (not isinstance(methods, (list, tuple)) or not 2 <= len(methods) <= 3 or
                                not all(isinstance(m, str) and m.strip() for m in methods)):
        raise ValueError(f"「{name}」的组合用法需要两至三条非空说明。")

    def px(amount):
        return max(1, round(amount * width / 832))

    pad, right = px(36), width - px(36)
    head, alias_face, small = _font("title", px(38)), _font("alias", px(25)), _font("label", px(17))
    main, sep, rest = name.partition("（")
    alias = sep + rest
    runs = []
    baseline = px(74)
    for i, line in enumerate(_wrap(main, head, right - pad)):
        if i:
            baseline += px(49)
        runs.append((pad, baseline, line, head, "#161616"))
    if alias:
        x = pad + round(head.getlength(runs[-1][2])) + px(5) if runs else pad
        if x + alias_face.getlength(alias) > right:
            x, baseline = pad, baseline + px(37)
        for i, line in enumerate(_wrap(alias, alias_face, right - x)):
            if i:
                baseline += px(37)
            runs.append((x, baseline, line, alias_face, "#353535"))

    label = "常用场景"
    divider = pad + round(small.getlength(label)) + px(15)
    start, gap = divider + px(16), px(23)
    for size in range(px(22), px(17) - 1, -1):
        body = _font("body", size)
        if sum(body.getlength(s) for s in scenes) + 2 * gap <= right - start:
            break
    baseline += px(113) - px(74)
    label_rows = [baseline]
    runs.append((pad, baseline - px(1), label, small, "#494949"))
    x, dots = start, []
    for scene in scenes:
        length = body.getlength(scene)
        if x != start and x + gap + length > right:
            x, baseline = start, baseline + px(33)
        if x != start:
            dots.append((round(x + gap / 2), baseline - px(7)))
            x += gap
        for i, line in enumerate(_wrap(scene, body, right - start)):
            if i:
                x, baseline = start, baseline + px(33)
            runs.append((round(x), baseline, line, body, "#252525"))
            x += body.getlength(line)

    if methods:
        method_face = _font("body", px(20))
        baseline += px(40)
        label_rows.append(baseline)
        runs.append((pad, baseline - px(1), "组合用法", small, "#494949"))
        for i, method in enumerate(methods):
            if i:
                baseline += px(33)
            for j, line in enumerate(_method_lines(method, method_face, right - start)):
                if j:
                    baseline += px(28)
                runs.append((start, baseline, line, method_face, "#252525"))

    footer = Image.new("RGBA", (width, baseline + px(142) - px(113)), "white")
    pen = ImageDraw.Draw(footer)
    pen.line((pad, px(14), right - 1, px(14)), fill="#979797", width=px(1))
    for row in label_rows:
        pen.line((divider, row - px(15), divider, row + px(1)), fill="#adadad", width=px(1))
    for x, y, line, face, color in runs:
        pen.text((x, y), line, font=face, anchor="ls", fill=color)
    radius = px(1.3)
    for x, y in dots:
        pen.ellipse((x - radius, y - radius, x + radius, y + radius), fill="#747474")
    return footer


def make(original_path, dest, case, *, legacy_methods=False):
    """保留整幅原图像素，在下方排入标题和三类常用场景。"""
    original_path, dest = Path(original_path), Path(dest)
    if original_path.resolve() == dest.resolve():
        raise ValueError("原图与注释图必须使用不同文件。")
    if dest.suffix.lower() != ".png":
        raise ValueError("注释图的目标文件应以 .png 结尾。")
    with Image.open(original_path) as img:
        original = img.convert("RGBA")
        profile = img.info.get("icc_profile")
    footer = _footer(original.width, case, legacy_methods=legacy_methods)
    page = Image.new("RGBA", (original.width, original.height + footer.height), "white")
    page.paste(original, (0, 0))
    page.paste(footer, (0, original.height))
    dest.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=dest.parent, prefix=".caption-", suffix=".png", delete=False) as tmp:
        temp_path = Path(tmp.name)
    try:
        page.save(temp_path, format="PNG", compress_level=6, **({"icc_profile": profile} if profile else {}))
        with Image.open(temp_path) as written:
            if written.size != page.size or written.crop((0, 0, *original.size)).tobytes() != original.tobytes():
                raise ValueError(f"保存后的图像未通过原图像素核对：{dest}")
        os.replace(temp_path, dest)
    finally:
        temp_path.unlink(missing_ok=True)
    return dest


class _Catalog(HTMLParser):
    def __init__(self):
        super().__init__()
        self.inside = False
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag == "script":
            self.inside = dict(attrs).get("id") == "catalog"

    def handle_endtag(self, tag):
        if tag == "script":
            self.inside = False

    def handle_data(self, data):
        if self.inside:
            self.parts.append(data)


def main():
    parser = argparse.ArgumentParser(description="按照手册或外部 JSON 目录中的条目 ID，制作简体注释 PNG。")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1],
                        help="含 index.html 的项目目录，默认使用本工具所在项目。")
    parser.add_argument("--catalog", type=Path, default=None,
                        help="可选：从指定 JSON 目录文件（如 catalog.json）读取条目，适用于新增案例导入 HTML 之前。")
    parser.add_argument("--update-size", action="store_true",
                        help="配合 --catalog 使用：生成注释图后自动回填 width/height/notedWidth/notedHeight。")
    parser.add_argument("--legacy-methods", action="store_true",
                        help="复刻旧版带组合用法的底注。默认只排技法名和三类常用场景。")
    parser.add_argument("ids", nargs="+", metavar="ID", help="一个或多个目录条目 ID。")
    args = parser.parse_args()
    root = args.root.resolve()
    try:
        if args.update_size and args.catalog is None:
            raise ValueError("--update-size 须配合 --catalog 一起使用。")
        if args.catalog is not None:
            catalog_path = args.catalog.expanduser().resolve()
            entries = json.loads(catalog_path.read_text(encoding="utf-8-sig"))
        else:
            html_path = root / "index.html"
            if not html_path.is_file() and (root / "分镜案例.html").is_file():
                html_path = root / "分镜案例.html"
            catalog = _Catalog()
            catalog.feed(html_path.read_text(encoding="utf-8-sig"))
            catalog.close()
            if not catalog.parts:
                raise ValueError(f"{html_path.name} 中找不到 catalog 目录。")
            entries = json.loads("".join(catalog.parts))
        rows = {item["id"]: item for item in entries}
        missing = [key for key in args.ids if key not in rows]
        if missing:
            raise ValueError("未知的条目 ID：" + "、".join(missing))
        originals = {(root / row["src"]).resolve() for row in rows.values()}
        for key in dict.fromkeys(args.ids):
            case = rows[key]
            source, dest = ((root / case[field]).resolve() for field in ("src", "notedSrc"))
            if root not in source.parents or root not in dest.parents:
                raise ValueError(f"「{key}」的图片路径超出项目目录。")
            if dest in originals:
                raise ValueError(f"「{key}」的注释图目标指向目录中的原图。")
            out = make(source, dest, case, legacy_methods=args.legacy_methods)
            with Image.open(source) as orig_img, Image.open(out) as noted_img:
                if args.update_size:
                    case["width"], case["height"] = orig_img.size
                    case["notedWidth"], case["notedHeight"] = noted_img.size
                print(f"{out} ({orig_img.width}x{orig_img.height} -> {noted_img.width}x{noted_img.height})")
        if args.update_size and args.catalog is not None:
            catalog_path.write_text(json.dumps(entries, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                                    encoding="utf-8")
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"注释生成失败：{exc}\n")


if __name__ == "__main__":
    main()
