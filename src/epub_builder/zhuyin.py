"""Zhuyin ruby and name spans for Chinese text (traditional or simplified)."""
import re
from pathlib import Path

from pypinyin import Style, pinyin

HAN = re.compile(r"[㐀-䶿一-鿿豈-﫿]")
NAME_OPEN, NAME_CLOSE = '<span class="name">', "</span>"


def load_names(path):
    """Return a regex of the names in a names.tsv (Chinese name \\t English), longest first so 威利·旺卡 wins over
    威利; None if the file is missing or empty."""
    path = Path(path)
    names = [line.split("\t")[0] for line in path.read_text().splitlines() if line.strip()] if path.exists() else []
    return re.compile("|".join(sorted(map(re.escape, names), key=len, reverse=True))) if names else None


def add_zhuyin(text, names=None):
    """Wrap each Han character in <ruby> with its zhuyin; neutral tone dot goes first, as in Taiwan.
    The reading sits in a data attribute and is drawn by CSS, so it is never selectable text.
    Names (a load_names regex) are wrapped in a .name span around their rubies."""
    readings = iter(r[0] for r in pinyin(text, style=Style.BOPOMOFO, errors="ignore"))
    spans = [m.span() for m in names.finditer(text)] if names else []
    starts, ends = {s for s, _ in spans}, {e for _, e in spans}
    out = []
    for i, char in enumerate(text):
        if i in starts:
            out.append(NAME_OPEN)
        if HAN.match(char):
            reading = next(readings)
            if reading.endswith("˙"):
                reading = "˙" + reading[:-1]
            out.append(f'<ruby>{char}<rt data-zy="{reading}"></rt></ruby>')
        else:
            out.append(char)
        if i + 1 in ends:
            out.append(NAME_CLOSE)
    return "".join(out)


def add_names(text, names=None):
    """Wrap names in a .name span, for text without zhuyin."""
    return names.sub(lambda m: f"{NAME_OPEN}{m.group()}{NAME_CLOSE}", text) if names else text
