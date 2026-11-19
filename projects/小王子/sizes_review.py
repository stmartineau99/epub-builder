"""小王子: out/sizes.html — every picture under its size class from sizes.tsv, drawn at that class's share of a
phone page's height, with its chapter, so the classes can be checked and moved."""
import base64
import sys

from build import OUT, load_sizes, parse_book

from epub_builder.images.html import SHARES as SHARE  # as images_vertical.css
PAGE_H = 640  # px, a phone page's text height, for drawing the shares
FRAME_W = 290  # px, the picture frame's width on that page (page width − 3em): wide pictures stop here


def main():
    sizes = load_sizes()
    _, chapters = parse_book()
    where = {p["image"]: n for n, ps in chapters for p in ps if isinstance(p, dict)}
    groups = []
    for size in SHARE:
        cells = []
        for name in sorted(n for n, s in sizes.items() if s == size):
            data = base64.b64encode((OUT / "cutouts" / f"{name}.png").read_bytes()).decode()
            cells.append(f"<figure><img style='max-height:{SHARE[size] * PAGE_H:.0f}px' src='data:image/png;base64,{data}'>"
                         f"<figcaption><b>{name}</b> · chapter {where.get(name, '?')}</figcaption></figure>")
        groups.append(f"<h2>{size} · {SHARE[size]:.0%} of the page's height · {len(cells)} pictures</h2>"
                      f"<div class=row>{''.join(cells)}</div>")
    html = ("<!doctype html><meta charset=utf-8><title>Picture sizes</title><style>body{font:16px system-ui;margin:16px;"
            "background:#fff;color:#333}.row{display:flex;flex-wrap:wrap;gap:24px;align-items:flex-end}figure{margin:0}"
            "img{display:block;max-width:" f"{FRAME_W}px}}" "figcaption{font-size:14px;padding:4px 0}h2{font-size:17px;margin:32px 0 10px}"
            "</style><h1 style='font-size:19px'>Picture sizes (sizes.tsv)</h1><p>Each picture drawn at its class's share "
            f"of a {PAGE_H} px page height and at most {FRAME_W} px wide (the page's width), as in the book. To move one, change its line in "
            "<code>projects/小王子/sizes.tsv</code> (or tell me).</p>" + "".join(groups))
    (OUT / "sizes.html").write_text(html)
    print(OUT / "sizes.html")


if __name__ == "__main__":
    sys.argv = sys.argv[:1]
    main()
