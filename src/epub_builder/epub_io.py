"""Read an existing EPUB's package: metadata, table of contents, cover, DRM."""
import posixpath
import re
import sys
import xml.etree.ElementTree as ET

NS = {
    "c": "urn:oasis:names:tc:opendocument:xmlns:container",
    "opf": "http://www.idpf.org/2007/opf",
    "dc": "http://purl.org/dc/elements/1.1/",
    "ncx": "http://www.daisy.org/z3986/2005/ncx/",
    "enc": "http://www.w3.org/2001/04/xmlenc#",
}
CONTENT_FILE = re.compile(r"\.x?html?$")


def get_book_info(zf):
    """Return (metadata, [(title, xhtml_path)], cover image path or None) from the OPF and toc.ncx."""
    container = ET.fromstring(zf.read("META-INF/container.xml"))
    opf_path = container.find(".//c:rootfile", NS).get("full-path")
    opf = ET.fromstring(zf.read(opf_path))
    metadata = {
        "title": opf.findtext(".//dc:title", namespaces=NS),
        "author": [e.text for e in opf.iterfind(".//dc:creator", NS)],
        "lang": opf.findtext(".//dc:language", namespaces=NS),
    }
    ncx_href = opf.find(".//opf:manifest/opf:item[@media-type='application/x-dtbncx+xml']", NS).get("href")
    ncx_path = posixpath.join(posixpath.dirname(opf_path), ncx_href)
    ncx = ET.fromstring(zf.read(ncx_path))
    toc = [(nav.findtext("ncx:navLabel/ncx:text", namespaces=NS).strip(),
            posixpath.join(posixpath.dirname(ncx_path), nav.find("ncx:content", NS).get("src").split("#")[0]))
           for nav in ncx.iterfind(".//ncx:navPoint", NS)]
    cover = next((item for item in opf.iterfind(".//opf:manifest/opf:item", NS)
                  if "cover-image" in item.get("properties", "").split()), None)
    cover_path = posixpath.join(posixpath.dirname(opf_path), cover.get("href")) if cover is not None else None
    return metadata, toc, cover_path


def check_drm(zf):
    """Exit if any content file is encrypted; font obfuscation alone is fine."""
    if "META-INF/encryption.xml" not in zf.namelist():
        return
    encryption = ET.fromstring(zf.read("META-INF/encryption.xml"))
    uris = [ref.get("URI") for ref in encryption.iterfind(".//enc:CipherReference", NS)]
    if any(CONTENT_FILE.search(uri) for uri in uris):
        sys.exit("This EPUB is DRM-protected (its text files are encrypted); it can't be annotated.")
