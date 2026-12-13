"""导出可独立使用的分镜专题，含逐版试读、图版与各节出处。"""

import argparse
import base64
import html
import re
from pathlib import Path
from urllib.parse import unquote

import build_notes
import catalog


TOPICS = {
    "continuity": (True, "topic", build_notes.STORIES),
    "spreads": ("spreads", "topic spreads", build_notes.SPREADS),
    "script": ("script", "topic script-topic", build_notes.SCRIPTS),
}


def standalone(root, name):
    topic, mode, stories = TOPICS[name]
    root = root.resolve()
    reader = build_notes.render(root, topic=topic)
    reader = reader.replace(f'class="{mode}"', f'class="{mode} single"', 1)
    reader = re.sub(r'<a href="index\.html">手册</a><a href="README\.md#[^"]+".*?</a>', '', reader, count=1)
    reader = re.sub(r'<div class="more">.*?</div>', '', reader)
    reader = re.sub(r'<a href="\.\./index\.html#[^"]+">([^<]*)</a>', r'<span>\1</span>', reader)
    reader = re.sub(r'<a class="view" href="[^"]+"', '<a class="view" href="#book"', reader)
    reader = reader.replace('</script>', "all('a.view').forEach(a=>{a.href=one('img',a).src})\n</script>", 1)
    # 禁止在独立文件里留下仅项目内可用的链接。
    for href in re.findall(r' href="([^"]+)"', reader):
        if not href.startswith(('#', 'https://', 'http://')):
            raise ValueError(f'独立页仍在引用本地文件 {href}')

    def embedded(match):
        picture = (root / 'docs' / unquote(html.unescape(match[1]))).resolve()
        if picture.suffix.lower() != '.png' or not picture.is_relative_to(root):
            raise ValueError(f'只支持嵌入图册内的 PNG {picture}')
        return '<img src="data:image/png;base64,' + base64.b64encode(picture.read_bytes()).decode('ascii') + '"'

    standalone_page, count = re.subn(r'<img src="([^"]+)"', embedded, reader)
    if count != len(stories):
        raise ValueError('嵌入图片数量与专题中的例页不符')
    return standalone_page


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    cli.add_argument('topic', choices=TOPICS)
    cli.add_argument('output', type=Path, help='独立 HTML 的另存路径')
    args = cli.parse_args()
    root, out = args.root.resolve(), args.output.resolve()
    if out.suffix.lower() != '.html' or out in {root / 'index.html', root / '分镜案例.html'} or out.is_relative_to(root / 'docs'):
        cli.error('请在手册源目录之外选择新的 HTML 文件名，保留项目的图册与章节。')
    previous = out.read_bytes() if out.exists() else None
    if previous is not None and f'class="{TOPICS[args.topic][1]} single"'.encode() not in previous[:80000]:
        cli.error('目标已有其他文件，请更换导出位置。')
    out.parent.mkdir(parents=True, exist_ok=True)
    catalog.replace_file(out, standalone(root, args.topic).encode('utf8'), previous)
    print(f'已生成单文件图文版 {out}')


if __name__ == '__main__':
    main()
