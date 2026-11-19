"""Crop the illustrations from each page: the ink left after erasing all OCR'd text, zhuyin and brackets."""
import argparse
import json
import re
import zipfile
from pathlib import Path

import cv2
import numpy as np

from ..ocr.pages import get_column_width, get_page_images, get_segments, parse_page_range

INK = 200  # grey level below which a pixel is ink
ERASE_MARGIN = 0.3  # growth of each erased OCR box, in column widths
CLOSE_KERNEL = 1.0  # gap closing that joins a drawing's strokes, in column widths
MIN_SIZE = 3.0  # minimum figure width and height, in column widths
CROP_MARGIN = 0.5  # margin around the crop, in column widths
MAX_SIDE = 1200  # px
JPEG_QUALITY = 85


def find_figures(gray, raw, col_width):
    """Return [(x0, y0, x1, y1)] of the ink regions that are not text."""
    ink = (gray < INK).astype(np.uint8)
    pad = int(ERASE_MARGIN * col_width)
    for x0, y0, x1, y1 in np.asarray(raw["boxes"], dtype=int).reshape(-1, 4):
        ink[max(y0 - pad, 0):y1 + pad, max(x0 - pad, 0):x1 + pad] = 0
    for x, y, _, _ in raw.get("brackets", []):
        ink[int(y - col_width):int(y + col_width), int(x - col_width):int(x + col_width)] = 0

    k = max(int(CLOSE_KERNEL * col_width), 1)
    closed = cv2.morphologyEx(ink, cv2.MORPH_CLOSE, np.ones((k, k), np.uint8))
    n, _, stats, _ = cv2.connectedComponentsWithStats(closed)
    min_size = MIN_SIZE * col_width
    return [(x, y, x + w, y + h) for x, y, w, h, _ in stats[1:] if w >= min_size and h >= min_size]


def get_position(box, segments_boxes):
    """Return the index of the page segment the figure follows (-1 = before all text), in reading order."""
    x0, y0, x1, y1 = box
    # columns read right to left, top to bottom: the figure follows the last column right of it or above it
    before = [i for i, b in enumerate(segments_boxes) if (b[0] + b[2]) / 2 > x1 or (b[1] + b[3]) / 2 <= y0]
    return max(before, default=-1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("epub", type=Path)
    parser.add_argument("--out", type=Path, required=True, help="the project's out/ folder")
    parser.add_argument("--pages", type=parse_page_range, help="page number range, e.g. 8-20")
    args = parser.parse_args()

    fig_dir = args.out / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    raws = {p.stem: json.loads(p.read_text()) for p in (args.out / "raw").glob("p-*.json")}
    book_width = float(np.median([w for w in map(get_column_width, raws.values()) if w]))

    figures = []
    with zipfile.ZipFile(args.epub) as zf:
        for page_id, _, image_path in get_page_images(zf):
            number = re.search(r"\d+$", page_id)
            if args.pages is not None and (number is None or int(number.group()) not in args.pages):
                continue
            raw = raws.get(page_id)
            if raw is None:
                continue
            col_width = get_column_width(raw) or book_width
            gray = cv2.imdecode(np.frombuffer(zf.read(image_path), np.uint8), cv2.IMREAD_GRAYSCALE)
            column_boxes = [s["box"] for s in get_segments(raw)]
            for k, box in enumerate(find_figures(gray, raw, col_width)):
                m = int(CROP_MARGIN * col_width)
                x0, y0 = max(box[0] - m, 0), max(box[1] - m, 0)
                x1, y1 = min(box[2] + m, gray.shape[1]), min(box[3] + m, gray.shape[0])
                crop = gray[y0:y1, x0:x1]
                scale = min(1.0, MAX_SIDE / max(crop.shape))
                if scale < 1:
                    crop = cv2.resize(crop, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
                name = f"{page_id}_{k}.jpg"
                cv2.imwrite(str(fig_dir / name), crop, [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY])
                figures.append({"page": page_id, "file": f"figures/{name}", "box": [int(x0), int(y0), int(x1), int(y1)],
                                "after_segment": int(get_position(box, column_boxes)),
                                "width_em": round((x1 - x0) / col_width, 1)})

    (args.out / "figures.json").write_text(json.dumps(figures, indent=1))
    size = sum((args.out / f["file"]).stat().st_size for f in figures)
    print(f"{len(figures)} figures, {size / 1e6:.1f} MB -> {fig_dir}")


if __name__ == "__main__":
    main()
