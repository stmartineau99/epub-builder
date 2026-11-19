"""小王子: replace the site's small pictures with the same drawings from a high-resolution French scan on
archive.org, where it has them (the full-page ones) → out/hires/xwzNN.jpg. cut_images.py prefers these.
Parts the scan's page edge cuts off are filled from the site version; pictures the scan doesn't have, or lacks
more than 30% of, keep the site version."""
import json
import urllib.request
import zipfile
from pathlib import Path

import cv2

from epub_builder.images.hires import extract, index_scans, match

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
SCAN_URL = "https://archive.org/download/saintexuperylepetitprince/Saint-Exupery%20-%20Le%20Petit%20Prince.epub"
ARCHIVE = OUT / "archive"
SKIP = {"xwz00"}  # the cover art, made by cover.py
CROP = {"xwz17"}  # use only what the scan shows (no fill from the site), the user's choice
# (x0, y0, x1, y1) in the site image, blanked before use: text that isn't part of the drawing
ERASE = {"xwz42": (0, 314, None, None)}  # French caption «Maintenant, va-t'en, dit-il… Je veux redescendre!»


def site_image(name):
    """The site's picture with ERASE applied; the scan's version then loses the same parts."""
    image = cv2.imread(str(OUT / "raw" / "images" / f"{name}.jpg"))
    for x0, y0, x1, y1 in [ERASE[name]] if name in ERASE else []:
        image[y0:y1, x0:x1] = 255
    return image


def get_scans():
    epub = ARCHIVE / "lpp_fr.epub"
    if not epub.exists():
        ARCHIVE.mkdir(parents=True, exist_ok=True)
        epub.write_bytes(urllib.request.urlopen(SCAN_URL, timeout=120).read())
    pages = ARCHIVE / "fr"
    if not pages.exists():
        pages.mkdir()
        with zipfile.ZipFile(epub) as zf:
            for name in zf.namelist():
                if name.startswith("EPUB/image_") and name.endswith(".jpeg"):
                    (pages / Path(name).name).write_bytes(zf.read(name))
    return sorted(pages.glob("*.jpeg"))


def main():
    index = index_scans(get_scans())
    hires = OUT / "hires"
    hires.mkdir(exist_ok=True)
    report, matches = {}, {}
    for source in sorted((OUT / "raw" / "images").glob("*.jpg")):
        if source.stem in SKIP:
            continue
        low = site_image(source.stem)
        found = match(low, index)
        result = extract(low, *found[:2], fill=source.stem not in CROP) if found else None
        target = hires / f"{source.stem}.jpg"
        if result is None:
            target.unlink(missing_ok=True)
            report[source.stem] = "in scan but cut off or laid out differently" if found else "not in scan"
        else:
            image, missing = result
            matches[source.stem] = {"scan": found[0].name, "affine": found[1].tolist()}
            cv2.imwrite(str(target), image, [cv2.IMWRITE_JPEG_QUALITY, 92])
            report[source.stem] = (f"{found[0].name}, {found[2]} inliers, {image.shape[1]}x{image.shape[0]}, "
                                   f"{missing:.0%} filled from the site")
    (OUT / "hires.json").write_text(json.dumps(report, indent=1, ensure_ascii=False))
    (OUT / "hires_matches.json").write_text(json.dumps(matches, indent=1))
    for name, status in report.items():
        print(name, status)


if __name__ == "__main__":
    main()
