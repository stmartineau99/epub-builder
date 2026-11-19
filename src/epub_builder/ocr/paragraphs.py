"""Turn ocr_pages output back into paragraphs, chapter by chapter."""
import json
import re
from pathlib import Path

PUNCTUATION = re.compile(r"[\s\W]")


def load_pages(out_dir, corrections_path):
    """Return ocr.json's pages with a project's ocr_corrections.json applied:
    {page: {segment index: corrected text, or null to drop}}; indices stay valid for figures' after_segment."""
    pages = json.loads((Path(out_dir) / "ocr.json").read_text())
    corrections = json.loads(Path(corrections_path).read_text()) if Path(corrections_path).exists() else {}
    for page in pages:
        for k, text in corrections.get(page["id"], {}).items():
            page["segments"][int(k)]["text"] = text
    return pages


def load_figures(out_dir):
    """Return figures.json as {page: [figure]}."""
    figures = {}
    for figure in json.loads((Path(out_dir) / "figures.json").read_text()):
        figures.setdefault(figure["page"], []).append(figure)
    return figures


def get_paragraphs(pages, title, figures):
    """Join the column segments of a chapter's pages into paragraphs, dropping the OCR'd title.
    Figures ({page: [figure]}) are held back until the next paragraph break after the segment they follow;
    they come back as their figures.json dicts."""
    title_chars = PUNCTUATION.sub("", title)
    paragraphs = []
    pending = []
    for i, page in enumerate(pages):
        page_figures = figures.get(page["id"], [])
        pending += [f for f in page_figures if f["after_segment"] < 0]
        for k, segment in enumerate(page["segments"]):
            text = segment["text"]  # None: dropped by ocr_corrections.json
            stripped = PUNCTUATION.sub("", text or "")
            if text is not None and not (i == 0 and len(stripped) >= 2 and stripped in title_chars):
                if segment["new_paragraph"] or not paragraphs or isinstance(paragraphs[-1], dict):
                    paragraphs += pending
                    pending = []
                    paragraphs.append(text)
                else:
                    paragraphs[-1] += text
            pending += [f for f in page_figures if f["after_segment"] == k]
    return paragraphs + pending
