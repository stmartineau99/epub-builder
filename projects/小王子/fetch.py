"""小王子: download the xiaowangzi.org pages and their pictures into out/raw/, once (later builds run offline)."""
import re
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = "http://www.xiaowangzi.org/"
PAGES = ["index.html", "xwz_04-06.html", "xwz_07-09.html", "xwz_10-12.html", "xwz_13-15.html", "xwz_16-20.html",
         "xwz_21-23.html", "xwz_24-25.html", "xwz_26-27.html"]
ENGLISH_URL = "https://blogs.ubc.ca/edcp508/files/2016/02/TheLittlePrince.pdf"  # Katherine Woods
IMAGE = re.compile(rb'src="(images/[^"]+\.jpg)"')


def fetch(url, path):
    if path.exists():
        return path.read_bytes()
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    data = urllib.request.urlopen(request, timeout=30).read()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    time.sleep(0.5)
    return data


def main():
    raw = HERE / "out" / "raw"
    images = []
    for page in PAGES:
        html = fetch(BASE + ("" if page == "index.html" else page), raw / page)
        images += [m.decode() for m in IMAGE.findall(html) if m.decode() not in images]
    for image in images:
        fetch(BASE + image, raw / image)
    fetch(ENGLISH_URL, HERE / "out" / "english" / "woods.pdf")
    print(f"{len(PAGES)} pages, {len(images)} images -> {raw}; English text -> out/english/woods.pdf")


if __name__ == "__main__":
    main()
