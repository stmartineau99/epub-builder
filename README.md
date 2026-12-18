# epub-builder

Builds Chinese reading epubs for the readest fork: generated zhuyin, vertical right-to-left layout, illustrations. Finished books go to `~/Chinese/books/<title>.epub`; options don't change the name, so a new build replaces the last one.

## Layout

| Path | What it is |
|---|---|
| `src/epub_builder/` | shared code, installed as the package `epub_builder` |
| `projects/<book>/` | one folder per book: its own `build.py`, `names.tsv`, corrections, and a git-ignored `out/` (downloads, OCR, cutouts, markdown) |
| `reader_test/` | renders a built epub in foliate-js's reader (the paginator readest uses) with Playwright, to measure layout bugs without the phone; see its `README.md` |

Shared modules:

| Module | Does |
|---|---|
| `zhuyin.py` | `add_zhuyin` (ruby with a `data-zy` reading drawn by CSS), `load_names` / `add_names` (`.name` spans from a `names.tsv`) |
| `text.py` | `to_traditional` (OpenCC s2tw), `cjk_quotes` (“” → 「」), `clean_whitespace`, `set_fullwidth` (full-width punctuation, `.tcy` digits) |
| `images/` | all image processing: `hires` (swap low-res pictures for the same drawings in high-res page scans; step by step in `projects/小王子/README.md`), `lowres` (improve small web JPEGs: JPEG clean-up, 3× Lanczos, white paper, sharpening), `cutout` (`cut_white_background`: colour art → transparent PNG; `trim`), `html` (`get_image_html`, `get_figure_html`: line art as a theme-coloured SVG mask), `extract_figures` / `cut_figures` (figures in scanned book pages), `upscale` (Real-ESRGAN, unused) |
| `pandoc.py` | `write_epub`: markdown → EPUB 3 with pandoc, one file per chapter; `vertical=True` adds `assets/vertical.css`, RTL pages and the zhuyin font |
| `cli.py` | `add_common_args`: `--script`, `--[no-]zhuyin`, `--[no-]illustrations`, `--[no-]vertical`, `--chapters` |
| `epub_io.py` | read an existing epub's metadata, TOC, cover; DRM check |
| `annotate.py` | add zhuyin to any text epub, keeping its formatting: `python -m epub_builder.annotate book.epub [--vertical]` |
| `ocr/` | scanned (fixed-layout, vertical, zhuyin) books: `pages` (PaddleOCR) → `images.extract_figures` → `images.cut_figures`; `paragraphs` rebuilds paragraphs from the OCR |
| `assets/` | `vertical.css`, `images.css` and `images_vertical.css` (colour pictures sized by class as a share of the reader's page; storybook layout in vertical text), BopomofoRuby font (OFL-1.1) |

## Environment

micromamba env `epub-ocr` (pypinyin, lxml, opencv-contrib, PaddleOCR, pandoc, opencc), with this repo installed editable:

```
micromamba run -n epub-ocr pip install -e ~/Chinese/tools/epub-builder
```

Run project scripts from their folder: `cd projects/<book> && micromamba run -n epub-ocr python build.py …`.

## Projects

### 小王子 (xiaowangzi.org, simplified → traditional)

Full documentation (text, image pipeline, decisions, versions): [`projects/小王子/README.md`](projects/小王子/README.md).

```
python -I fetch.py        # 9 pages + 47 pictures → out/raw/ (once)
python hires.py           # optional: 19 full-page drawings from a high-res archive.org scan → out/hires/
python compare_hires.py   # → out/hires_compare.html: site · raw scan · what the book uses
python cut_images.py      # → out/cutouts/*.png (from out/hires/ when there), out/cutouts_preview.html
python build.py [--chapters 1-2] [--script simplified] [--no-zhuyin] [--no-illustrations] [--no-vertical]
```

Defaults: traditional, zhuyin, illustrations, vertical. Output is `books/小王子.epub` whatever the options. One chapter per Roman numeral (I–XXVII), the dedication before them. Pictures are cut out of their white background; `cover.py` makes the cover from xwz00 (Saint-Exupéry's prince with the birds, the site's French title and watermark erased) with the Chinese title; xwz00 is not used in the text. `cut_images.py` removes the paper around each drawing (white inside stays; `--enclosed` removes that too) and trims the margins.

### 巧克力冒險工廠 (OCR of a fixed-layout epub, already traditional)

Full documentation (OCR, drawings, shared text steps, problems and solutions): [`projects/巧克力冒險工廠/README.md`](projects/巧克力冒險工廠/README.md).

Put the source epub in `projects/巧克力冒險工廠/source/` (git-ignored), then:

```
python -m epub_builder.ocr.pages SOURCE.epub --out out
python -m epub_builder.images.extract_figures SOURCE.epub --out out
python -m epub_builder.images.cut_figures SOURCE.epub --out out
python build.py SOURCE.epub --zhuyin --vertical --illustrations [-o test.epub]
```

Use `-o` for a test build, or it replaces `books/巧克力冒險工廠.epub`.

Fix the text by editing `ocr_corrections.json` (`{page: {segment: text or null}}`) or `names.tsv` and rebuilding, never by patching the epub.

## Starting a new book

Make `projects/<book>/` with a `build.py` that turns the source into `[(heading markdown, [paragraph html])]` and calls `add_common_args` and `write_epub`; copy 小王子's for a web source, 巧克力's for a scan.
