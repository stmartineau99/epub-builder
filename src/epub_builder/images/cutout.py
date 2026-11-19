"""Cut drawings out of their white paper: transparent PNGs without a light halo."""
import cv2
import numpy as np

WHITE = 225  # min channel above which a pixel counts as paper
SOLID = 190  # min channel below which an edge pixel is fully opaque
MIN_ISLAND = 12  # opaque specks smaller than this (px) inside the paper are JPEG noise
SEAL = 7  # gaps in an outline narrower than this (px) are closed, so the paper inside a sketchy outline stays


def cut_white_background(bgr, seal=SEAL, enclosed=False, scale=1.0):
    """Return an RGBA image with the paper made transparent, the white un-mixed from each soft pixel's colour so
    there is no light halo on a dark page.
    enclosed=False: only paper connected to the image border goes, so white inside the drawing (a shirt, a star)
    stays; outline gaps narrower than seal px are closed first, and alpha is soft only near the background.
    enclosed=True: all paper goes, inside the drawing too, and every pixel's alpha follows its darkness.
    scale multiplies the pixel sizes (seal, specks), which are tuned for drawings about 350 px wide."""
    seal = round(seal * scale)
    min_island = MIN_ISLAND * scale * scale
    lightness = bgr.min(axis=2)
    if enclosed:
        background = lightness > WHITE
    else:
        drawing = (lightness <= WHITE).astype(np.uint8)
        if seal > 1:
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (seal, seal))
            drawing = cv2.morphologyEx(drawing, cv2.MORPH_CLOSE, kernel)
        n, labels = cv2.connectedComponents(1 - drawing, connectivity=4)
        border = np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]]))
        background = np.isin(labels, border[border > 0] if n > 1 else [])
    # JPEG specks left inside the background
    n, labels, stats, _ = cv2.connectedComponentsWithStats((~background).astype(np.uint8), connectivity=8)
    small = np.flatnonzero(stats[:, cv2.CC_STAT_AREA] < min_island)
    background |= np.isin(labels, small[small > 0])

    soft = np.clip((255.0 - lightness) / (255.0 - SOLID), 0, 1)
    if enclosed:
        alpha = soft
    else:
        alpha = np.ones(lightness.shape)
        band = max(seal, 1) + 2
        edge = cv2.dilate(background.astype(np.uint8), np.ones((band, band), np.uint8)).astype(bool)
        alpha[edge] = soft[edge]
    alpha[background] = 0
    color = bgr.astype(np.float64)
    a = alpha[..., None]
    with np.errstate(divide="ignore", invalid="ignore"):
        color = np.where(a > 0, (color - (1 - a) * 255) / a, 0)
    return np.dstack([np.clip(color, 0, 255), alpha * 255]).round().astype(np.uint8)


def trim(rgba, margin=2):
    """Crop an RGBA image to its visible pixels plus margin px."""
    ys, xs = np.nonzero(rgba[..., 3])
    if len(xs) == 0:
        return rgba
    h, w = rgba.shape[:2]
    return rgba[max(ys.min() - margin, 0):min(ys.max() + margin + 1, h),
                max(xs.min() - margin, 0):min(xs.max() + margin + 1, w)]
