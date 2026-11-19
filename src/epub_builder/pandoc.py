"""Write a book as pandoc markdown and convert it to EPUB 3."""
import json
import subprocess
import xml.etree.ElementTree as ET
import zipfile

from . import ASSETS

ZHUYIN_FONT = "BopomofoRuby1909-v1-Regular.ttf"  # CMEX standard font, positions tone marks; OFL-1.1
VERTICAL_CSS = ASSETS / "vertical.css"


def write_epub(chapters, metadata, md_path, epub_path, *, resource_path, cover=None, vertical=False, css=()):
    """chapters: [(heading markdown, [paragraph html])]. Writes md_path, then epub_path with pandoc,
    one xhtml file per chapter. vertical adds vertical.css, right-to-left pages and the zhuyin font."""
    header = "---\n" + json.dumps(metadata, ensure_ascii=False) + "\n---\n"
    body = "\n\n".join(f"# {heading}\n\n" + "\n\n".join(paragraphs) for heading, paragraphs in chapters)
    md_path.write_text(header + "\n" + body + "\n")

    command = ["pandoc", str(md_path), "-f", "markdown", "-o", str(epub_path), "--split-level=1",
               "--resource-path", str(resource_path)]
    if cover:
        command += ["--epub-cover-image", str(cover)]
    if vertical:
        command += ["--css", str(VERTICAL_CSS), "-M", "page-progression-direction=rtl",
                    "--epub-embed-font", str(ASSETS / "fonts" / ZHUYIN_FONT)]
    for path in css:
        command += ["--css", str(path)]
    subprocess.run(command, check=True)
    check_xhtml(epub_path)


def check_xhtml(epub_path):
    """Raise if any XHTML file in the epub is not well-formed XML (readers refuse such pages)."""
    with zipfile.ZipFile(epub_path) as zf:
        for name in zf.namelist():
            if name.endswith(".xhtml"):
                try:
                    ET.fromstring(zf.read(name))
                except ET.ParseError as e:
                    raise SystemExit(f"{epub_path.name}: {name} is not well-formed XML: {e}")
