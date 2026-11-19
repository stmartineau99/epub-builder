"""OCR the page images of a fixed-layout EPUB set in vertical Traditional Chinese with zhuyin."""
import argparse
import json
import posixpath
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import cv2
import numpy as np

HEADER_BAND = 0.10  # fraction of page height holding the running header
ZHUYIN_WIDTH = 0.75  # columns narrower than this x median column width are zhuyin
SHORT_WIDTH = 0.85  # 1-2 character boxes narrower than this x median column width are zhuyin
INDENT = 1.0  # paragraph indent, in column widths
REF_SCORE = 0.9  # confident boxes define the median column width; less confident ones with junk are zhuyin
BRACKET_WIDTH = (0.5, 0.85)  # corner bracket size, in column widths
BRACKET_HEIGHT = (0.15, 0.55)
BRACKET_FILL = 0.4  # max ink fraction of the bracket's bounding box
BRACKET_EDGE = 0.85  # min ink coverage along the bracket's two strokes

NS = {
    "c": "urn:oasis:names:tc:opendocument:xmlns:container",
    "opf": "http://www.idpf.org/2007/opf",
    "svg": "http://www.w3.org/2000/svg",
    "xlink": "http://www.w3.org/1999/xlink",
}
BOPOMOFO = re.compile(r"[㄀-ㄯㆠ-ㆿˊˇˋ˙]")
JUNK = re.compile(r"[぀-ヿA-Za-z×]")  # zhuyin misread as kana/latin
BRACKETS = re.compile(r"[「」『』﹁﹂﹃﹄]")


def get_page_images(zf):
    """Return [(page_id, xhtml_path, image_path)] in spine order."""
    container = ET.fromstring(zf.read("META-INF/container.xml"))
    opf_path = container.find(".//c:rootfile", NS).get("full-path")
    opf = ET.fromstring(zf.read(opf_path))
    opf_dir = posixpath.dirname(opf_path)
    hrefs = {item.get("id"): posixpath.join(opf_dir, item.get("href"))
             for item in opf.iterfind(".//opf:manifest/opf:item", NS)}
    pages = []
    for ref in opf.iterfind(".//opf:spine/opf:itemref", NS):
        xhtml_path = hrefs[ref.get("idref")]
        image = ET.fromstring(zf.read(xhtml_path)).find(".//svg:image", NS)
        if image is None:
            continue
        src = image.get(f"{{{NS['xlink']}}}href")
        image_path = posixpath.normpath(posixpath.join(posixpath.dirname(xhtml_path), src))
        pages.append((ref.get("idref"), xhtml_path, image_path))
    return pages


def run_ocr(ocr, image_bytes):
    """Return the raw detections of one page image."""
    img = cv2.imdecode(np.frombuffer(image_bytes, np.uint8), cv2.IMREAD_COLOR)
    res = ocr.predict(img)[0]
    return {
        "height": img.shape[0],
        "texts": list(res["rec_texts"]),
        "scores": np.asarray(res["rec_scores"]).tolist(),
        "boxes": np.asarray(res["rec_boxes"]).reshape(-1, 4).tolist(),
    }


def get_column_width(raw):
    """Return the median width of confident vertical boxes, or None if the page has none."""
    boxes = np.asarray(raw["boxes"], dtype=float).reshape(-1, 4)
    w = boxes[:, 2] - boxes[:, 0]
    ref = (boxes[:, 3] - boxes[:, 1] > w) & (np.asarray(raw["scores"]) >= REF_SCORE)
    return float(np.median(w[ref])) if ref.any() else None


def find_brackets(gray, col_width):
    """Return [x_centre, y_centre, top, char] for each vertical corner bracket: an L of two thin strokes."""
    n, labels, stats, _ = cv2.connectedComponentsWithStats((gray < 128).astype(np.uint8))
    found = []
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if not (BRACKET_WIDTH[0] * col_width <= w <= BRACKET_WIDTH[1] * col_width
                and BRACKET_HEIGHT[0] * col_width <= h <= BRACKET_HEIGHT[1] * col_width
                and area / (w * h) <= BRACKET_FILL):
            continue
        mask = labels[y:y + h, x:x + w] == i
        top, bottom = mask[:3].any(axis=0).mean(), mask[-3:].any(axis=0).mean()
        left, right = mask[:, :4].any(axis=1).mean(), mask[:, -4:].any(axis=1).mean()
        # the hollow double bracket crosses the middle of its bar with two strokes
        double = np.count_nonzero(np.diff(mask[:, w // 2].astype(int)) == 1) + mask[0, w // 2] >= 2
        if top >= BRACKET_EDGE and right >= BRACKET_EDGE and bottom < 0.5 and left < 0.5:
            found.append([x + w / 2, y + h / 2, float(y), "『" if double else "「"])
        elif bottom >= BRACKET_EDGE and left >= BRACKET_EDGE and top < 0.5 and right < 0.5:
            found.append([x + w / 2, y + h / 2, float(y), "』" if double else "」"])
    return found


def merge_brackets(top, bottom, text, brackets):
    """Return [(y, char)] for one box: characters spread evenly over its height, leaving a cell for each
    bracket inside it, since OCR drops brackets but keeps their space."""
    inside = [b for b in brackets if top <= b[1] <= bottom]
    n = len(text) + len(inside)
    cells = top + (np.arange(n) + 0.5) * (bottom - top) / n
    bracket_cells = {int(np.argmin(np.abs(cells - b[1]))) for b in inside}
    if len(bracket_cells) < len(inside):
        cells = top + (np.arange(len(text)) + 0.5) * (bottom - top) / len(text)
        bracket_cells = set()
    text_cells = [c for c in range(len(cells)) if c not in bracket_cells]
    return list(zip(cells[text_cells], text))


def get_segments(raw):
    """Return the page text as [{text, new_paragraph}], one per column, right to left."""
    if not raw["texts"]:
        return []
    col_width = get_column_width(raw)
    if col_width is None:
        return []
    boxes = np.asarray(raw["boxes"], dtype=float)
    scores = np.asarray(raw["scores"])
    texts = [BOPOMOFO.sub("", t) for t in raw["texts"]]
    w = boxes[:, 2] - boxes[:, 0]
    h = boxes[:, 3] - boxes[:, 1]
    vertical = h > w
    junk = np.array([bool(JUNK.search(t)) for t in texts]) & (scores < REF_SCORE)
    centre_y = (boxes[:, 1] + boxes[:, 3]) / 2
    short = np.array([len(t) <= 2 for t in texts]) & (w < SHORT_WIDTH * col_width)
    keep = (vertical & (w >= ZHUYIN_WIDTH * col_width) & ~short & ~junk
            & (centre_y > HEADER_BAND * raw["height"]) & np.array([bool(t) for t in texts]))
    idx = np.flatnonzero(keep)
    if idx.size == 0:
        return []
    centre_x = (boxes[idx, 0] + boxes[idx, 2]) / 2
    idx = idx[np.argsort(-centre_x)]
    centre_x = np.sort(centre_x)[::-1]

    # boxes within half a column width of each other belong to one column
    column_ids = np.concatenate([[0], np.cumsum(np.diff(-centre_x) > col_width / 2)])
    brackets = raw.get("brackets", [])
    used = set()
    columns = []
    for c in np.unique(column_ids):
        members = idx[column_ids == c]
        members = members[np.argsort(boxes[members, 1])]
        # zhuyin sits right of the characters, so the column centre is measured from the left edge
        col_x = boxes[members, 0].min() + col_width / 2
        own = [i for i, b in enumerate(brackets) if abs(b[0] - col_x) < col_width / 2]
        used.update(own)
        items = [(b[1], b[3]) for b in (brackets[i] for i in own)]
        for m in members:
            text = JUNK.sub("", BRACKETS.sub("", texts[m]))
            items += merge_brackets(boxes[m, 1], boxes[m, 3], text, [brackets[i] for i in own])
        items.sort(key=lambda item: item[0])
        top = min([boxes[members, 1].min()] + [brackets[i][2] for i in own])
        bottom = max([boxes[members, 3].max()] + [brackets[i][1] for i in own])
        box = [float(boxes[members, 0].min()), float(top), float(boxes[members, 2].max()), float(bottom)]
        columns.append((col_x, top, "".join(char for _, char in items), box))
    # a bracket alone at the head of a column has no OCR box
    columns += [(b[0], b[2], b[3], [b[0] - col_width / 2, b[2], b[0] + col_width / 2, 2 * b[1] - b[2]])
                for i, b in enumerate(brackets) if i not in used]
    columns = [(top, text, box) for _, top, text, box in sorted(columns, key=lambda col: -col[0])]

    page_top = min(top for top, _, _ in columns)
    return [{"text": text, "new_paragraph": bool(top - page_top > INDENT * col_width), "box": box}
            for top, text, box in columns]


def parse_page_range(spec):
    start, end = (int(v) for v in spec.split("-"))
    return range(start, end + 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("epub", type=Path)
    parser.add_argument("--out", type=Path, required=True, help="the project's out/ folder")
    parser.add_argument("--pages", type=parse_page_range, help="page number range, e.g. 8-20")
    args = parser.parse_args()

    raw_dir, txt_dir = args.out / "raw", args.out / "pages"
    raw_dir.mkdir(parents=True, exist_ok=True)
    txt_dir.mkdir(parents=True, exist_ok=True)

    ocr = None
    pages = []
    with zipfile.ZipFile(args.epub) as zf:
        for page_id, xhtml_path, image_path in get_page_images(zf):
            number = re.search(r"\d+$", page_id)
            if args.pages is not None and (number is None or int(number.group()) not in args.pages):
                continue
            raw_path = raw_dir / f"{page_id}.json"
            if raw_path.exists():
                raw = json.loads(raw_path.read_text())
            else:
                if ocr is None:
                    from paddleocr import PaddleOCR
                    ocr = PaddleOCR(
                        text_detection_model_name="PP-OCRv5_server_det",
                        text_recognition_model_name="PP-OCRv5_server_rec",
                        use_doc_orientation_classify=False,
                        use_doc_unwarping=False,
                        use_textline_orientation=False,
                    )
                print(f"OCR {page_id}", flush=True)
                raw = run_ocr(ocr, zf.read(image_path))
                raw_path.write_text(json.dumps(raw, ensure_ascii=False))
            if "brackets" not in raw:
                col_width = get_column_width(raw)
                gray = cv2.imdecode(np.frombuffer(zf.read(image_path), np.uint8), cv2.IMREAD_GRAYSCALE)
                raw["brackets"] = find_brackets(gray, col_width) if col_width else []
                raw_path.write_text(json.dumps(raw, ensure_ascii=False))

            segments = get_segments(raw)
            (txt_dir / f"{page_id}.txt").write_text(
                "".join(("\n\n" if s["new_paragraph"] else "") + s["text"] for s in segments).lstrip("\n") + "\n")
            pages.append({"id": page_id, "xhtml": xhtml_path, "segments": segments})

    (args.out / "ocr.json").write_text(json.dumps(pages, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
