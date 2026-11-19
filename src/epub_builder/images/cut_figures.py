"""Cut each figure from extract_figures.py out along the drawing's outline: transparent PNG, white ink whose alpha is
the ink darkness, so text beside the drawing and the paper both drop out. White makes it an SVG mask as is."""
import argparse
import json
import re
import zipfile
from pathlib import Path

import cv2
import numpy as np

from .extract_figures import CLOSE_KERNEL, ERASE_MARGIN, INK, MAX_SIDE
from ..ocr.pages import get_column_width, get_page_images, parse_page_range

PAPER_PERCENTILE = 90  # page grey level taken as blank paper, alpha 0
OUTLINE_MARGIN = 0.15  # growth of the drawing outline, in column widths
TEXT_MARGIN = 0.1  # growth of each OCR box cut out of the outline, in column widths


def get_text_mask(shape, raw, col_width, margin):
    """Return a uint8 mask of the OCR boxes and brackets, each grown by margin column widths."""
    mask = np.zeros(shape, np.uint8)
    pad = int(margin * col_width)
    for x0, y0, x1, y1 in np.asarray(raw["boxes"], dtype=int).reshape(-1, 4):
        mask[max(y0 - pad, 0):y1 + pad, max(x0 - pad, 0):x1 + pad] = 1
    for x, y, _, _ in raw.get("brackets", []):
        mask[int(y - col_width):int(y + col_width), int(x - col_width):int(x + col_width)] = 1
    return mask


def get_outline(gray, raw, col_width, box):
    """Return the filled outline of the drawing inside box: the closed text-free ink component that fills most of it."""
    ink = (gray < INK).astype(np.uint8) * (1 - get_text_mask(gray.shape, raw, col_width, ERASE_MARGIN))
    k = max(int(CLOSE_KERNEL * col_width), 1)
    closed = cv2.morphologyEx(ink, cv2.MORPH_CLOSE, np.ones((k, k), np.uint8))
    _, labels = cv2.connectedComponents(closed)
    x0, y0, x1, y1 = box
    counts = np.bincount(labels[y0:y1, x0:x1].ravel(), minlength=labels.max() + 1)
    counts[0] = 0
    outline = (labels == counts.argmax()).astype(np.uint8)

    # fill holes: everything the border flood fill cannot reach
    flood = np.pad(1 - outline, 1)
    cv2.floodFill(flood, None, (0, 0), 0)
    outline |= flood[1:-1, 1:-1]
    k = max(int(OUTLINE_MARGIN * col_width), 1)
    outline = cv2.dilate(outline, np.ones((k, k), np.uint8))
    return outline * (1 - get_text_mask(gray.shape, raw, col_width, TEXT_MARGIN))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("epub", type=Path)
    parser.add_argument("--out", type=Path, required=True, help="the project's out/ folder")
    parser.add_argument("--pages", type=parse_page_range, help="page number range, e.g. 8-20")
    args = parser.parse_args()

    cut_dir = args.out / "cutouts"
    cut_dir.mkdir(parents=True, exist_ok=True)
    raws = {p.stem: json.loads(p.read_text()) for p in (args.out / "raw").glob("p-*.json")}
    book_width = float(np.median([w for w in map(get_column_width, raws.values()) if w]))
    figures = {}
    for figure in json.loads((args.out / "figures.json").read_text()):
        figures.setdefault(figure["page"], []).append(figure)

    n = 0
    with zipfile.ZipFile(args.epub) as zf:
        for page_id, _, image_path in get_page_images(zf):
            number = re.search(r"\d+$", page_id)
            if args.pages is not None and (number is None or int(number.group()) not in args.pages):
                continue
            if page_id not in figures or page_id not in raws:
                continue
            raw = raws[page_id]
            col_width = get_column_width(raw) or book_width
            gray = cv2.imdecode(np.frombuffer(zf.read(image_path), np.uint8), cv2.IMREAD_GRAYSCALE)
            paper = np.percentile(gray, PAPER_PERCENTILE)
            darkness = np.clip((paper - gray.astype(np.float32)) / paper, 0, 1)
            for figure in figures[page_id]:
                x0, y0, x1, y1 = figure["box"]
                alpha = darkness * get_outline(gray, raw, col_width, figure["box"])
                crop = alpha[y0:y1, x0:x1]
                scale = min(1.0, MAX_SIDE / max(crop.shape))
                if scale < 1:
                    crop = cv2.resize(crop, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
                rgba = np.full(crop.shape + (4,), 255, np.uint8)
                rgba[..., 3] = np.round(crop * 255)
                cv2.imwrite(str(cut_dir / (Path(figure["file"]).stem + ".png")), rgba)
                n += 1
    print(f"{n} cutouts -> {cut_dir}")


if __name__ == "__main__":
    main()
