"""小王子: make out/cover.png from Saint-Exupéry's own art (xwz00, the prince flying with the birds), with the
site's French title and watermark removed and the Chinese title set above the drawing."""
import argparse
from pathlib import Path

import cv2
from PIL import Image, ImageDraw, ImageFont

from epub_builder import COVER_SIZE
from epub_builder.images.cutout import cut_white_background, trim

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
SOURCE = OUT / "raw" / "images" / "xwz00.jpg"
ERASE = [(220, 0, None, 84), (250, 292, None, None)]  # (x0, y0, x1, y1) in the source: French title, xiaowangzi.org
SIZE = COVER_SIZE
PAPER = (251, 248, 240)
TITLE_INK = (200, 118, 52)  # the orange of the prince's planet
AUTHOR_INK = (110, 100, 90)
# macOS fonts: name → (file, {script: face index}); downloadable ones live under AssetsV2 at hashed paths
FONTS = {
    "yuanti": ("Yuanti.ttc", {"traditional": 3, "simplified": 2}),  # 圓體 Bold, rounded
    "wawa": ("WawaTC-Regular.otf", {"traditional": 0, "simplified": 0}),  # 娃娃體, hand-drawn, chunky
    "hannotate": ("Hannotate.ttc", {"traditional": 3, "simplified": 2}),  # 手札體 Bold, handwritten
    "songti": ("Songti.ttc", {"traditional": 7, "simplified": 6}),  # 宋體, the plain serif
    "kaiti": ("Kaiti.ttc", {"traditional": 4, "simplified": 3}),  # 楷體 Bold, brush calligraphy
    "yuanti-light": ("Yuanti.ttc", {"traditional": 5, "simplified": 4}),  # 圓體 Light
    "xingkai": ("Xingkai.ttc", {"traditional": 3, "simplified": 2}),  # 行楷 Light, running script
}
FONT = "kaiti"
FONT_DIRS = [Path("/System/Library/Fonts"), Path("/Library/Fonts"), Path("/System/Library/AssetsV2")]


def find_font(name):
    file = FONTS[name][0]
    for root in FONT_DIRS:
        found = sorted(root.rglob(file))
        if found:
            return found[0]
    raise SystemExit(f"font {file} not found; download it in Font Book")


def make_cover(title, author, script="traditional", font=FONT):
    """Write out/cover.png and return its path."""
    rgba = cut_white_background(cv2.imread(str(SOURCE)), enclosed=True)
    for x0, y0, x1, y1 in ERASE:
        rgba[y0:y1, x0:x1, 3] = 0
    rgba = trim(rgba, margin=0)
    drawing = Image.fromarray(cv2.cvtColor(rgba, cv2.COLOR_BGRA2RGBA))

    cover = Image.new("RGB", SIZE, PAPER)
    width = 1280  # px; text and drawing keep their pixel size whatever SIZE is
    drawing = drawing.resize((width, round(drawing.height * width / drawing.width)), Image.LANCZOS)
    cover.paste(drawing, ((SIZE[0] - width) // 2, SIZE[1] - drawing.height - int(SIZE[1] * 0.08)), drawing)

    draw = ImageDraw.Draw(cover)
    path, index = find_font(font), FONTS[font][1][script]
    for text, size, y, ink in [(title, 300, 0.09, TITLE_INK), (author, 76, 0.26, AUTHOR_INK)]:
        face = ImageFont.truetype(str(path), size, index=index)
        w = draw.textlength(text, font=face)
        draw.text(((SIZE[0] - w) / 2, SIZE[1] * y), text, font=face, fill=ink)
    path = OUT / ("cover.png" if font == FONT else f"cover_{font}.png")
    cover.save(path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", choices=FONTS, default=FONT, help="other fonts write cover_<font>.png, to compare")
    print(make_cover("小王子", "聖埃克蘇佩里", font=parser.parse_args().font))
