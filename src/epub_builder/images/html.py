"""Picture blocks for the epub's XHTML: line art as a theme-coloured SVG mask (div.illustration), colour art
as an <img> sized by class (div.picture, see assets/images.css)."""
import base64
import html
from pathlib import Path


def get_figure_html(figure, out_dir, scale):
    """Return an inline SVG of a cut_figures.py cutout: a text-coloured rect masked by the drawing, so it follows
    the reader's theme. Width in em keeps the drawing's size relative to the characters, times scale."""
    name = Path(figure["file"]).stem
    data = base64.b64encode((out_dir / "cutouts" / f"{name}.png").read_bytes()).decode()
    x0, y0, x1, y1 = figure["box"]
    w, h = x1 - x0, y1 - y0
    return (f'<div class="illustration"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
            f'style="width:{figure["width_em"] * scale:.1f}em">'
            f'<mask id="m-{name}"><image width="{w}" height="{h}" href="data:image/png;base64,{data}"/></mask>'
            f'<rect width="{w}" height="{h}" fill="currentColor" mask="url(#m-{name})"/></svg></div>')


SMALL = 0.25  # pictures covering less than this fraction of a page in the source's layout are small
LARGE = 0.55  # more than this are large (full-page scenes); between: medium


def size_class(width, height, page=(350, 500), small=SMALL, large=LARGE):
    """Bin a picture by the share of a page it takes in the source's layout (width × height, in the source's px;
    page: the source's page size, same units): "small", "medium" or "large". images.css turns the class into a
    share of the reader's page."""
    share = width * height / (page[0] * page[1])
    return "small" if share < small else "large" if share > large else "medium"


# share of the page's height per size class in vertical text, as in assets/images_vertical.css
SHARES = {"tiny": 0.2, "small": 0.3, "medium": 0.45, "large": 0.65, "huge": 0.8}
WRAP_PAGE = (360, 640, 17)  # reference phone page (px wide, px high, px per em) for deciding text wrap
WRAP_MIN_FREE = 4  # em: text wraps beside a picture that leaves at least two text columns free


def wraps(size, aspect, page=WRAP_PAGE):
    """Whether text should wrap beside a picture in vertical text: on the reference page, the picture (at its
    class's share of the height, or narrower when limited by the width) leaves at least WRAP_MIN_FREE em of the
    text block's width free, counting the picture with its 1.5em of space at each side (text block = page − 3em,
    as in images_vertical.css). With less, one short column would sit beside the picture, which looks cramped."""
    w, h, em = page
    height = min((h - 4 * em) * SHARES[size], (w - 6 * em) / aspect)
    return (w - 3 * em) - (height * aspect + 3 * em) >= WRAP_MIN_FREE * em


def get_image_html(src, alt="", size="medium", aspect=None, wrap=False):
    """Return a colour picture block: div.picture.size-{tiny,small,medium,large,huge}[.wrap] (images.css sizes it as a share of
    the reader's page). aspect (width / height of the image) lets the CSS fit both page dimensions at once.
    alt is never empty: pandoc writes alt="" as a bare attribute, which is invalid XHTML."""
    style = f' style="--aspect: {aspect:.3f}"' if aspect else ""
    # two boxes: the outer one is in the text flow and can carry a page break (browsers ignore break-before on
    # floats); the inner one is the picture's frame, which images_vertical.css floats to the page's bottom
    # --aspect on the outer box: the frame's height needs it too, and the img inherits it
    cls = f"picture size-{size}" + (" wrap" if wrap else "")
    return (f'<div class="{cls}"{style}><div class="frame">'
            f'<img src="{src}" alt="{html.escape(alt or "插圖")}"/></div></div>')
