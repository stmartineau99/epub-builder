"""Add generated zhuyin to every Han character of a reflowable text EPUB, keeping the book's own formatting."""
import argparse
import posixpath
import zipfile
from itertools import chain
from pathlib import Path
from xml.sax.saxutils import escape

from lxml import etree

from . import ASSETS
from .epub_io import check_drm
from .pandoc import VERTICAL_CSS, ZHUYIN_FONT
from .zhuyin import HAN, add_zhuyin

SKIP = {"head", "script", "style", "ruby", "rt", "rp"}
# same layout as pandoc's, so vertical.css finds the font at ../fonts/
CSS_NAME = "styles/zhuyin_vertical.css"
FONT_NAME = f"fonts/{ZHUYIN_FONT}"

XHTML = "http://www.w3.org/1999/xhtml"
NS = {
    "c": "urn:oasis:names:tc:opendocument:xmlns:container",
    "opf": "http://www.idpf.org/2007/opf",
    "h": XHTML,
}


def is_skipped(elem):
    return any(isinstance(e.tag, str) and etree.QName(e).localname in SKIP for e in chain([elem], elem.iterancestors()))


def annotate_text(text):
    """Return (leading text, [<ruby> elements]) for a text node, or None if it has no Han characters."""
    if not text or not HAN.search(text):
        return None
    fragment = etree.fromstring(f'<x xmlns="{XHTML}">{add_zhuyin(escape(text))}</x>')
    return fragment.text, list(fragment)


def annotate_tree(root):
    """Annotate all text outside SKIP elements in place; return the number of annotated characters."""
    count = 0
    for node in list(root.iter()):
        if isinstance(node.tag, str) and not is_skipped(node):
            result = annotate_text(node.text)
            if result:
                node.text, rubies = result
                for i, ruby in enumerate(rubies):
                    node.insert(i, ruby)
                count += len(rubies)
        parent = node.getparent()
        if parent is not None and not is_skipped(parent):
            result = annotate_text(node.tail)
            if result:
                node.tail, rubies = result
                index = parent.index(node)
                for i, ruby in enumerate(rubies):
                    parent.insert(index + 1 + i, ruby)
                count += len(rubies)
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("epub", type=Path)
    parser.add_argument("--vertical", action="store_true", help="vertical text, right-to-left page order, light colours")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    out_path = args.out or args.epub.with_name(
        f"{args.epub.stem}_zhuyin{'_vertical' if args.vertical else ''}.epub")

    replaced = {}
    count = 0
    with zipfile.ZipFile(args.epub) as zf:
        check_drm(zf)
        container = etree.fromstring(zf.read("META-INF/container.xml"))
        opf_path = container.find(".//c:rootfile", NS).get("full-path")
        opf_dir = posixpath.dirname(opf_path)
        opf_tree = etree.ElementTree(etree.fromstring(zf.read(opf_path)))
        css_path = posixpath.join(opf_dir, CSS_NAME)

        for item in opf_tree.iterfind(".//opf:manifest/opf:item[@media-type='application/xhtml+xml']", NS):
            xhtml_path = posixpath.join(opf_dir, item.get("href"))
            tree = etree.ElementTree(etree.fromstring(zf.read(xhtml_path)))
            count += annotate_tree(tree.getroot())
            if args.vertical:
                head = tree.find("h:head", NS)
                if head is not None:
                    etree.SubElement(head, f"{{{XHTML}}}link", rel="stylesheet", type="text/css",
                                     href=posixpath.relpath(css_path, posixpath.dirname(xhtml_path)))
            replaced[xhtml_path] = etree.tostring(tree, encoding="utf-8", xml_declaration=True)

        if args.vertical:
            manifest = opf_tree.find(".//opf:manifest", NS)
            etree.SubElement(manifest, f"{{{NS['opf']}}}item", id="zhuyin-vertical-css", href=CSS_NAME,
                             **{"media-type": "text/css"})
            etree.SubElement(manifest, f"{{{NS['opf']}}}item", id="zhuyin-font", href=FONT_NAME,
                             **{"media-type": "font/ttf"})
            opf_tree.find(".//opf:spine", NS).set("page-progression-direction", "rtl")
            replaced[opf_path] = etree.tostring(opf_tree, encoding="utf-8", xml_declaration=True)

        with zipfile.ZipFile(out_path, "w") as out:
            out.writestr("mimetype", zf.read("mimetype"), compress_type=zipfile.ZIP_STORED)
            for info in zf.infolist():
                if info.filename == "mimetype":
                    continue
                out.writestr(info.filename, replaced.get(info.filename, zf.read(info.filename)),
                             compress_type=zipfile.ZIP_DEFLATED)
            if args.vertical:
                out.write(VERTICAL_CSS, css_path, compress_type=zipfile.ZIP_DEFLATED)
                out.write(ASSETS / FONT_NAME, posixpath.join(opf_dir, FONT_NAME),
                          compress_type=zipfile.ZIP_DEFLATED)

    if count == 0:
        print("Warning: no Han characters found. The book may be image-only; use ocr_pages.py and build_epub.py.")
    print(f"{count} characters annotated -> {out_path}")


if __name__ == "__main__":
    main()
