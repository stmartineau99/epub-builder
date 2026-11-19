# 小王子

A traditional-Chinese reading edition of *Le Petit Prince*: zhuyin over every character, vertical right-to-left
pages, and Saint-Exupéry's watercolours, as clean as the sources allow. Built from the simplified text on
xiaowangzi.org; 19 of the 46 pictures come from a high-resolution scan of a French edition on archive.org.

Output: `~/Documents/Chinese/books/小王子.epub` (always this name; `-o` for test builds).

## Versions

| Version | Date | What |
|---|---|---|
| 1 | 2026-11-19 | First complete book: text, zhuyin, vertical layout, cover, 46 pictures (19 from the scan). Image pipeline as described below. |

When something changes what a reader sees (text, layout, pictures), add a row.

## Running it

From this folder, in the `epub-ocr` environment (`micromamba run -n epub-ocr python …`):

```
python -I fetch.py          # once: 9 pages + 47 pictures → out/raw/
python hires.py             # 19 drawings from the archive.org scan → out/hires/, out/hires.json, out/hires_matches.json
python cut_images.py --force   # pictures cut out of their paper → out/cutouts/ (+ out/cutouts_preview.html)
python build.py             # → books/小王子.epub
python build.py --chapters 1 -o /tmp/ch1.epub   # test build of one chapter
```

Options (shared, `epub_builder/cli.py`): `--script {traditional,simplified}`, `--[no-]zhuyin`,
`--[no-]illustrations`, `--[no-]vertical`, `--chapters`, `-o`. Defaults: traditional, zhuyin, illustrations,
vertical.

Review pages (open in a browser): `python blend_test.py` → `out/blend_test.html` (site · raw scan · result, on a
cream page with `mix-blend-mode: multiply`); `python compare_hires.py` → `out/hires_compare.html` (older, on white).

## Text

1. **Source.** xiaowangzi.org, 9 HTML pages in GB18030 (`fetch.py` keeps them in `out/raw/`, so builds run
   offline). The translator is unknown (see below); the metadata gives only the author.
2. **Parsing** (`build.py`, `parse_book`). Each page's `<center>` and `<p>` elements, in order:
   - a `<center>` holding only a Roman numeral starts a chapter (I–XXVII → 27 chapters);
   - centred text before chapter I is the dedication (front matter, unnumbered);
   - `全文完` ends the book; `★` lines and page navigation (links) are skipped;
   - `<img>` inside a paragraph becomes a picture at that point, with the site's caption as its alt text;
     `xwz00` (the site's title graphic) is used only for the cover.
3. **Clean-up** (`epub_builder/text.py`): whitespace between Chinese characters dropped; simplified →
   traditional with OpenCC **s2tw** (characters only, no Taiwan word swaps); curly quotes → 「」『』; half-width
   punctuation → full-width; digit runs in a `.tcy` span so they stand upright in vertical text.
4. **Zhuyin** (`epub_builder/zhuyin.py`): pypinyin's bopomofo per Han character, neutral-tone dot moved first
   (Taiwan style), written as `<ruby>字<rt data-zy="ㄗˋ"></rt></ruby>`; the reading is drawn by CSS from the
   attribute, so it is never selected or copied. Names from `names.tsv` (Chinese \t original; here only
   萊翁·維爾特 Léon Werth) get a `.name` span.
5. **EPUB** (`epub_builder/pandoc.py`): the chapters are written as pandoc markdown (`out/book.md`) and converted
   to EPUB 3, one file per chapter. Vertical mode adds `assets/vertical.css`, right-to-left page progression and
   the embedded BopomofoRuby font. `xiaowangzi.css` centres the dedication. Every XHTML file is checked to parse
   (pandoc writes an empty `alt` as a bare attribute, which readers reject; `get_image_html` never leaves it
   empty).
6. **Cover** (`cover.py`): Saint-Exupéry's prince with the birds (xwz00), the site's French title and watermark
   erased, 小王子 / 聖埃克蘇佩里 in Kaiti TC Bold, the title in the planet's orange, 1480×2048.

## Translation

The site's last page says 本版《小王子》是一九九七年网络版的修改版: this text is a revised version of an
**online edition from 1997**. The site names no translator, and the translator is unknown. It is not 馬振騁's
translation (chapter I's book is 《真实的故事》, theirs 《亲身经历的故事》) and not 林秀清's (chapter 22 differs).

For the book: the metadata names only the author (聖埃克蘇佩里). The text writes 象 for 像 (我象是…, 好象…);
this is kept as the source has it, since OpenCC s2tw converts characters, not usage.

## Pictures

### Two image sets

| | Site set | Scan set |
|---|---|---|
| Source | xiaowangzi.org, downloaded by `fetch.py` | archive.org item `saintexuperylepetitprince`: an epub of page scans of a French edition, downloaded by `hires.py` |
| Stored in | `out/raw/images/xwz00.jpg` … `xwz46.jpg` (47 files) | `out/archive/lpp_fr.epub`, its pages extracted to `out/archive/fr/image_*.jpeg` |
| What one image is | one picture, already cut from its page, on white | a whole page: the picture plus paper, text, page number |
| Size | at most 350 px wide | about 2000 px per page |
| Look | colour-corrected, clean paper, but small and blurred by JPEG; a tinted halo (lavender, pale blue) around the drawings | the printed book's vintage colours and halftone dots, wanted; but with the paper's tone, the spine's shadow, text from the other side showing through, and drawings cut off by the page edge |
| Matches the text | yes: named in the chapters' HTML, in reading order, with captions | no: found by image matching (SIFT), page order and captions unused |

**Which set each picture in the book comes from** (`out/hires.json` has the details: page, match quality, how
much was filled):

| Pictures | Set | Why |
|---|---|---|
| xwz04 10 15 16 17 23 28 29 31 32 34 35 36 37 39 41 42 43 45 (19) | **scan** (processed by `extract`, `out/hires/`) | the scan has them, mostly the full-page drawings |
| xwz01 02 03 05 06 07 08 09 11 12 13 14 18 19 20 21 22 24 25 26 27 30 33 38 40 44 46 (27) | **site** | not found in the scan (`hires.json`: "not in scan"): no page matched with enough SIFT inliers |
| xwz00 | **site**, cover only | the site's title graphic; `cover.py` erases its French title and watermark |

**How the site set is used for the 19 scan pictures.** Even where the scan supplies the pixels, the site picture
is the reference for every decision about them:

- **finding** the drawing on the right scan page and its exact position (registration, step 1);
- **checking** that the scan shows the same composition (step 5);
- **where the drawing is**: its silhouette is the cut-out mask (step 6) and decides what counts as paper;
- **show-through**: pale grey is faded only where the site picture is plain paper (step 7);
- **filling** parts the page edge cut off, where it is the only source (step 9), and the silhouette there (step 10);
- **frame cuts**: the sides where its rectangular frame cuts through a painting get the fade (step 11);
- **per-picture fixes** apply to it first, so the scan's version follows: `ERASE` (xwz42's French caption).

Its pixels end up in a picture only in the fill. Everything else comes from the scan.

### From scan page to picture

Code: `extract` in `epub_builder/images/hires.py`.

In order. "Size" is the drawing's size in scan pixels; constants are fractions of it unless noted.

| # | Step | What it does | Key settings |
|---|---|---|---|
| 1 | **Match** (image registration) | SIFT keypoints of the site picture vs every scan page, Lowe's ratio test, then an affine transform fitted with RANSAC; the best page with ≥ 10 inliers and a plausible scale wins. | `MIN_INLIERS 10`, `SCALE_RANGE 3–12` |
| 2 | **Flat field** (flat-field / background correction) | Divide the page by a smooth estimate of its paper colour, removing the spine shadow and uneven light. The estimate is a normalized convolution (Gaussian) through light, colourless pixels only, so ink and washes don't count as paper. | `FLAT_SIGMA 0.08`, `PAPER_CHROMA 8` |
| 3 | **Crop** | The site drawing's bounding box (JPEG specks removed by connected-component size), mapped onto the scan, plus a margin. Where the box runs past the page, it is marked as "no scan". | |
| 4 | **Whiten** (white balance + levels / white point) | Divide by the paper colour (90th percentile, a white-patch white balance); values above 96 % of paper clip to white. | `WHITE_POINT 0.96` |
| 5 | **Agreement check** | At least 60 % of the site drawing's lines must have scan ink nearby (the scan's ink dilated by 1 %), else the page is a different layout and is rejected. | `MIN_AGREEMENT 0.6` |
| 6 | **Cut-out** (mask from the registered reference + alpha compositing) | Keep only the drawing (see below): the site drawing's silhouette (morphological closing + hole filling by flood fill), warped onto the scan, dilated by 1.2 %; the mask's edge is Gaussian-feathered over 0.4 % and everything outside is composited onto white. Removes the page's text, page numbers and stray marks. | `OBJECT_MASK "silhouette"`, `OBJECT_BAND 0.012`, `OBJECT_FEATHER 0.004` |
| 7 | **Show-through** (bleed-through removal, here by lightness/chroma thresholds in CIELAB) | Fade pale, colourless marks (text from the other side of the page) to white, but only where the site picture is plain paper, so pale grey washes (xwz42's wall) stay. | `GHOST_LIGHT 0.86`, `GHOST_CHROMA 8` |
| 8 | **Deepen** | Gamma correction (γ 1.3) and a chroma boost in CIELAB, because the print's washes are paler than the paintings. White stays white. | `GAMMA 1.3`, `SATURATION 1.15` |
| 9 | **Fill** | Where the drawing runs past the page edge (by more than the 1.2 % alignment tolerance), use the site picture, enlarged (bicubic) and colour-fitted to the scan along the edge (`border_fit`: per-channel linear gain/offset, least squares on Gaussian local means), alpha-blended over a 6 % seam (a linear ramp from the Euclidean distance transform) **only near those places**. Pictures missing more than 30 % keep the site version; xwz17 is cropped instead (`CROP`). | `FILL_ONLY_WHERE_NEEDED`, `SEAM 0.06`, `FILL_STEPS ("border_fit",)`, `MAX_MISSING 0.3` |
| 10 | **Cut again** | The cut-out mask once more, after the fill: the drawing is the scan's mask where the scan exists and the site silhouette where it doesn't. The blend would otherwise bring the site JPEG's tinted background back. | |
| 11 | **Frame fade** (vignette) | Where the site picture's own rectangular frame cuts through a painting (a wash running off the side), fade it out over 8 %: a smoothstep ramp on the distance to that side, its edge perturbed by Gaussian-filtered white noise so it is slightly irregular, like a storybook print. Only sides where ink covers ≥ 4 % of the frame edge. | `FRAME_FADE 0.08`, `FRAME_FADE_ROUGH 0.25`, `FRAME_CUT 0.04` |
| 12 | **Resize** | Longest side 1200 px, area interpolation (box filter). | `OUT_SIDE 1200` |
| 13 | **Sharpen** | Unsharp masking on the CIELAB L channel only (no colour fringes): crisper lines and print dots. | `SHARPEN 0.7`, sigma 1.5 px |
| 14 | **Bleed** (off) | Soften the watercolour's edges without touching the lines: the pencil lines are found with a morphological black-hat transform (after a Gaussian blur hides the halftone dots) and removed by inpainting (Telea), the paint layer gets a Gaussian blur across its edges limited to darkening (a min, so colour only spreads outward), and the lines go back on top as a multiplicative layer, unchanged. Implemented, not switched on (undecided). | `BLEED 0`, `BLEED_MODE "outward"` |

Per-picture exceptions, in `projects/小王子/hires.py`: `CROP` (xwz17: only what the scan shows), `ERASE` (xwz42:
the site picture's French caption is blanked before use, so the scan's version loses it too), `SKIP` (xwz00, the
cover).

### Cut-out: telling the drawing apart from the page

This took the most work. What was learned:

1. **Trace the drawing closely.** The first version kept every scan pixel within 3 % (about 70 scan px) of the
   site drawing. Text printed right next to a drawing survived as faint patches (xwz15, around the stars). The
   site drawing is aligned to within about one site pixel, so its **silhouette** (holes filled, small gaps
   closed) plus **1.2 %** is enough, and much tighter.
2. **Never let the cut-out decide against the drawing itself.** GrabCut (graph-cut segmentation with Gaussian
   mixture colour models, run on a trimap: sure drawing / uncertain band / sure page) was tried: it dropped outer pencil lines and pale washes (xwz23's planet rim, small flowers),
   which made pictures look less sharp. The silhouette already contains every line, so it is the safer guide.
   `OBJECT_MASK = "grabcut"` still exists; don't use it.
3. **The site picture is a stand-in, not a layer.** Its JPEG has a tinted halo (lavender, pale blue) around
   drawings. Blending it in along every edge of the scan page put lavender blotches above xwz15's hair and around
   its scarf. It is now used only where the drawing really continues past the page edge, and the result is cut
   out again afterwards (steps 9–10). Also: the site print and the French print differ slightly (xwz15's scarf
   is bigger in the site version), so a few site pixels past the page edge are not "missing drawing".
4. **Trace a problem through the stages before fixing it.** Both blotch problems looked like cut-out errors and
   were caused by the fill blend. `epub_builder.images.hires.debug` holds the intermediate images of the last
   `extract()` call (`before_erase`, `erase_weight`, `valid`, `site`, `silhouette`, `processed`, `fill`,
   `fill_weight`, `blended`), for exactly this.

### Tried and not used

| What | Why not |
|---|---|
| Real-ESRGAN (GAN super-resolution) upscaling of the site pictures for the fill | Too crisp, looked "modern" next to the scan. Code in `epub_builder/images/upscale.py`, binary in `vendor/` (git-ignored); nothing calls it. |
| Colour transfer from the site to the scan (`match_colours=True`, per-channel mean/std matching in CIELAB) | Loses the vintage look of the print, which is wanted. |
| Sharpening only the fill (`FILL_SHARPEN`) | Too crisp; whole-picture sharpening at 0.7 is what was liked. |
| GrabCut cut-out | Cut into the drawings (see above). |
| Softening paint edges "both ways" | Lightens and washes out the colour. Outward bleed is implemented but undecided. |
| Fill corrections `tones` (histogram matching), `continue` (carry the scan's edge colours outward), `texture` (copy the scan's high-pass grain, mirrored, into the fill) | Written, off. `continue` (carry the scan's edge colours outward) is the next thing to try for fills that don't match (xwz32: grey vs lavender wall). |

### Site pictures

Code: `improve_lowres` in `epub_builder/images/lowres.py`.

The 27 pictures with no scan are improved before they are cut out:

| # | Step | What it does | Key settings |
|---|---|---|---|
| 1 | **JPEG clean-up** | Non-local means denoising (`cv2.fastNlMeansDenoisingColored`): smooths the 8×8 block noise and the ringing around lines without blurring them. | `DENOISE 4` |
| 2 | **Enlarge** | Lanczos interpolation, 3× (about the 1200 px of the scan pictures). | `SCALE 3` |
| 3 | **Paper clean-up** | White-patch white balance on the paper colour (95th percentile) with a 96 % white point, then pale, nearly colourless pixels (the JPEG's tinted halo) fade to white. | `HALO_LIGHT 0.88`, `HALO_CHROMA 10` |
| 4 | **Sharpen** | Unsharp masking on CIELAB L, as the scan pictures. | `SHARPEN 0.7` |

Sharpening alone (without step 1) sharpens the JPEG grain too. Step 3 also lightens very pale pencil shading
(xwz05's wool) and pale strokes; accepted for now.

### Cut-outs for the book

Code: `cut_images.py`, using `cut_white_background` in `epub_builder/images/cutout.py`.

The book is read on a **white page**. Every picture (from `out/hires/` when there, else the improved site
picture) has the paper around the drawing made transparent: paper connected to the image border goes
(connected-component labeling), outline gaps under 7 px are closed first (morphological closing), soft edges are
un-mixed from white (colour decontamination, i.e. un-premultiplying against white), and the margins are trimmed.
PNGs in `out/cutouts/`.

**White inside the drawings stays** (`ENCLOSED = False`), including paper that is enclosed by outlines (between
xwz38's body and hill, xwz20's legs and watering can). Telling enclosed paper from white parts of the drawing (a
shirt, the sheep's wool) can't be done by colour, so it would be inconsistent; on a white page it doesn't show.
GrabCut doesn't help here either: it decides by colour too. The earlier plan of a cream page with
`mix-blend-mode: multiply` is dropped.

### Picture sizes on the page

Code: `sizes.tsv`, `picture_html` in `build.py`, `get_image_html` in `epub_builder/images/html.py`, CSS in
`epub_builder/assets/images_vertical.css` (vertical text) and `images.css` (horizontal text, and the page-size
variables).

**Storybook layout** (vertical text, the default): a picture starts a page and sits across its bottom, as wide as
the page; the text columns fill the space above it. How much of the page's height it takes depends on its size
class:

| Class | Pictures | Share of the page's height |
|---|---|---|
| tiny | 4: the lambs and the box (05 06 07 08) | 20 % |
| small | 6: 01 02 03 19 20 38 | 30 % |
| medium | 16 | 45 % |
| large | 15 | 65 % |
| huge | 5: 10 14 16 23 26 | 80 % |

The classes are chosen by hand in `sizes.tsv` (picture \t tiny | small | medium | large | huge). It was first filled from the
site's layout (the share of a 350 × 500 px page each picture takes there: small under 25 %, large over 55 %;
`size_class` in `epub_builder/images/html.py`), which didn't match how important the pictures are (the baobabs,
xwz14, came out medium). `python sizes_review.py` → `out/sizes.html` shows every picture under its class, drawn at
that class's share of a page.

In horizontal text (`--no-vertical`) a picture is a block between paragraphs instead, at most 25 / 35 / 60 / 100 / 100 % of
the page's height and 35 / 50 / 75 / 100 / 100 % of its width by class.

Why it is built this way:

- **Page size from readest, not `vh`.** readest's paginator sets the page's content box on `<html>` as
  `--available-width` / `--available-height`, in scrolled and paginated mode, and recomputes it on every layout
  (screen, orientation, font size). In vertical paginated mode it stretches the iframe to the whole chapter, so
  `1vh` is a hundredth of the chapter: the first version's `height: 33vh` box was therefore huge, the likely
  reason text ran over pictures. `vh` / `vw` are only a fallback for other readers.
- **Float to the bottom, break in the flow.** The picture is two boxes: `div.picture`, in the text flow, carries
  `break-before: page` (browsers ignore page breaks on floats, so a floated picture would sit wherever the text
  before it ends and be cut over two pages), and its `.frame` floats to `inline-end`, the bottom of the page in
  vertical text. The frame's width takes off the page margins that `--available-width` still includes.
- **Text over pictures (paginated mode), found 2026-11-19.** Cause: the frame was much narrower than the page
  (103 px of a 247 px page). A float only keeps text out of the lines it crosses, so the text columns beside a
  narrow frame ran past the picture, and the picture drew over them. The frame had been made narrower by
  subtracting the page margins (`--page-margin-left/right`) from `--available-width`, which already excludes them.
  Fixed: the frame is `--available-width` minus body's side padding (3em). Found by running foliate-js's own
  `reader.html` (the paginator readest uses) in headless Chrome and WebKit with Playwright, measuring the frame
  and image boxes inside the book's iframe. Also kept as a guard: `min-width` equal to the width, because readest
  injects `div:has(> img) { max-width: 100% !important }`, which matches the frame.
  Checked in paginated mode only; **scrolled mode may still show it** (readest sizes the page and the iframe
  differently there, see `scrolled()` in foliate-js's `paginator.js`).
- **Same space around every picture** (2026-11-19). The cut-outs are trimmed to within 2 px of the drawing, so the
  uneven space came from the layout: each class had a fixed-height frame with the picture centred in it, and a wide
  picture (limited by the width) left empty frame above it (26 to 124 px of gap on a 360 × 640 page). Now the frame
  shrinks to the picture (`min(share of the page, picture width ÷ aspect)`; `--aspect` sits on `div.picture`), so
  the gap to the text above is always 1.5em; and the frame keeps the full width (no text beside it) with 1.5em of
  padding at the picture's left and right (`--side`).
- **Text wraps beside narrow pictures.** A tall, narrow picture (xwz18, the lambs) sits at the page's right edge
  with the text columns running down beside it. Decided at build time (`wraps` in `images/html.py`, class `wrap`)
  on a 360 × 640 px reference page: wrap when the picture leaves at least 4em (two text columns) free. One short
  column beside a picture looked cramped. On a much wider screen more pictures would have room but stay full width.
- **Huge was first 100 %** (the picture alone on its page); it didn't look as hoped and is now 80 %.
- **Wide pictures** (the hat, 4:1) are limited through their height (frame width ÷ aspect ratio), because readest
  replaces `max-width` with the page width in vertical text.
- readest keeps a book's `max-height` in vertical text but overwrites `max-width` with the page width (the other
  way round in horizontal text), which is why the horizontal layout writes each limit as both, converted with the
  picture's aspect ratio (`--aspect`, set on the `<img>`).
- Others' practice: viewport-unit `max-height` with `max-width: 100%` (Standard Ebooks, MobileRead); calibre's
  paged mode clamps images per writing mode. None of them deal with readest's stretched iframe.

Not tested on the phone yet: check scrolled and paginated mode.

## Known issues (version 1)

- xwz42: faint French text from the other side of the page still shows on the lower half of the wall (it sits on
  a pale grey wash, so the show-through step leaves it).
- xwz32: the filled right strip doesn't match the scan's colours and is streaky (border fit, CIE76 ΔE of local means in the seam band: 21 → 11; target
  < 3).
- The epub in `books/` was built before the cut-out changes of 2026-11-19 (outline cut-outs on white); rebuild
  when the pictures are approved.
- The epub is about 14 MB because of the 1200 px PNG cut-outs; ~800 px would shrink it.
