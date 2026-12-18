"""小王子: the English chapters (Katherine Woods) from the PDF that fetch.py puts in out/english/.

The PDF is hard-wrapped with a ragged right edge and has no paragraph indent. A line ends its paragraph when the
first word of the next line would have fitted after it."""
from dataclasses import dataclass
from pathlib import Path

import pypdfium2 as pdfium

PDF = Path(__file__).resolve().parent / "out" / "english" / "woods.pdf"
END = "April 6, 2004"  # a newspaper article about Saint-Exupéry follows the story in this PDF
SOFT_HYPHEN = "\ufffe"  # pdfium's mark for a hyphen at a line break; in this text it is always a real hyphen


@dataclass
class Line:
    text: str
    left: float
    right: float
    page: int


def read_lines(path=PDF):
    lines = []
    document = pdfium.PdfDocument(path)
    for page_index in range(len(document)):
        textpage = document[page_index].get_textpage()
        text = textpage.get_text_range()
        start = 0
        for end in [*(i for i, ch in enumerate(text) if ch == "\n"), len(text)]:
            boxes = [textpage.get_charbox(i) for i in range(start, end) if not text[i].isspace()]
            if boxes:
                line_text = text[start:end].strip().replace(SOFT_HYPHEN, "-")
                lines.append(Line(line_text, min(b[0] for b in boxes), max(b[2] for b in boxes), page_index))
            start = end + 1
    return lines


def ends_paragraph(line, next_line, right_margin):
    """True when the first word of next_line would have fitted on line."""
    if next_line is None:
        return True
    if line.text.endswith('"') and next_line.text.startswith('"'):
        return True  # a speech that fills its last line; each speech is its own paragraph
    char_width = (line.right - line.left) / len(line.text)
    return line.right + (len(next_line.text.split()[0]) + 1) * char_width < right_margin


def join_lines(lines):
    """Hard-wrapped lines -> paragraphs. A line that ends in a single hyphen joins the next without a space."""
    right_margin = max((line.right for line in lines), default=0)
    paragraphs, current = [], ""
    for line, next_line in zip(lines, [*lines[1:], None]):
        separator = "" if not current or (current.endswith("-") and not current.endswith("--")) else " "
        current += separator + line.text
        if ends_paragraph(line, next_line, right_margin):
            paragraphs.append(current)
            current = ""
    return paragraphs


def parse_english(lines):
    """Return [(n, [paragraph])] for chapters 1-27; the front matter before chapter 1 and the article after the
    story are left out. A line with only digits is the page number when it equals the page's number, else the
    next chapter."""
    chapters, current, page_number_seen = [], [], set()
    for line in lines:
        if line.text.startswith(END):
            break
        if line.text.isdigit():
            number = int(line.text)
            if number == line.page + 1 and line.page not in page_number_seen:
                page_number_seen.add(line.page)
                continue
            if number != len(chapters) + 1:
                raise ValueError(f"page {line.page + 1}: expected chapter {len(chapters) + 1}, found {number}")
            if chapters:
                chapters[-1][1].extend(join_lines(current))
            chapters.append((number, []))
            current = []
        elif chapters:
            current.append(line)
    if chapters:
        chapters[-1][1].extend(join_lines(current))
    return chapters


def load_english(path=PDF):
    return parse_english(read_lines(path))
