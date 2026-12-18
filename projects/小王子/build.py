"""小王子: build the EPUB from the xiaowangzi.org pages in out/raw/ (run fetch.py first). One chapter per Roman
numeral I–XXVII, the dedication before them."""
import argparse
import html
import re
from pathlib import Path

import cv2
from lxml import html as lxml_html

from epub_builder import ASSETS, BOOKS_DIR
from epub_builder.cli import add_common_args
from epub_builder.images.html import get_image_html, size_class, wraps
from epub_builder.pandoc import write_epub
from epub_builder.text import cjk_quotes, clean_whitespace, set_fullwidth, to_traditional
from epub_builder.zhuyin import add_names, add_zhuyin, load_names

from cover import make_cover
from cut_images import cut_all
from english import load_english
from fetch import PAGES

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
ROMAN = re.compile(r"^[IVXL]+$")
SKIP_IMAGES = {"xwz00"}  # the site's title graphic, with its watermark
END = "全文完"
TITLE = "小王子"
BILINGUAL_TITLE = "小王子_中英"
AUTHOR = {"traditional": "[法] 聖埃克蘇佩里", "simplified": "[法] 圣埃克苏佩里"}  # s2tw turns 里 into 裡


def roman_to_int(numeral):
    values = {"I": 1, "V": 5, "X": 10, "L": 50}
    total = 0
    for a, b in zip(numeral, numeral[1:] + " "):
        total += -values[a] if values.get(b, 0) > values[a] else values[a]
    return total


def parse_book():
    """Return (dedication, chapters): dedication = [("center" | "p", text)],
    chapters = [(n, [text | {"image": name, "alt": site's caption}])]."""
    dedication, chapters = [], []
    for page in PAGES:
        text = (OUT / "raw" / page).read_bytes().decode("gb18030")
        tree = lxml_html.fromstring(re.sub(r"^<\?xml[^>]*>", "", text.lstrip()))
        for el in tree.iter("center", "p"):
            text = clean_whitespace(el.text_content())
            images = [(Path(img.get("src")).stem, clean_whitespace(img.get("alt") or "")) for img in el.iter("img")]
            if el.tag == "center":
                if ROMAN.match(text):
                    chapters.append((roman_to_int(text), []))
                elif text.startswith(END):
                    return dedication, chapters
                elif text and not images and not text.startswith("★") and not chapters:
                    dedication.append(("center", text))
            elif el.find(".//a") is not None or el.getparent().tag == "center":
                continue  # page navigation
            else:
                target = chapters[-1][1] if chapters else None
                for name, alt in images:
                    if target is not None and name not in SKIP_IMAGES:
                        target.append({"image": name, "alt": alt})
                if text:
                    (target if target is not None else dedication).append(text if target is not None else ("p", text))
    return dedication, chapters


def load_sizes(path=HERE / "sizes.tsv"):
    """{picture: size class} from sizes.tsv (picture \t tiny | small | medium | large | huge; # comments)."""
    rows = [line.split("\t") for line in path.read_text().splitlines() if line.strip() and not line.startswith("#")]
    return {name: size.strip() for name, size in rows}


def picture_html(name, alt, sizes):
    """The picture block for out/cutouts/{name}.png. Text wraps beside it when it is narrow (images.html.wraps). Its size class comes from sizes.tsv, else from the size the
    site shows the picture at (the site's page is 350 px wide, its full-page pictures about 350 × 500); its aspect
    from the cut-out."""
    cut = cv2.imread(str(OUT / "cutouts" / f"{name}.png"), cv2.IMREAD_UNCHANGED)
    size = sizes.get(name)
    if size is None:
        site = cv2.imread(str(OUT / "raw" / "images" / f"{name}.jpg"))
        size = size_class(site.shape[1], site.shape[0])
    aspect = cut.shape[1] / cut.shape[0]
    return get_image_html(f"cutouts/{name}.png", alt, size, aspect, wrap=wraps(size, aspect))


def english_section(heading, paragraphs):
    """An English section: its own file, horizontal (english.css), lang en."""
    def convert(text):
        return html.escape(text.replace("--", "---"), quote=False)  # pandoc's smart typography: --- is an em dash

    return f"{heading} {{.english .unnumbered lang=en}}", [convert(text) for text in paragraphs]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    add_common_args(parser)
    parser.add_argument("--bilingual", action="store_true",
                        help="each chapter in Chinese, then in English (Katherine Woods, horizontal); "
                             "output books/小王子_中英.epub")
    args = parser.parse_args()
    traditional = args.script == "traditional"
    names = load_names(HERE / "names.tsv")
    sizes = load_sizes()

    def convert(text):
        if traditional:
            text = to_traditional(text)
        if traditional or args.vertical:
            text = cjk_quotes(text)
        text = html.escape(text, quote=False)
        return set_fullwidth(add_zhuyin(text, names) if args.zhuyin else add_names(text, names))

    dedication, chapters = parse_book()
    if args.chapters:
        chapters = [c for c in chapters if c[0] in args.chapters]
    if args.illustrations:
        cut_all([p["image"] for _, ps in chapters for p in ps if isinstance(p, dict)])

    english = dict(load_english()) if args.bilingual else {}

    sections = []
    if not args.chapters or 1 in args.chapters:
        heading, *rest = dedication
        sections.append((convert(heading[1]) + " {.unnumbered}",
                         [f'<p class="center">{convert(t)}</p>' if kind == "center" else convert(t) for kind, t in rest]))
    for n, paragraphs in chapters:
        sections.append((f"[{n}]{{.tcy}}", [
            (picture_html(p["image"], to_traditional(p["alt"]) if traditional else p["alt"], sizes)
             if args.illustrations else None) if isinstance(p, dict)
            else convert(p) for p in paragraphs]))
        if args.bilingual:
            sections.append(english_section(f"Chapter {n}", english[n]))
    sections = [(h, [p for p in ps if p]) for h, ps in sections]

    css = [HERE / "xiaowangzi.css"] + ([HERE / "english.css"] if args.bilingual else [])
    if args.illustrations:
        css += [ASSETS / "images.css"] + ([ASSETS / "images_vertical.css"] if args.vertical else [])
    metadata = {"title": TITLE, "author": [AUTHOR[args.script]],
                "lang": "zh-TW" if traditional else "zh-CN"}
    epub_path = args.output or BOOKS_DIR / f"{BILINGUAL_TITLE if args.bilingual else TITLE}.epub"
    write_epub(sections, metadata, OUT / "book.md", epub_path, resource_path=OUT,
               cover=make_cover(TITLE, AUTHOR[args.script].removeprefix("[法] "), args.script) if args.illustrations else None,
               vertical=args.vertical, css=css)
    print(f"{len(chapters)} chapters -> {epub_path}")


if __name__ == "__main__":
    main()
