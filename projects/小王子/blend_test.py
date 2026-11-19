"""小王子: out/blend_test.html — each scanned drawing on a cream page with mix-blend-mode: multiply (white paper
takes the page colour, no cutout), in three labelled columns: the site's version, the raw archive.org scan, and
the fixed scan (whitened, other-side ink and stray text removed, edges faded)."""
import base64
import json
from pathlib import Path

import cv2
import numpy as np

from epub_builder.images.hires import extract

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
CREAM = "#f6efe1"


def data_url(img):
    return "data:image/jpeg;base64," + base64.b64encode(cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 88])[1]).decode()


def main():
    from hires import CROP, site_image
    rows = []
    for name, m in json.loads((OUT / "hires_matches.json").read_text()).items():
        low = site_image(name)
        scan, h = OUT / "archive" / "fr" / m["scan"], np.array(m["affine"])
        fixed = extract(low, scan, h, fill=name not in CROP, match_colours=False)
        page = cv2.imread(str(scan))
        lh, lw = low.shape[:2]
        c = cv2.transform(np.float32([[[0, 0], [lw, 0], [0, lh], [lw, lh]]]), h)[0]
        x0, y0 = np.maximum(c.min(0).astype(int), 0)
        x1, y1 = c.max(0).astype(int)
        raw = page[y0:y1, x0:x1]
        s = min(1200 / max(raw.shape[:2]), 1)
        raw = cv2.resize(raw, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        cells = [(low, "1 · xiaowangzi.org"), (raw, "2 · archive.org scan, raw"), (fixed[0], "3 · fixed scan")]
        rows.append(f"<h2>{name}</h2><div class=row>" + "".join(
            f"<figure><img src='{data_url(img)}'><figcaption>{label}</figcaption></figure>" for img, label in cells)
            + "</div>")
    html = ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'><title>Blend test"
            f"</title><style>body{{font:14px system-ui;margin:16px;background:{CREAM};color:#555}}h2{{font-size:14px;"
            "margin:24px 0 6px}.row{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}figure{margin:0}"
            "img{width:100%;display:block;mix-blend-mode:multiply}figcaption{font-size:12px;padding:4px 0}</style>"
            "<p>Columns: 1 · xiaowangzi.org &nbsp; 2 · archive.org scan, raw &nbsp; 3 · fixed scan. All drawn with "
            "<code>mix-blend-mode: multiply</code> on the cream page, no cutout.</p>" + "".join(rows))
    (OUT / "blend_test.html").write_text(html)
    print(OUT / "blend_test.html")


if __name__ == "__main__":
    main()
