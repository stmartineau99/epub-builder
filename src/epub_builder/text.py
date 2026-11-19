"""Text clean-up: script conversion, punctuation for vertical text, whitespace."""
import re

FULLWIDTH = str.maketrans("!?:,;()", "！？：，；（）")  # half-width forms turn sideways in vertical text
DIGITS = re.compile(r"[0-9]+")
# whitespace is dropped unless it separates two Latin letters or digits (PDF line-wrap spaces in Chinese text)
SPACE = re.compile(r"(?<![A-Za-z0-9])\s+|\s+(?![A-Za-z0-9])")
CJK_QUOTES = str.maketrans("“”‘’", "「」『』")

_converter = None


def set_fullwidth(text):
    """Swap half-width punctuation for full-width and put digit runs in a .tcy span, upright in vertical text."""
    return DIGITS.sub(lambda m: f'<span class="tcy">{m.group()}</span>', text.translate(FULLWIDTH))


def clean_whitespace(text):
    return SPACE.sub("", text.strip())


def cjk_quotes(text):
    """Curly quotes → corner brackets, as in Taiwan; curly quotes lie sideways in vertical text."""
    return text.translate(CJK_QUOTES)


def to_traditional(text):
    """Simplified → traditional with OpenCC s2tw: characters only, no Taiwan word swaps."""
    global _converter
    if _converter is None:
        import opencc
        _converter = opencc.OpenCC("s2tw")
    return _converter.convert(text)
