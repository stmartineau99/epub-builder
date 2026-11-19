"""小王子: cut the site's pictures out of their white background → out/cutouts/*.png, plus a contact sheet
out/cutouts_preview.html showing each cutout on a light and a dark page."""
import argparse
import base64
from pathlib import Path

import cv2

from epub_builder.images.cutout import cut_white_background, trim
from epub_builder.images.lowres import improve_lowres

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
ENCLOSED = False  # True also removes white inside the drawings; outline only looks better in light mode


def cut_all(names=None, force=False, enclosed=ENCLOSED):
    """Cut out each picture (default: all), from out/hires/ when hires.py found it, else from the site;
    skip existing cutouts unless force."""
    cut_dir = OUT / "cutouts"
    cut_dir.mkdir(parents=True, exist_ok=True)
    for site in sorted((OUT / "raw" / "images").glob("*.jpg")):
        target = cut_dir / f"{site.stem}.png"
        if (names is None or site.stem in names) and (force or not target.exists()):
            hires = OUT / "hires" / site.name  # from hires.py, when the scan has this drawing
            from hires import site_image
            # the scan's version, else the site's, improved (JPEG clean-up, 3× enlargement, white paper, sharpening)
            image = cv2.imread(str(hires)) if hires.exists() else improve_lowres(site_image(site.stem))
            scale = max(image.shape[:2]) / max(cv2.imread(str(site)).shape[:2])  # cutout sizes are tuned for the site's
            cv2.imwrite(str(target), trim(cut_white_background(image, enclosed=enclosed, scale=scale)))
    return cut_dir


def write_preview(cut_dir):
    cells = []
    for png in sorted(cut_dir.glob("*.png")):
        data = base64.b64encode(png.read_bytes()).decode()
        orig = base64.b64encode((OUT / "raw" / "images" / f"{png.stem}.jpg").read_bytes()).decode()
        cells.append(f'<figure><figcaption>{png.stem}</figcaption><div class="row">'
                     f'<img src="data:image/jpeg;base64,{orig}">'
                     f'<div class="light"><img src="data:image/png;base64,{data}"></div>'
                     f'<div class="dark"><img src="data:image/png;base64,{data}"></div></div></figure>')
    html = ("<!doctype html><meta charset=utf-8><title>Cutouts</title><style>"
            "body{font:14px system-ui;margin:16px;background:#888}figure{margin:0 0 24px}"
            ".row{display:flex;gap:8px;flex-wrap:wrap}.row>*{max-width:350px}.light{background:#f4ecd8}"
            ".dark{background:#1c1c1e}img{display:block;max-width:100%}</style>"
            "<p>original · cutout on sepia · cutout on dark</p>" + "".join(cells))
    path = OUT / "cutouts_preview.html"
    path.write_text(html)
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="*", help="image names, e.g. xwz04 (default: all)")
    parser.add_argument("--force", action="store_true", help="redo existing cutouts")
    parser.add_argument("--enclosed", action=argparse.BooleanOptionalAction, default=ENCLOSED,
                        help="also remove white inside the drawings")
    args = parser.parse_args()
    cut_dir = cut_all(args.names or None, args.force, args.enclosed)
    print(f"{len(list(cut_dir.glob('*.png')))} cutouts -> {cut_dir}\npreview -> {write_preview(cut_dir)}")


if __name__ == "__main__":
    main()
