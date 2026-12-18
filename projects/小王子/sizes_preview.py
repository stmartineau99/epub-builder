"""All 小王子 pictures on phone-sized pages with the book's vertical CSS, grouped by their class in sizes.tsv.
Run from projects/小王子: python <this> OUT.html"""
import base64
import re
import sys

import cv2

sys.path.insert(0, ".")
from build import OUT, load_sizes, parse_book  # noqa: E402

SHARE = {"tiny": 0.2, "small": 0.3, "medium": 0.45, "large": 0.65, "huge": 0.8}

sizes = load_sizes()
_, chapters = parse_book()
where = {p["image"]: n for n, ps in chapters for p in ps if isinstance(p, dict)}

# the text that follows each picture in the built book (zhuyin included)
md = (OUT / "book.md").read_text().split("\n\n")
after = {}
for i, block in enumerate(md):
    m = re.search(r'cutouts/(xwz\d+)\.png', block)
    if m:
        paras = []
        for b in md[i + 1:]:
            if b.startswith("#") or 'class="picture' in b or len(paras) == 6:
                break
            if b.strip():
                paras.append(f"<p>{b.strip()}</p>")
        after[m.group(1)] = "".join(paras)


def image(name):
    im = cv2.imread(str(OUT / "cutouts" / f"{name}.png"), cv2.IMREAD_UNCHANGED)
    h, w = im.shape[:2]
    s = 520 / max(h, w)
    if s < 1:
        im = cv2.resize(im, (round(w * s), round(h * s)), interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".webp", im, [cv2.IMWRITE_WEBP_QUALITY, 82])
    return base64.b64encode(buf).decode(), w / h


EM, PAGE_W, PAGE_H = 17, 360, 640


def wraps(size, aspect):
    """Text wraps beside the picture when it leaves at least two text columns (4em) free on a 360 × 640 page."""
    img_w = PAGE_W - 6 * EM
    h = min((PAGE_H - 4 * EM) * SHARE[size], img_w / aspect)
    return (PAGE_W - 3 * EM) - (h * aspect + 3 * EM) >= 4 * EM


sections = []
PADS = ["0em", "1em", "1.5em", "2em"]
data, aspect = image("xwz13")
cmp = "".join(
    f'<figure class="sample"><div class="phone"><div class="page"><div class="flow"><div class="picture size-medium" style="--aspect: {aspect:.3f}; --side: {g}"><div class="frame">'
    f'<img alt="xwz13" src="data:image/webp;base64,{data}"></div></div>{after["xwz13"]}</div></div></div>'
    f'<figcaption><b>side padding {g}</b> · {float(g[:-2]) * 17:.0f} px each side</figcaption></figure>' for g in PADS)
sections.append('<section><h2>Space at the picture\'s sides</h2><p class="note">xwz13 (medium) with four side paddings, so the picture is narrower than the text block. '
                'Everything below uses 1.5em. The gap above every picture is 1.5em.</p><div class="grid">' + cmp + '</div></section>')
for size, share in SHARE.items():
    names = sorted(n for n, s in sizes.items() if s == size)
    figs = []
    for n in names:
        data, aspect = image(n)
        figs.append(
            f'<figure class="sample"><div class="phone"><div class="page"><div class="flow"><div class="picture size-{size}{" wrap" if wraps(size, aspect) else ""}" style="--aspect: {aspect:.3f}"><div class="frame">'
            f'<img alt="{n}" src="data:image/webp;base64,{data}"></div></div>{after.get(n, "")}</div></div></div>'
            f'<figcaption><span class="tag tag-{size}">{size}</span> <b>{n}</b> · chapter {where.get(n, "?")}{" · text wraps beside it" if wraps(size, aspect) else ""}</figcaption></figure>')
    sections.append(
        f'<section><h2><span class="tag tag-{size}">{size}</span> {share:.0%} of the page height · {len(names)} pictures</h2>'
        f'<p class="note">{", ".join(names)}</p><div class="grid">{"".join(figs)}</div></section>')

page = """<title>小王子 Picture Sizes</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style>
/* layout: one section per size class, each a wrapping row of phone-sized book pages */
:root {
  --bg: #f3f4f6; --fg: #1d2330; --muted: #5d6573; --line: #d5d9e0; --phone: #2a2f3a;
  --tiny: #3f6f8f; --small: #4f7d5c; --medium: #b07a2a; --large: #a4473b; --huge: #6a3f8f;
  --ui: "Inter", system-ui, sans-serif;
  --book: "Songti TC", "Noto Serif TC", "PMingLiU", serif;
  --page-bg: #fff; --page-fg: #111;  /* the book is read on a white page in every theme */
}
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --bg: #16191f; --fg: #e6e8ec; --muted: #9aa1ad; --line: #2c313b; --phone: #3a404c; color-scheme: dark } }
:root[data-theme="dark"] { --bg: #16191f; --fg: #e6e8ec; --muted: #9aa1ad; --line: #2c313b; --phone: #3a404c; color-scheme: dark }
body { background: var(--bg); color: var(--fg); font-family: var(--ui); font-size: 15px;
  padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); padding-block: 24px 48px; }
header { max-width: 70ch; display: grid; gap: 8px; margin-bottom: 12px; }
h1 { font-size: 24px; margin: 0; text-wrap: balance; }
header p, .note { margin: 0; color: var(--muted); line-height: 1.55; }
section { display: grid; gap: 10px; padding-block: 28px 8px; border-top: 1px solid var(--line); margin-top: 20px; }
h2 { font-size: 18px; margin: 0; display: flex; gap: 10px; align-items: center; flex-wrap: wrap; }
.grid { display: flex; flex-wrap: wrap; gap: 28px 24px; margin-top: 8px; }
.sample { margin: 0; display: grid; gap: 8px; width: 360px; max-width: 100%; }
.phone { width: 360px; max-width: 100%; height: 640px; border: 10px solid var(--phone); border-radius: 28px; overflow: hidden; background: var(--page-bg); box-sizing: content-box; }
figcaption { font-size: 14px; color: var(--muted); }
figcaption b { color: var(--fg); }
.tag { display: inline-block; font-size: 12px; font-weight: 600; letter-spacing: .04em; text-transform: uppercase; color: #fff; padding: 2px 8px; border-radius: 4px; }
.tag-tiny { background: var(--tiny); } .tag-small { background: var(--small); } .tag-medium { background: var(--medium); }
.tag-large { background: var(--large); } .tag-huge { background: var(--huge); }

/* the book page: vertical.css (body) + images_vertical.css, with readest's page size as it would set it */
.page {
  --available-width: 360; --available-height: 640;
  --page-w: calc(var(--available-width) * 1px); --page-h: calc(var(--available-height) * 1px);
  writing-mode: vertical-rl; -webkit-writing-mode: vertical-rl;
  box-sizing: border-box; width: 360px; height: 640px; overflow: hidden;
  padding: 2em 1.5em; line-height: 2; font-family: var(--book); font-size: 17px; color: var(--page-fg); background: var(--page-bg);
}
/* the text area: what doesn't fit goes to the next page in the book, so clip it here, not at the page's outer edge */
.page .flow { width: 100%; height: 100%; overflow: hidden; }
.page p { margin: 0; text-indent: 2em; }
.page rt { font-size: 0.35em; text-orientation: upright; text-align: center; }
.page rt::before { content: attr(data-zy); }
.page .tcy { text-combine-upright: all; -webkit-text-combine: horizontal; }
.page div.picture { --share: 0.45; --frame-w: calc(var(--page-w) - 3em); --img-w: calc(var(--frame-w) - 2 * var(--side, 1.5em)); margin: 0; }
.page div.picture.size-tiny { --share: 0.2; }
.page div.picture.size-small { --share: 0.3; }
.page div.picture.size-large { --share: 0.65; }
.page div.picture.size-huge { --share: 0.8; }
.page div.picture > .frame { float: inline-end; width: var(--frame-w); min-width: var(--frame-w);
  /* the box shrinks to the picture (a wide picture is limited by the page width), so the gap to the text is always the margin */
  --frame-h: min(calc((var(--page-h) - 4em) * var(--share)), calc(var(--img-w) / var(--aspect, 1))); height: var(--frame-h); margin-inline-start: 1.5em;
  /* the box keeps the whole width (no text beside it); the picture inside gets space at its sides */
  box-sizing: border-box; padding-left: var(--side, 1.5em); padding-right: var(--side, 1.5em);
  display: flex; align-items: center; justify-content: center; }
/* narrow pictures: the frame is only as wide as the picture plus the gap on its left, at the page's right edge (where reading starts), and text columns run down beside it */
.page div.picture.wrap > .frame { --wrap-w: calc(var(--frame-h) * var(--aspect) + var(--side)); width: var(--wrap-w); min-width: var(--wrap-w); padding-right: 0; justify-content: flex-end; }
.page div.picture img { max-width: 100%; max-height: min(100%, calc(var(--img-w) / var(--aspect, 1))); }
</style>
<header>
  <h1>小王子 picture sizes</h1>
  <p>Every picture from sizes.tsv as the book will show it: on a 360 × 640 px phone page in the vertical layout, the picture across the bottom and the text that follows it in the book filling the space above. Tiny takes 20 % of the page height, small 30 %, medium 45 %, large 65 %. Huge takes 80 %. Wide pictures stop at the page width, so they can look smaller than their class; their box shrinks with them, so the gap between text and picture is the same (1.5em) on every page. Each picture also keeps 1.5em of space at its left and right, inside the text block. Where a picture leaves room for at least two text columns, it sits at the page's right edge and the text wraps down beside it.</p>
</header>
""" + "".join(sections)

open(sys.argv[1], "w").write(page)
print(len(page) / 1e6, "MB")
