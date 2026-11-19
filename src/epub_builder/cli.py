"""Command-line options every project's build.py shares."""
import argparse
from pathlib import Path


def parse_range(spec):
    """'3' or '1-3' → range, inclusive."""
    start, end = (int(v) for v in (spec.split("-") * 2)[:2])
    return range(start, end + 1)


def add_common_args(parser, *, zhuyin=True, illustrations=True, vertical=True, script=True):
    """Add --script, --[no-]zhuyin, --[no-]illustrations, --[no-]vertical, --chapters and -o, with the given defaults.
    script=False leaves --script out, for sources already in traditional."""
    if script:
        parser.add_argument("--script", choices=["traditional", "simplified"], default="traditional",
                            help="convert to traditional with OpenCC s2tw, or keep the source's simplified")
    parser.add_argument("--zhuyin", action=argparse.BooleanOptionalAction, default=zhuyin,
                        help="annotate every Han character with generated zhuyin")
    parser.add_argument("--illustrations", action=argparse.BooleanOptionalAction, default=illustrations,
                        help="include the illustrations")
    parser.add_argument("--vertical", action=argparse.BooleanOptionalAction, default=vertical,
                        help="vertical text, right-to-left page order")
    parser.add_argument("--chapters", type=parse_range, help="chapter number or range, e.g. 1 or 1-3")
    parser.add_argument("-o", "--output", type=Path, help="epub path (default: books/<title>.epub)")
