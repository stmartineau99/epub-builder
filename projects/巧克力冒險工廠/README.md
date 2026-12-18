# 巧克力冒險工廠

This project makes a reflowable reading edition of *Charlie and the Chocolate Factory* in traditional Chinese. The
source is a fixed-layout EPUB: each page is an image of vertical text with zhuyin. The project reads the text with
OCR and makes a new EPUB with these features:

- Zhuyin above each character, made again from the text.
- Vertical text, with pages that go from right to left.
- The black-and-white drawings of the book, in the colour of the reader's theme.

This was the first book of epub-builder. The text steps in "Text" are shared code. Other projects (for example
`小王子`) use the same steps.

Output: `~/Chinese/books/巧克力冒險工廠.epub`. Use `-o` for a test build.

## How to make the book

Put the source EPUB in `source/` (not in git). Then run these commands from this folder, in the `epub-ocr`
environment (`micromamba run -n epub-ocr python …`):

```
python -m epub_builder.ocr.pages SOURCE.epub --out out               # OCR of each page → out/ocr.json
python -m epub_builder.images.extract_figures SOURCE.epub --out out  # drawings → out/figures.json, out/figures/
python -m epub_builder.images.cut_figures SOURCE.epub --out out      # drawings cut from the paper → out/cutouts/
python build.py SOURCE.epub --zhuyin --vertical --illustrations [-o test.epub]
```

The source is already traditional Chinese. Thus the options `--zhuyin`, `--vertical` and `--illustrations` are off
by default. Set them for the full book. If you do not use `-o`, the build replaces
`books/巧克力冒險工廠.epub`.

To fix the text, change the inputs and build again. Do not change the EPUB:

- `ocr_corrections.json`: `{page: {segment: text, or null to remove it}}`.
- `names.tsv`: names (Chinese \t original).

## OCR

Code: `epub_builder/ocr/pages.py`, `epub_builder/ocr/paragraphs.py`.

Settings are in column widths (the median width of a text column), unless they have a unit.

| # | Step | Method | Settings |
|---|---|---|---|
| 1 | Read pages | Page images in spine sequence from the EPUB (OPF) | |
| 2 | OCR | PaddleOCR | |
| 3 | Remove the running header | Band at the top of the page | `HEADER_BAND 0.10` (of page height) |
| 4 | Remove the zhuyin | Columns narrower than the text columns; short boxes; kana or Latin misreads | `ZHUYIN_WIDTH 0.75`, `SHORT_WIDTH 0.85`, `REF_SCORE 0.9` |
| 5 | Find corner brackets | Ink shape test (size, fill, ink along two strokes) | `BRACKET_WIDTH 0.5–0.85`, `BRACKET_HEIGHT 0.15–0.55`, `BRACKET_FILL 0.4`, `BRACKET_EDGE 0.85` |
| 6 | Find paragraphs | Column indent | `INDENT 1.0` |
| 7 | Corrections | `ocr_corrections.json` | |
| 8 | Join paragraphs | Join the column segments of each chapter. Remove the OCR text of the chapter title. | |

Chapters come from the `toc.ncx` of the source. Numbered entries are chapters. The other entries are front and back
matter.

## Illustrations

Code: `epub_builder/images/extract_figures.py`, `epub_builder/images/cut_figures.py`, `get_figure_html` in
`epub_builder/images/html.py`.

| # | Step | Method | Settings |
|---|---|---|---|
| 1 | Find | Erase all OCR boxes and brackets; the ink that stays is a drawing. Morphological closing joins its strokes. | `INK 200` (grey level), `ERASE_MARGIN 0.3`, `CLOSE_KERNEL 1.0`, `MIN_SIZE 3.0` |
| 2 | Crop | Bounding box with a margin | `CROP_MARGIN 0.5`, `MAX_SIDE 1200` (px), `JPEG_QUALITY 85` |
| 3 | Cut out | Outline of the drawing, minus the OCR boxes; alpha = ink darkness | `PAPER_PERCENTILE 90`, `OUTLINE_MARGIN 0.15`, `TEXT_MARGIN 0.1` |
| 4 | Show | Inline SVG: a rectangle in the text colour, masked by the drawing | `FIGURE_SCALE 0.324` (drawing width in characters, relative to the print) |

The SVG mask gives the drawing the colour of the text. Thus the drawings follow the reader's theme (light or dark).
A drawing goes after the next paragraph break after its position on the page.

## Text

These steps are shared code. `build.py` of each project calls them.

| # | Step | Code | Method |
|---|---|---|---|
| 1 | Full-width punctuation | `set_fullwidth` in `text.py` | Change half-width punctuation to full-width. Put each group of digits in a `.tcy` span, so that the digits stand upright in vertical text. |
| 2 | Zhuyin | `add_zhuyin` in `zhuyin.py` | Bopomofo for each Han character from pypinyin. Neutral-tone dot first (Taiwan style). |
| 3 | Names | `load_names`, `add_names` in `zhuyin.py` | `.name` span for each name in `names.tsv`. The longest name matches first (威利·旺卡 before 旺卡). |
| 4 | EPUB | `write_epub` in `pandoc.py` | Pandoc markdown (`out/book.md`) to EPUB 3, one file for each chapter. |
| 5 | Check | `check_xhtml` in `pandoc.py` | Parse each XHTML file. Readers do not open a page that is not well-formed. |

**Zhuyin markup.** The build writes `<ruby>字<rt data-zy="ㄗˋ"></rt></ruby>`. CSS shows the reading from the
attribute. Thus the reader cannot select or copy the reading.

**Vertical mode** (`--vertical`) adds these items:

- `assets/vertical.css`.
- Right-to-left page progression.
- The BopomofoRuby font (OFL-1.1), embedded in the EPUB.

**Chapter numbers** are in a `.tcy` span, thus they stand upright in vertical text.

## Problems and solutions (2026-10-30 to 2026-10-31)

1. **The source has no text.** Each page is a JPG image (290 pages).
   - Solution: OCR with PaddleOCR (PP-OCRv5, traditional Chinese, vertical text). On a CPU, one page takes
     approximately 18 s. The full book takes approximately 1.5 hours. The OCR results are cached, so the later
     steps run again in seconds.
2. **OCR reads the zhuyin as text.**
   - Solution: remove boxes with only bopomofo, boxes narrower than the text columns, and short narrow boxes
     (`ZHUYIN_WIDTH`, `SHORT_WIDTH`).
   - A stray "C" in the text was zhuyin that OCR read as a Latin letter. Kana misreads had the same cause. Solution:
     remove boxes with kana or Latin letters (`JUNK`).
3. **Most quotation marks are missing.** The book uses corner brackets 「」, turned for vertical text. OCR dropped
   most of them: in the first pages, 137 speech colons, but only 39 opening and 1 closing bracket.
   - Solution: find the brackets in the image by their shape (size, fill, ink along two strokes), and put them in
     the gaps that OCR left. The detector tells 『』 from 「」 by the number of strokes through the middle.
   - Result: 2,466 brackets in the full book. Approximately 66 places do not follow a simple open–close pattern.
     The ones we examined were correct: a quote that continues over several paragraphs, or a nested quote that
     crosses a page break.
4. **Zhuyin from the image is not reliable.** The tone marks are only a few pixels wide.
   - Solution: make the zhuyin again from the OCR text with pypinyin. Characters with more than one reading can get
     the wrong reading. pypinyin uses mainland readings, for example for 星期 and 垃圾.
5. **Tone marks in the wrong position.** We tried several CSS offsets for the tone marks. None was correct in all
   readers.
   - Solution: the official CMEX method ("Bopomofo on Web"): plain markup (`<rt>ㄓㄨˋ</rt>`) and the BopomofoRuby
     font, which puts the tone marks in position. The font is only for the zhuyin.
   - Lesson: for typography and format, find the official standard first. Test in WebKit (the engine of readest on
     Mac and iPhone) before the user tests on the phone.
6. **Zhuyin gets in the way of word lookup.**
   - Solution: the zhuyin cannot be selected or tapped (`user-select: none`, `pointer-events: none`). Later, CSS
     shows the reading from the `data-zy` attribute, so the reading is not part of the text at all.
7. **No page margins.** The pandoc option `--css` replaces the default stylesheet of pandoc, which had the margins.
   - Solution: `vertical.css` sets its own padding on the body (2em top and bottom, 1.5em at the sides). Readest
     sets its own page margins and ignores this padding.
8. **Drawings too large, and not where the print has them.** In print, the text is at the top and the drawing is
   below it, small relative to the text.
   - Solution: the drawing width is in em, from its printed width in columns (`FIGURE_SCALE`). The drawing is a
     float to `inline-end`, the bottom of the page in vertical text, so the text columns go above it.
9. **Malformed XHTML.** One escaped `&lt;ruby&gt;` at the start of a paragraph made a chapter file malformed.
   Readers do not open such a page.
   - Now `check_xhtml` parses each file after the build and stops on such an error.

Other decisions:

- Vertical text is better than horizontal text with zhuyin above (decision of the user).
- The cover is the cover image of the source EPUB.
- The input must be DRM-free. `epub_io.py` stops on a book with DRM.

## Known issues

- OCR errors that we did not find yet in the text: 雨 → 兩, 夭 → 天, and `·` for 。 or ， in the author appendix.
