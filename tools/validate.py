"""离线校验分镜手册。运行 python tools/validate.py 或指定 --root 项目目录。"""

import argparse
import hashlib
import json
import re
import sys
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

try:
    from PIL import Image
except ImportError:
    sys.exit("缺少 Pillow，请先安装 Pillow 再运行校验。")


class Invalid(ValueError):
    """A catalog or asset failed a check."""


def require(condition, message):
    if not condition:
        raise Invalid(message)


class CatalogParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.found = False
        self.reading = False
        self.chunks = []

    def handle_starttag(self, tag, attrs):
        if tag == "script" and dict(attrs).get("id") == "catalog":
            require(not self.found, "HTML 出现多个 script#catalog")
            self.found = self.reading = True

    def handle_data(self, data):
        if self.reading:
            self.chunks.append(data)

    def handle_endtag(self, tag):
        if tag == "script":
            self.reading = False


def find_html(root):
    for name in ("index.html", "分镜案例.html"):
        candidate = root / name
        if candidate.is_file():
            return candidate
    return root / "index.html"


def read_catalog(root):
    parser = CatalogParser()
    parser.feed(find_html(root).read_text(encoding="utf-8-sig"))
    parser.close()
    require(parser.found and not parser.reading, "HTML 缺少完整的 script#catalog")
    rows = json.loads("".join(parser.chunks))
    require(isinstance(rows, list) and rows, "catalog 应是非空案例数组")
    return rows


def text_field(record, key):
    value = record.get(key)
    require(isinstance(value, str) and value.strip(), f"{key} 缺失或为空")
    return value


def local_path(root, record, key):
    url = urlsplit(text_field(record, key))
    require(not any((url.scheme, url.netloc, url.query, url.fragment)), f"{key} 应为相对文件路径")
    name = unquote(url.path)
    relative = PurePosixPath(name)
    require(name and "\\" not in name and ":" not in name and not relative.is_absolute()
            and ".." not in relative.parts, f"{key} 含无效路径")
    path = (root / relative).resolve()
    require(path.is_relative_to(root) and path.is_file(), f"{key} 指向的项目内文件不存在：{name}")
    return path


def local_asset(root, row, key):
    path = local_path(root, row, key)
    prefix = re.match(r"^(\d+)\s+(.+)$", path.stem)
    require(prefix and int(prefix[1]) == row["n"], f"{key} 文件名编号与 catalog 不符：{path.name}")
    return path


def seed_value(value, origin):
    require(type(value) is int and value >= 0, f"{origin} 的 seed 应为非负整数")
    return value


def saved_seeds(record, origin):
    result = []
    if "seed" in record:
        result.append(seed_value(record["seed"], origin))
    if isinstance(record.get("parameters"), dict) and "seed" in record["parameters"]:
        result.append(seed_value(record["parameters"]["seed"], origin + ".parameters"))
    require(len(set(result)) <= 1, f"{origin} 登记了相互矛盾的 seed")
    return result


def check_native(image, row, shot):
    info = image.info
    require(isinstance(info.get("Description"), str) and isinstance(info.get("Comment"), str),
            "单镜头原图缺少可核验的 PNG Description 或 Comment")
    if "Software" in info:
        require(info["Software"] == "NovelAI", "PNG 的 Software 与 NovelAI 不符")
    if "Source" in info:
        require(str(info["Source"]).startswith("NovelAI Diffusion V5"), "PNG 的 Source 与 NovelAI V5 不符")
    if "sourceModel" in shot:
        require(info.get("Source") == shot["sourceModel"], "登记的模型与 PNG Source 不符")
    generation = json.loads(info["Comment"])
    require(isinstance(generation, dict), "PNG Comment 应是 JSON 对象")
    require(info["Description"] == shot["positive"], "正向原词与 PNG Description 不同")
    require(generation.get("uc") == shot["negative"], "负向原词与 PNG Comment.uc 不同")
    if "prompt" in generation:
        require(generation["prompt"] == shot["positive"], "正向原词与 PNG Comment.prompt 不同")
    for key, direction in (("v4_prompt", "positive"), ("v4_negative_prompt", "negative")):
        block = generation.get(key)
        if isinstance(block, dict) and isinstance(block.get("caption"), dict):
            if "base_caption" in block["caption"]:
                require(block["caption"]["base_caption"] == shot[direction], f"原词与 PNG {key}.caption.base_caption 不同")
    catalog_seeds = saved_seeds(row, "案例") + saved_seeds(shot, "镜头")
    seed = generation.get("seed")
    if "seed" in generation:
        seed_value(seed, "PNG")
    if catalog_seeds:
        require("seed" in generation and all(s == seed for s in catalog_seeds), "登记的 seed 与原图不符或原图缺少 seed")
    return seed, bool(catalog_seeds)


def check_hash(path, shot):
    recorded = text_field(shot, "sourceSha256")
    require(re.fullmatch(r"[0-9a-fA-F]{64}", recorded), "sourceSha256 应为 64 位十六进制数")
    require(hashlib.sha256(path.read_bytes()).hexdigest() == recorded.lower(),
            f"源文件 SHA-256 与登记值不符：{path.name}")


def rectangle(layout, key, size):
    box = layout.get(key)
    require(isinstance(box, list) and len(box) == 4 and all(type(v) is int for v in box),
            f"{key} 应包含四个整数，依次为左、上、右、下")
    left, top, right, bottom = box
    require(0 <= left < right <= size[0] and 0 <= top < bottom <= size[1],
            f"{key} 超出图像范围或没有面积：{box}")
    return tuple(box)


def check_composite(root, row, original, allow_custom_source=False):
    shots = row["prompts"]
    # Older catalogs only record prompt text and layout.from/to, with no donor files.
    recorded = any("sourceFile" in shot or (isinstance(shot.get("layout"), dict)
                   and ("crop" in shot["layout"] or "dest" in shot["layout"])) for shot in shots)
    if not recorded and not (root / "制作用源图" / row["id"]).is_dir():
        return False
    page = Image.new("RGB", original.size, "white")
    for shot in shots:
        path = local_path(root, shot, "sourceFile")
        check_hash(path, shot)
        if not allow_custom_source:
            seed_value(shot.get("seed"), "拼版镜头")
        layout = shot.get("layout")
        require(isinstance(layout, dict), "拼版镜头缺少 layout")
        with Image.open(path) as donor:
            if not allow_custom_source:
                require(donor.format == "PNG", "拼版的原生镜头须为 PNG")
                check_native(donor, {}, shot)
            crop = rectangle(layout, "crop", donor.size)
            dest = rectangle(layout, "dest", page.size)
            tile = donor.convert("RGB").crop(crop)
            page.paste(tile.resize((dest[2] - dest[0], dest[3] - dest[1]), Image.Resampling.LANCZOS), dest[:2])
    require(page.convert("RGBA").tobytes() == original.convert("RGBA").tobytes(),
            "从原生镜头按 crop/dest 重建的整页与拼版像素不符")
    return True


@dataclass
class Report:
    ids: set = field(default_factory=set)
    paths: set = field(default_factory=set)
    native: int = 0
    native_seed: int = 0
    compared_seed: int = 0
    custom: int = 0
    composites: list = field(default_factory=list)
    pairs: int = 0


def check_case(root, row, number, report, allow_custom_source=False):
    require(isinstance(row, dict), "案例应为 JSON 对象")
    require(type(row.get("n")) is int and row["n"] == number, f"n 应为 {number} 并与数组顺序一致")
    case_id = text_field(row, "id")
    require(re.fullmatch(r"[A-Za-z0-9._~-]+", case_id), "id 应可直接用作网页 URL 片段")
    require(case_id not in report.ids, f"id 重复：{case_id}")
    report.ids.add(case_id)
    text_field(row, "term")
    text_field(row, "group")
    aliases, scenes = row.get("aliases"), row.get("scenes")
    require(isinstance(aliases, list) and all(isinstance(a, str) and a.strip() for a in aliases),
            "aliases 应为别名数组")
    require(isinstance(scenes, list) and len(scenes) == 3 and all(isinstance(s, str) and s.strip() for s in scenes),
            "scenes 应包含三项非空常用场景")
    shots = row.get("prompts")
    require(isinstance(shots, list) and shots, "至少需要一组 prompts")
    keys = set()
    for i, shot in enumerate(shots, 1):
        require(isinstance(shot, dict), f"第 {i} 组 prompts 应为对象")
        key = text_field(shot, "key")
        require(key not in keys, f"本页镜头 key 重复：{key}")
        keys.add(key)
        for name in ("label", "positive", "negative"):
            text_field(shot, name)
        saved_seeds(shot, f"镜头 {key}")

    plain = local_asset(root, row, "src")
    marked = local_asset(root, row, "notedSrc")
    require(plain != marked and plain not in report.paths and marked not in report.paths,
            "原图、注释图或另一案例重复引用同一文件")
    require(plain.stem == marked.stem, "原图和注释图的文件名应相同（不含扩展名）")
    report.paths.update((plain, marked))
    with Image.open(plain) as original, Image.open(marked) as annotated:
        for img, w, h in ((original, "width", "height"), (annotated, "notedWidth", "notedHeight")):
            require(type(row.get(w)) is int and type(row.get(h)) is int and (row[w], row[h]) == img.size,
                    f"{w}/{h} 与图像实际尺寸不符")
        require(annotated.format == "PNG" and marked.suffix.lower() == ".png", "注释图应为 PNG")
        require(Image.registered_extensions().get(plain.suffix.lower()) == original.format,
                "原图扩展名与实际图像格式不符")
        width, height = original.size
        require(annotated.width == width and annotated.height > height, "注释图应在同宽原图下方增加注释区")
        top = annotated.crop((0, 0, width, height))
        require(original.convert("RGBA").tobytes() == top.convert("RGBA").tobytes(), "注释图中的原画区域存在像素差异")
        tones = annotated.crop((0, height, width, annotated.height)).convert("L").getextrema()
        require(tones[0] != tones[1], "注释区为纯色，未检测到图文")
        if len(shots) == 1:
            if allow_custom_source:
                if "sourceSha256" in shots[0]:
                    check_hash(plain, shots[0])
                report.custom += 1
            else:
                require(original.format == "PNG", "单镜头页缺少含生成记录的原生 PNG")
                if "sourceSha256" in shots[0]:
                    check_hash(plain, shots[0])
                seed, compared = check_native(original, row, shots[0])
                report.native += 1
                report.native_seed += int(seed is not None)
                report.compared_seed += int(compared)
        else:
            checked = check_composite(root, row, original, allow_custom_source=allow_custom_source)
            report.composites.append((number, row["term"], len(shots), checked))
    report.pairs += 1


def main():
    cli = argparse.ArgumentParser(description="离线校验手册的目录、图片、提示词和 PNG 生成记录")
    cli.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1],
                     help="含 index.html 的目录，默认是本脚本所在 tools 的上一级")
    cli.add_argument("--allow-custom-source", action="store_true",
                     help="允许非 NovelAI V5 来源的图像（适用于 Fork 后改用其他模型或手绘拓展），仍校验目录结构与像素一致性。")
    args = cli.parse_args()
    root = args.root.expanduser().resolve()
    try:
        rows = read_catalog(root)
    except (OSError, ValueError) as error:
        print(f"读取手册失败 · {error}", file=sys.stderr)
        return 1
    report = Report()
    failures = 0
    for number, row in enumerate(rows, 1):
        try:
            check_case(root, row, number, report, allow_custom_source=args.allow_custom_source)
        except (OSError, ValueError, Image.DecompressionBombError) as error:
            failures += 1
            label = row.get("id", "") if isinstance(row, dict) else ""
            print(f"校验失败 · 第 {number} 项 {label} · {error}", file=sys.stderr)
    print(f"已核对 {report.pairs}/{len(rows)} 组原图和注释图，注释图原画区域按 RGBA 逐像素比较。")
    if args.allow_custom_source:
        print(f"自定义来源模式：已校验 {report.custom} 组单镜头结构与像素，跳过 NovelAI V5 元数据核验。")
    else:
        print(f"{report.native} 组正负词与原生 PNG 一致，其中 {report.native_seed} 张有内嵌种子，"
              f"{report.compared_seed} 张另有目录种子可供交叉比对。")
    for number, term, count, checked in report.composites:
        if checked:
            mode_note = "SHA-256 与整页重建像素一致" if args.allow_custom_source else "SHA-256、正负原词和种子；整页重建像素一致"
            print(f"拼版 · {number:02d} {term} · 已核对 {count} 组原生镜头的{mode_note}。")
        else:
            print(f"拼版 · {number:02d} {term} · 已清点 {count} 组目录原词。"
                  "拼版图不含各镜头原生记录，无法据此核实各组原词与种子。")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
