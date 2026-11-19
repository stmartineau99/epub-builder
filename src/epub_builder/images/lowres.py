"""Improve small web JPEGs of drawings (pictures with no high-res source): remove JPEG artefacts, enlarge,
clean the paper, sharpen."""
import cv2
import numpy as np

from .hires import SHARPEN, SHARPEN_SIGMA, _sharpen

SCALE = 3  # enlargement; 350 px site pictures → about the 1200 px of the scan pictures
DENOISE = 4  # non-local means strength (luma and colour): JPEG blocks and ringing, not the drawing's grain
PAPER_PERCENTILE = 95  # the paper colour is this percentile of each channel
WHITE_POINT = 0.96  # after dividing by the paper colour, values above this fraction become white
HALO_LIGHT = 0.88  # pixels lighter than this (Lab L, fraction of white) and nearly colourless fade to white:
HALO_CHROMA = 10  # the JPEG's tinted halo around drawings (Lab chroma below which a pixel is colourless)


def clean_paper(bgr):
    """White point on the paper colour (white-patch white balance + levels), then fade pale, nearly colourless
    pixels to white, the lightest fastest."""
    f = bgr.astype(np.float32)
    paper = np.percentile(f.reshape(-1, 3), PAPER_PERCENTILE, axis=0)
    f = np.clip(f / paper / WHITE_POINT * 255, 0, 255)
    lab = cv2.cvtColor(f.astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float32)
    light = lab[..., 0] / 255
    chroma = np.hypot(lab[..., 1] - 128, lab[..., 2] - 128)
    lift = np.clip((light - HALO_LIGHT) / (1 - HALO_LIGHT), 0, 1) * np.clip(1 - chroma / HALO_CHROMA, 0, 1)
    lift = cv2.GaussianBlur(lift, (0, 0), 1)[..., None]
    return (f * (1 - lift) + 255 * lift).astype(np.uint8)


def improve_lowres(bgr, scale=SCALE):
    """JPEG artefact removal (non-local means), Lanczos enlargement, paper clean-up, unsharp mask (as the scan
    pictures get)."""
    out = cv2.fastNlMeansDenoisingColored(bgr, None, DENOISE, DENOISE, 5, 15)
    out = cv2.resize(out, None, fx=scale, fy=scale, interpolation=cv2.INTER_LANCZOS4)
    out = clean_paper(out)
    return _sharpen(out, SHARPEN_SIGMA, SHARPEN) if SHARPEN else out
