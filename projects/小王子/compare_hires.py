"""小王子: out/hires_compare.html, one row per drawing found in the scan: the site's picture, the raw scan crop,
and the cutout used in the book, all on white."""
import base64
import json
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"


def data_url(img, ext=".jpg"):
    return f"data:image/{'png' if ext == '.png' else 'jpeg'};base64," + base64.b64encode(
        cv2.imencode(ext, img, [cv2.IMWRITE_JPEG_QUALITY, 85] if ext == ".jpg" else [])[1]).decode()


def main():
    rows = []
    for name, m in json.loads((OUT / "hires_matches.json").read_text()).items():
        site = cv2.imread(str(OUT / "raw" / "images" / f"{name}.jpg"))
        scan = cv2.imread(str(OUT / "archive" / "fr" / m["scan"]))
        h, w = site.shape[:2]
        c = cv2.transform(np.float32([[[0, 0], [w, 0], [0, h], [w, h]]]), np.array(m["affine"]))[0]
        x0, y0 = np.maximum(c.min(0).astype(int), 0)
        x1, y1 = c.max(0).astype(int)
        raw = scan[y0:y1, x0:x1]
        s = 1200 / max(raw.shape[:2])
        raw = cv2.resize(raw, None, fx=min(s, 1), fy=min(s, 1), interpolation=cv2.INTER_AREA)
        cut = cv2.imread(str(OUT / "cutouts" / f"{name}.png"), cv2.IMREAD_UNCHANGED)
        rows.append(f"<h2>{name}</h2><div class=row><figure><img src='{data_url(site)}'><figcaption>xiaowangzi.org "
                    f"{w}×{h}</figcaption></figure><figure><img src='{data_url(raw)}'><figcaption>archive.org scan"
                    f"</figcaption></figure><figure class=page><img src='{data_url(cut, '.png')}'><figcaption>fixed, "
                    f"in the book {cut.shape[1]}×{cut.shape[0]}</figcaption></figure></div>")
    html = ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'><title>Hi-res "
            "comparison</title><style>body{font:14px system-ui;margin:16px;background:#ddd}h2{font-size:14px;"
            "margin:20px 0 6px}.row{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}figure{margin:0;"
            "background:#fff}img{width:100%;display:block}figcaption{font-size:12px;"
            "color:#555;padding:4px}</style>" + "".join(rows))
    path = OUT / "hires_compare.html"
    path.write_text(html)
    print(path)


if __name__ == "__main__":
    main()
