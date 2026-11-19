"""巧克力冒險工廠: build a reflowable EPUB from the OCR of the fixed-layout source EPUB, split into chapters by its
toc.ncx. Run the OCR steps first (see README.md)."""
import argparse
import re
import zipfile
from pathlib import Path

from epub_builder import BOOKS_DIR
from epub_builder.cli import add_common_args
from epub_builder.epub_io import get_book_info
from epub_builder.images.html import get_figure_html
from epub_builder.ocr.paragraphs import get_paragraphs, load_figures, load_pages
from epub_builder.pandoc import write_epub
from epub_builder.text import set_fullwidth
from epub_builder.zhuyin import add_names, add_zhuyin, load_names

HERE = Path(__file__).resolve().parent
CHAPTER_TITLE = re.compile(r"^\d+\s")  # numbered TOC entries are chapters; the rest is front/back matter
FIGURE_SCALE = 0.324  # drawing width relative to its printed size, in characters


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("epub", type=Path, help="the fixed-layout source EPUB")
    parser.add_argument("--out", type=Path, default=HERE / "out")
    # the source is already traditional; options stay opt-in as before the move
    add_common_args(parser, zhuyin=False, illustrations=False, vertical=False, script=False)
    args = parser.parse_args()
    names = load_names(HERE / "names.tsv")

    with zipfile.ZipFile(args.epub) as zf:
        metadata, toc, cover_path = get_book_info(zf)
        if cover_path:
            cover_file = args.out / f"cover{Path(cover_path).suffix}"
            cover_file.write_bytes(zf.read(cover_path))
    pages = load_pages(args.out, HERE / "ocr_corrections.json")
    page_index = {page["xhtml"]: i for i, page in enumerate(pages)}
    figures = load_figures(args.out) if args.illustrations else {}

    starts = [(title, page_index[xhtml]) for title, xhtml in toc if xhtml in page_index]
    chapters = []
    for (title, start), (_, end) in zip(starts, starts[1:] + [(None, len(pages))]):
        number = CHAPTER_TITLE.match(title)
        if number and (args.chapters is None or int(number.group()) in args.chapters):
            chapters.append((title, get_paragraphs(pages[start:end], title, figures)))
    # chapter number in a .tcy span, set upright in vertical text
    chapters = [(CHAPTER_TITLE.sub(lambda m: f"[{m.group().strip()}]{{.tcy}} ", title),
                 [get_figure_html(p, args.out, FIGURE_SCALE) if isinstance(p, dict)
                  else set_fullwidth(add_zhuyin(p, names) if args.zhuyin else add_names(p, names))
                  for p in paragraphs])
                for title, paragraphs in chapters]

    epub_path = args.output or BOOKS_DIR / f"{metadata['title']}.epub"
    write_epub(chapters, metadata, args.out / "book.md", epub_path, resource_path=args.out,
               cover=cover_file if cover_path else None, vertical=args.vertical)
    print(f"{len(chapters)} chapters -> {epub_path}")


if __name__ == "__main__":
    main()
