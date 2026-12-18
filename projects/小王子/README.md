# 小王子

This project makes a reading edition of *Le Petit Prince* in traditional Chinese. The book has these features:

- Zhuyin above each character.
- Vertical text, with pages that go from right to left.
- Saint-Exupéry's watercolour pictures, made as clean as the sources let us.

The text comes from xiaowangzi.org, in simplified Chinese. The book has 46 pictures. 19 of them come from a
high-resolution scan of a French edition on archive.org.

Output: `~/Chinese/books/小王子.epub`. The name is always the same. Use `-o` for a test build.

## Versions

| Version | Date | Changes |
|---|---|---|
| 1 | 2026-11-19 | First complete book: text, zhuyin, vertical layout, cover, 46 pictures (19 from the scan). |
| 3 | 2026-12-18 | `--bilingual`: a second book, `小王子_中英.epub`. After each Chinese chapter comes the same chapter in English (Katherine Woods), in horizontal text. |
| 2 | 2026-11-19 | Picture layout: five size classes that we set by hand, the same space above and beside each picture, text beside narrow pictures. Fix for text on top of pictures. |

Add a row when a change has an effect on what the reader sees (text, layout or pictures).

## How to make the book

Run the scripts from this folder, in the `epub-ocr` environment (`micromamba run -n epub-ocr python …`):

```
python -I fetch.py             # one time only: 9 pages + 47 pictures → out/raw/
python hires.py                # 19 drawings from the archive.org scan → out/hires/, out/hires.json, out/hires_matches.json
python cut_images.py --force   # cut the pictures out of their paper → out/cutouts/ (+ out/cutouts_preview.html)
python build.py                # → books/小王子.epub
python build.py --chapters 1 -o /tmp/ch1.epub   # test build of one chapter
```

Options (shared, in `epub_builder/cli.py`):

| Option | Default |
|---|---|
| `--script {traditional,simplified}` | traditional |
| `--[no-]zhuyin` | zhuyin |
| `--[no-]illustrations` | illustrations |
| `--[no-]vertical` | vertical |
| `--chapters` | all chapters |
| `--bilingual` | off. On: output `books/小王子_中英.epub` |
| `-o` | `books/小王子.epub` |

Review pages. Open them in a browser:

| Script | Page | Shows |
|---|---|---|
| `sizes_review.py` | `out/sizes.html` | Each picture at its size. |
| `compare_hires.py` | `out/hires_compare.html` | Site picture, raw scan and the picture that the book uses. |
| `blend_test.py` | `out/blend_test.html` | Pictures on a cream page with `mix-blend-mode: multiply`. This is from a plan that we stopped. |

## Text

1. **Source.** The source is 9 HTML pages from xiaowangzi.org, in GB18030. `fetch.py` keeps them in `out/raw/`.
   Thus the build does not need the internet.
2. **Parse.** `parse_book` in `build.py` reads the `<center>` and `<p>` elements of each page, in sequence:
   - A `<center>` with only a Roman numeral starts a chapter. There are 27 chapters (I–XXVII).
   - Centred text before chapter I is the dedication. It has no chapter number.
   - `全文完` ends the book. The script ignores `★` lines and the page navigation links.
   - An `<img>` in a paragraph becomes a picture at that position. The site's caption becomes its alt text.
   - `xwz00` is the title graphic of the site. The book uses it only for the cover.
3. **Clean.** `epub_builder/text.py` does these steps, because the source is a simplified-Chinese web page:
   - It removes the spaces between Chinese characters.
   - It changes simplified characters to traditional characters with OpenCC **s2tw**. This changes only
     characters. It does not change words to Taiwan usage.
   - It changes curly quotes to 「」『』.
4. **Shared text steps.** Full-width punctuation, zhuyin, names and the EPUB are the same as for the first book.
   See "Text" in [`../巧克力冒險工廠/README.md`](../巧克力冒險工廠/README.md). This book has one name in
   `names.tsv`: 萊翁·維爾特 (Léon Werth). `xiaowangzi.css` centres the dedication.
5. **Alt text.** Pandoc writes an empty `alt` as a bare attribute, and readers do not accept it. Thus
   `get_image_html` always writes an alt text.
6. **Cover.** `cover.py` makes the cover from xwz00, the prince with the birds:
   - It removes the French title and the watermark of the site.
   - It writes 小王子 / 聖埃克蘇佩里 in Kaiti TC Bold. The title has the orange colour of the planet.
   - The size is 1480 × 2048 px.

## Translation

The last page of the site says 本版《小王子》是一九九七年网络版的修改版. Thus the text is a changed version of an
**online edition from 1997**. The site does not give the name of the translator. We do not know who the translator
is:

- It is not the translation of 馬振騁. In chapter I, this text has 《真实的故事》, and their text has 《亲身经历的故事》.
- It is not the translation of 林秀清. Chapter 22 is different.

The book metadata gives only the author (聖埃克蘇佩里). The text writes 象 for 像 (我象是…, 好象…). We keep this
as the source has it, because OpenCC s2tw changes characters, not usage.

## English text (`--bilingual`)

- **Source.** Katherine Woods' translation, a PDF on blogs.ubc.ca. `fetch.py` keeps it in `out/english/woods.pdf`.
  This translation has copyright (US: until 2039). Use the book only for personal reading. Do not distribute it.
- **Parse.** `english.py` reads the lines and their positions with pypdfium2. Only chapters 1–27 go into the book.
  The parser ignores the front matter, the dedication and the newspaper article after the story.
  - A line with only a number is the page number when it is equal to the page number of its page. If not, it
    starts the next chapter. The chapters must be in sequence, or the parser stops with an error.
  - The text has no paragraph indent and a ragged right edge. Thus a line ends its paragraph when the first word of
    the next line would fit after it. A line that ends with `"` before a line that starts with `"` also ends its
    paragraph.
  - pdfium writes U+FFFE for a hyphen at a line break. The parser changes it back to `-`.
- **Layout.** Each English chapter is a separate file (`Chapter n`, `lang="en"`). `english.css` makes it horizontal
  with `html:has(body > section.english)`. Readest gets the writing mode of each file from its `body`. `--` becomes
  `---`, which pandoc changes to an em dash.
- **Tests.** `python -m unittest test_english`.
- **Status.** We examined chapter 1 in the foliate-js reader (`reader_test`) but not on the phone. Page turns in
  the English chapters follow the book's right-to-left page progression.

## Illustrations

### Two image sets

| | Site set | Scan set |
|---|---|---|
| Source | xiaowangzi.org. `fetch.py` downloads it. | archive.org item `saintexuperylepetitprince`: an epub of page scans of a French edition. `hires.py` downloads it. |
| Location | `out/raw/images/xwz00.jpg` … `xwz46.jpg` (47 files) | `out/archive/lpp_fr.epub`. The pages are in `out/archive/fr/image_*.jpeg`. |
| Contents of one image | One picture, cut from its page, on white | A full page: the picture, the paper, the text and the page number |
| Size | 350 px wide or less | Approximately 2000 px for each page |
| Appearance | Good: correct colours, clean paper. Bad: small, blurred by JPEG, a tinted halo (lavender, pale blue) around the drawings. | Good: the vintage colours and halftone dots of the printed book. Bad: tone of the paper, shadow of the spine, show-through of text from the other side, drawings that the page edge cuts. |
| Link to the text | Yes. The chapter HTML names each picture, in reading sequence, with captions. | No. Image matching (SIFT) finds the pictures. We do not use the page sequence or the captions. |

**Source of each picture in the book.** `out/hires.json` gives the data for each picture: the page, the match
quality and how much the fill added.

| Pictures | Set | Reason |
|---|---|---|
| xwz04 10 15 16 17 23 28 29 31 32 34 35 36 37 39 41 42 43 45 (19) | **Scan** (`extract`, `out/hires/`) | The scan has these pictures. Most of them are full-page drawings. |
| xwz01 02 03 05 06 07 08 09 11 12 13 14 18 19 20 21 22 24 25 26 27 30 33 38 40 44 46 (27) | **Site** | Not in the scan (`hires.json`: "not in scan"). No page had a match with sufficient SIFT inliers. |
| xwz00 | **Site**, cover only | The title graphic of the site. `cover.py` removes its French title and watermark. |

**Use of the site set for the 19 scan pictures.** The scan gives the pixels. But the site picture is the reference
for all decisions about the scan picture:

- **Find:** it finds the drawing on the correct scan page, and its exact position (registration, step 1).
- **Check:** it makes sure that the scan shows the same composition (step 5).
- **Mask:** its silhouette is the cut-out mask (step 6). The mask decides which pixels are paper.
- **Show-through:** the step makes pale grey lighter only where the site picture is plain paper (step 7).
- **Fill:** it fills the parts that the page edge cuts, where it is the only source (step 9). Its silhouette is
  the mask there (step 10).
- **Frame fade:** the sides where its rectangular frame cuts through a painting get the fade (step 11).
- **Picture fixes:** these apply to the site picture first. The scan picture then gets the same change. Example:
  `ERASE` removes the French caption of xwz42.

The site pixels go into a picture only in the fill. All other pixels come from the scan.

### Image Processing

Code: `extract` in `epub_builder/images/hires.py`.

The steps are in sequence. Settings are fractions of the drawing size in scan pixels, unless they have a unit.

| # | Step | Method | Settings |
|---|---|---|---|
| 1 | Match | Image registration: SIFT, Lowe's ratio test, affine transform with RANSAC | `MIN_INLIERS 10`, `SCALE_RANGE 3–12` |
| 2 | Flat field | Flat-field correction: normalized convolution (Gaussian) of the paper colour | `FLAT_SIGMA 0.08`, `PAPER_CHROMA 8` |
| 3 | Crop | Bounding box of the site drawing, mapped onto the scan | |
| 4 | Whiten | White-patch white balance, white point | `WHITE_POINT 0.96` |
| 5 | Agreement check | Fraction of site lines with scan ink near them | `MIN_AGREEMENT 0.6` |
| 6 | Cut-out | Silhouette of the site drawing (morphological closing, flood fill), dilated and feathered; alpha compositing | `OBJECT_MASK "silhouette"`, `OBJECT_BAND 0.012`, `OBJECT_FEATHER 0.004` |
| 7 | Show-through | Bleed-through removal: lightness and chroma limits in CIELAB, only on plain paper | `GHOST_LIGHT 0.86`, `GHOST_CHROMA 8` |
| 8 | Deepen | Gamma correction, chroma increase in CIELAB | `GAMMA 1.3`, `SATURATION 1.15` |
| 9 | Fill | Site picture (bicubic), colour fit (`border_fit`: least squares on Gaussian local means), alpha blend over a distance-transform seam | `FILL_ONLY_WHERE_NEEDED`, `SEAM 0.06`, `FILL_STEPS ("border_fit",)`, `MAX_MISSING 0.3` |
| 10 | Cut again | Cut-out mask after the fill | |
| 11 | Frame fade | Vignette: smoothstep ramp, edge changed by Gaussian-filtered noise | `FRAME_FADE 0.08`, `FRAME_FADE_ROUGH 0.25`, `FRAME_CUT 0.04` |
| 12 | Resize | Area interpolation | `OUT_SIDE 1200` (px) |
| 13 | Sharpen | Unsharp masking on CIELAB L | `SHARPEN 0.7`, sigma 1.5 px |
| 14 | Bleed (off) | Black-hat transform to find the lines, inpainting (Telea), Gaussian blur of the paint, lines back as a multiplicative layer | `BLEED 0`, `BLEED_MODE "outward"` |

**Status of step 14.** The step is in the code, but it is off. The `outward` mode was not a good choice. The `both`
mode was worse (see "Tried and not used"). We can still use a bleed step. The next test is **inward** bleed: the
blur only makes the paint lighter (a max). Thus the paint fades inside its edge and does not go past it. The code
does not have this mode yet. The modes in the code are `outward` and `both`.

Exceptions for each picture, in `projects/小王子/hires.py`:

| Name | Picture | Function |
|---|---|---|
| `CROP` | xwz17 | Keep only the part that the scan shows. |
| `ERASE` | xwz42 | Remove the French caption from the site picture before use. Thus the scan version also loses it. |
| `SKIP` | xwz00 | The cover. Do not process it. |

#### Image cutout

This part took the most work. We learned these lessons:

1. **Follow the drawing closely.** The first version kept all scan pixels within 3 % (approximately 70 scan px) of
   the site drawing. Thus text near a drawing stayed as faint patches (xwz15, around the stars). The alignment of
   the site drawing is correct to approximately one site pixel. Thus its **silhouette** plus **1.2 %** is
   sufficient. The silhouette is the drawing with its holes filled and its small gaps closed.
2. **Do not let the cut-out remove parts of the drawing.** We tried GrabCut: graph-cut segmentation with Gaussian
   mixture colour models, on a trimap (sure drawing, uncertain band, sure page). GrabCut removed outer pencil lines
   and pale washes (the rim of the planet in xwz23, small flowers). This made the pictures less sharp. The
   silhouette contains all lines, thus it is a safer guide. `OBJECT_MASK = "grabcut"` is still in the code. Do not
   use it.
3. **Use the site picture only where necessary.** Its JPEG has a tinted halo (lavender, pale blue) around the
   drawings. In the first version, we blended it in along all edges of the scan page. This caused lavender spots
   above the hair of xwz15 and around its scarf. Now the fill uses the site picture only where the drawing
   continues past the page edge. After the fill, the cut-out mask applies again (steps 9–10). Also, the site print
   and the French print are a little different. For example, the scarf in xwz15 is larger in the site version.
   Thus some site pixels past the page edge are not "missing drawing".
4. **Follow a problem through the steps before you fix it.** The two spot problems looked like cut-out errors. The
   real cause was the fill blend. `epub_builder.images.hires.debug` keeps the intermediate images of the last
   `extract()` call for this purpose: `before_erase`, `erase_weight`, `valid`, `site`, `silhouette`,
   `processed`, `fill`, `fill_weight`, `blended`.

#### Tried and not used

| Method | Reason |
|---|---|
| Real-ESRGAN (GAN super-resolution) to enlarge the site pictures for the fill | Too sharp. It looked modern next to the scan. The code is in `epub_builder/images/upscale.py`, and the binary is in `vendor/` (not in git). No script uses it. |
| Colour transfer from the site to the scan (`match_colours=True`, mean and standard deviation matching for each channel in CIELAB) | It removes the vintage appearance of the print. We want that appearance. |
| Sharpen only the fill (`FILL_SHARPEN`) | Too sharp. We prefer sharpening of the full picture at 0.7. |
| GrabCut cut-out | It cut into the drawings (see "Cut-out of the drawing"). |
| Soft paint edges, `both` mode | It makes the colour lighter and paler. |
| Soft paint edges, `outward` mode (step 14) | Not a good choice. It stays off. We can still try inward bleed (see step 14). |
| Fill corrections: `tones` (histogram matching), `continue` (extend the edge colours of the scan outward), `texture` (copy the high-pass grain of the scan, mirrored, into the fill) | In the code, but off. `continue` is the next test for fills that do not match the scan (xwz32: grey wall in the scan, lavender wall in the fill). |

### Site pictures

Code: `improve_lowres` in `epub_builder/images/lowres.py`.

The 27 pictures without a scan get these steps before the cut-out:

| # | Step | Method | Settings |
|---|---|---|---|
| 1 | JPEG clean-up | Non-local means denoising | `DENOISE 4` |
| 2 | Enlarge | Lanczos interpolation | `SCALE 3` |
| 3 | Paper clean-up | White-patch white balance, white point; pale colourless pixels to white | `HALO_LIGHT 0.88`, `HALO_CHROMA 10` |
| 4 | Sharpen | Unsharp masking on CIELAB L | `SHARPEN 0.7` |

Without step 1, step 4 also makes the JPEG grain sharper. Step 3 also makes very pale pencil shading lighter (the
wool in xwz05) and some pale lines. We accept this at this time.

### Cut-outs for the book

Code: `cut_images.py`, with `cut_white_background` in `epub_builder/images/cutout.py`.

The book has a **white page**. Each picture comes from `out/hires/` if it is there, or else from the improved site
picture. The script makes the paper around the drawing transparent, and writes PNG files to `out/cutouts/`.

| Step | Method | Settings |
|---|---|---|
| Close outline gaps | Morphological closing | 7 px |
| Remove the paper | Connected-component labelling from the image border | |
| Clean soft edges | Colour decontamination (un-premultiply against white) | |
| Trim | Bounding box of the visible pixels | 2 px margin |

**White inside the drawings stays** (`ENCLOSED = False`). This includes paper inside outlines, for example between
the body of xwz38 and the hill, and between the legs of xwz20 and the watering can. Colour cannot show the
difference between paper inside an outline and white parts of a drawing (a shirt, the wool of a sheep). Thus a
removal would not be consistent. On a white page, this white does not show. GrabCut does not help here, because it
also decides by colour. We stopped the plan for a cream page with `mix-blend-mode: multiply`.

### Image Rendering

Code: `sizes.tsv`, `picture_html` in `build.py`, `get_image_html` and `wraps` in `epub_builder/images/html.py`.
CSS: `epub_builder/assets/images_vertical.css` (vertical text) and `images.css` (horizontal text, and the
page-size variables).

**Storybook layout.** This is the layout for vertical text, the default. A picture starts a page and is at the
bottom of the page. The text after the picture fills the columns above it. Each picture has these properties:

- A **size class**. We set it by hand in `sizes.tsv` (picture \t class). The class sets the maximum share of the
  page height that the picture can use:

  | Class | Maximum share of the page height | Examples |
  |---|---|---|
  | tiny | 20 % | the lambs, the box (05–08) |
  | small | 30 % | the boa drawings, the hat (01–03), the fox (38) |
  | medium | 45 % | most single figures, for example the astronomer (13) |
  | large | 65 % | the full-page scenes |
  | huge | 80 % | the most important scenes: the prince on his asteroid (10), the baobabs (14, 16) |

- **1.5em of space** between the picture and the text above it. The space is the same on all pages.
- **1.5em of space on its left and right sides.** Thus the picture is narrower than the text block.
- **Full width, or text beside it.** Most pictures use the full width, with no text beside them. A narrow picture
  is at the right edge of the page, where reading starts. The text columns then continue down on its left side.
  Six pictures have text beside them: 05 06 08 18 19 20.

A wide picture can be smaller than its class permits, because the page width limits it. Its frame then becomes
smaller too.

In horizontal text (`--no-vertical`), a picture is a block between paragraphs. From tiny to huge, the maximum
height is 25 / 35 / 60 / 100 / 100 % of the page height. The maximum width is 35 / 50 / 75 / 100 / 100 % of the page
width.

To examine the sizes, run `python sizes_review.py`. Then open `out/sizes.html`. It shows each picture under its
class, at its height on a 640 px page.

#### Construction

Each picture has two boxes:

- `div.picture` is in the text flow. It has `break-before: page` and the aspect ratio of the picture (`--aspect`).
- `.frame` is in `div.picture`. It is a float to `inline-end`. In vertical text, this is the bottom of the page.

| Item | CSS | Reason |
|---|---|---|
| Page size | `--available-width`, `--available-height` (readest); `vh`, `vw` as fallback | In vertical paginated mode, `1vh` is one hundredth of the chapter, not of the page. |
| Page break | `break-before: page` on `div.picture` | Browsers ignore page breaks on floats. |
| Frame width | `--available-width` − 3em, `min-width` the same | No text beside the frame. `min-width` has priority over the `max-width: 100% !important` that readest adds. |
| Frame height | `min(share × (page height − 4em), --img-w ÷ aspect)` | The same space above each picture. |
| Side space | `--side: 1.5em` (padding), `--img-w` = frame width − 3em | |
| Text beside a picture | class `wrap`, set by `wraps` at build time; 360 × 640 px page, 4em free | CSS cannot decide from a threshold. One short column looks too narrow. |
| Picture size | `max-width: 100%`, `max-height: min(100%, --img-w ÷ aspect)` | In vertical text, readest replaces `max-width` but keeps `max-height`. |

In horizontal text, readest does the opposite: it keeps `max-width` and replaces `max-height`. Thus `images.css`
writes each limit both ways, with `--aspect` to convert one into the other. Other ebooks use different methods.
Standard Ebooks and MobileRead use `max-height` in viewport units with `max-width: 100%`. Calibre's paged mode sets
limits for each writing mode. These methods do not work with the stretched iframe of readest.

#### Problems and solutions 

Work done on 2026-11-19.

1. **Pictures much too large.**
   - Cause: the first version set the frame size in `vh`. In the stretched iframe of readest, this is a share of
     the full chapter.
   - Solution: get the page size from `--available-width` and `--available-height`.
2. **Text on top of pictures.** We saw this on the phone, in paginated mode.
   - Cause: the frame was 103 px wide on a 247 px page. The page margins were subtracted from `--available-width`,
     but this variable does not include them. A float keeps text away only from the lines that it crosses. Thus
     the text columns beside the narrow frame continued past it, and the picture covered them.
   - How we found it: we ran the foliate-js `reader.html` (the paginator that readest uses) in headless Chrome and
     WebKit with Playwright. We measured the boxes in the iframe of the book (`tools/epub-builder/reader_test/`).
   - Solution: frame width = `--available-width` − 3em.
3. **Different space above each picture** (26 to 124 px on a 360 × 640 page).
   - Cause: the cropping was not the cause. Each cut-out has only 2 px of margin around its drawing. The cause was
     the frame. Each class had a frame with a fixed height, and the picture was at the centre of the frame. A wide
     picture had empty frame above it.
   - Solution: the frame has the height of the picture (row "Frame height").
4. **Pictures against the text block.** The blackboard of xwz13 looked too near the text.
   - Solution: 1.5em of space on the left and right sides of each picture.
5. **Tall, narrow pictures alone across the page** (xwz18).
   - Solution: text beside narrow pictures (class `wrap`).
6. **Huge pictures alone on their page.** The class huge was first 100 %. The result was not good.
   - Solution: huge is now 80 %, with text above it, the same as the other classes.
7. **Size classes from the site layout.** The first classes came from the share of a 350 × 500 px page that each
   picture uses on the site (`size_class` in `images/html.py`). These classes did not agree with the importance
   of the pictures. For example, the baobabs were medium.
   - Solution: we set the classes by hand. `size_class` is now only a fallback for a picture that is not in
     `sizes.tsv`.

**Lessons:**

- Before you change the book, examine the layout on a mock page with the size of a phone.
- Measure the layout. Do not guess.
- A mock page must clip text that overflows at the text area, not at the outer edge of the page. If not, the first
  column of the next page shows in the margin beside the picture. This looks like a layout error, but it is not.

**Status.** We examined the layout in Chrome on mock pages. We examined the frame width in the foliate-js reader.
We did not examine the layout on the phone yet. We did not examine scrolled mode yet. In scrolled mode, readest
sets the page size and the iframe in a different way (`scrolled()` in `paginator.js` of foliate-js).

## Known issues (version 2)

- xwz42: faint French text from the other side of the page is still on the lower half of the wall. It is on a pale
  grey wash, thus the show-through step does not remove it.
- xwz32: the filled strip on the right does not match the colours of the scan, and it has streaks. Border fit
  decreases the CIE76 ΔE of the local means in the seam band from 21 to 11. The target is less than 3.
- The epub is approximately 14 MB, because the PNG cut-outs are 1200 px. At approximately 800 px, the file would
  be smaller.
- We did not examine the picture layout on the phone yet (see "Status").
