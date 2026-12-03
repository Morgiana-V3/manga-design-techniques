"""导出或导入离线手册的 script#catalog 数据，保留其余 HTML 原文。"""

import argparse
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import stat
import sys
from tempfile import NamedTemporaryFile


class CatalogLocation(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=False)
        self.lines = [0] + [m.end() for m in re.finditer("\n", text)]
        self.start = self.end = None
        self.feed(text)
        self.close()
        if self.start is None or self.end is None:
            raise ValueError("HTML 缺少完整的 script#catalog。")

    def source_offset(self):
        line, column = self.getpos()
        return self.lines[line - 1] + column

    def handle_starttag(self, tag, attrs):
        if tag != "script":
            return
        values = dict(attrs)
        if values.get("id") == "catalog":
            if self.start is not None:
                raise ValueError("HTML 出现多个 script#catalog。")
            if (values.get("type") or "").strip().lower() != "application/json":
                raise ValueError("script#catalog 须使用 application/json 类型。")
            self.start = self.source_offset() + len(self.get_starttag_text())

    def handle_endtag(self, tag):
        if tag == "script" and self.start is not None and self.end is None:
            self.end = self.source_offset()


def parse_rows(text):
    def unique_keys(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"JSON 中的字段名重复：{key}")
            result[key] = value
        return result

    def invalid_number(word):
        raise ValueError(f"JSON 含有无效数值：{word}")

    rows = json.loads(text, object_pairs_hook=unique_keys, parse_constant=invalid_number)
    if not isinstance(rows, list) or not rows:
        raise ValueError("目录应为非空 JSON 数组。")
    return rows


def validate_import(root, rows, allow_custom_source=False):
    # 与发布前的离线校验共用图像、镜头、原词及编号检查。
    import validate

    report = validate.Report()
    for position, row in enumerate(rows, 1):
        try:
            validate.require(isinstance(row, dict), "条目应为对象")
            validate.text_field(row, "group")
            for key in ("aliases", "scenes"):
                values = row.get(key)
                validate.require(isinstance(values, list) and
                                 all(isinstance(s, str) and s.strip() for s in values),
                                 f"{key} 应为字符串数组，各项不能为空")
            validate.require(len(row["scenes"]) == 3, "每项需要三类常用场景")
            validate.check_case(root, row, position, report, allow_custom_source=allow_custom_source)
        except (ValueError, OSError, validate.Image.DecompressionBombError) as exc:
            raise ValueError(f"第 {position} 项无效：{exc}") from exc


def replace_file(path, contents, previous):
    with NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.", delete=False) as temp:
        pending = Path(temp.name)
    try:
        pending.write_bytes(contents)
        if path.exists():
            if previous is None or path.read_bytes() != previous:
                raise ValueError(f"文件已在本次操作期间变更，请重新读取：{path}")
            os.chmod(pending, stat.S_IMODE(path.stat().st_mode))
        elif previous is not None:
            raise ValueError(f"文件已在本次操作期间移走：{path}")
        os.replace(pending, path)
    finally:
        pending.unlink(missing_ok=True)


def default_html():
    root = Path(__file__).resolve().parents[1]
    for name in ("index.html", "分镜案例.html"):
        candidate = root / name
        if candidate.is_file():
            return candidate
    return root / "index.html"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for name, help_text in (("export", "从 HTML 提取可编辑的 JSON。"), ("import", "校验 JSON 和项目图片，再写回 HTML。")):
        sub = commands.add_parser(name, help=help_text)
        sub.add_argument("json_file", type=Path, metavar="JSON", help="导出的目标或导入的源 JSON 路径。")
        sub.add_argument("--html", type=Path, default=default_html(),
                         help="手册 HTML 的路径，默认使用本项目的 index.html。")
        if name == "import":
            sub.add_argument("--allow-custom-source", action="store_true",
                             help="允许非 NovelAI V5 来源的图像（适用于 Fork 自定义拓展）。")
    args = parser.parse_args()
    html, data = args.html.expanduser().resolve(), args.json_file.expanduser().resolve()
    try:
        if html == data or (data.exists() and html.exists() and html.samefile(data)):
            raise ValueError("HTML 和 JSON 需是两个不同文件。")
        before = html.read_bytes()
        text = before.decode("utf-8")
        slot = CatalogLocation(text)
        if args.action == "export":
            rows = parse_rows(text[slot.start:slot.end])
            payload = (json.dumps(rows, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")
            data.parent.mkdir(parents=True, exist_ok=True)
            replace_file(data, payload, data.read_bytes() if data.exists() else None)
            print(f"已导出 {len(rows)} 项 · {data}")
        else:
            rows = parse_rows(data.read_text(encoding="utf-8-sig"))
            validate_import(html.parent, rows, allow_custom_source=args.allow_custom_source)
            payload = json.dumps(rows, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
            # JSON 字符串里的任意结束标签也必须以文本形式留在 script 中。
            payload = payload.replace("<", "\\u003c")
            after = (text[:slot.start] + payload + text[slot.end:]).encode("utf-8")
            if after != before:
                replace_file(html, after, before)
            print(f"已核对并导入 {len(rows)} 项 · {html}")
    except (OSError, ValueError) as exc:
        print(f"目录操作失败 · {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
