"""Swap low-resolution pictures for the same drawings found in high-resolution page scans: match with SIFT,
crop, whiten the paper, erase whatever the low-res version doesn't have (text, page numbers, show-through),
optionally match its colours to the low-res version (off by default: the scan's own, vintage colours stay), and fill any part the scan's page edge cuts off from the low-res
version, upscaled, with its colours continued from the scan's edge pixels, blended in across a wide seam."""
import cv2
import numpy as np

SCAN_SIDE = 1400  # scans are matched at this size
MIN_INLIERS = 10
SCALE_RANGE = (3.0, 12.0)  # plausible size ratio scan / low-res
INK = 242  # min channel below which a low-res pixel is drawing (faint pencil lines included)
SPECK = 6  # low-res ink blobs smaller than this (px) are JPEG noise, ignored for the drawing's extent
KEEP_MARGIN = 0.03  # scan ink farther than this (fraction of the drawing's size) from the low-res drawing is erased
MAX_MISSING = 0.3  # fraction of the drawing's area the scan may lack (filled from the low-res version)
FILL_SHARPEN = 0  # unsharp-mask amount for the enlarged fill (off: it looked too crisp next to the scan)
FILL_SHARPEN_SIGMA = 0.004  # radius, as a fraction of the drawing's size (about one enlarged low-res pixel)
TEXTURE_SIGMA = 3  # px, scale of the texture copied into the fill
TEXTURE_REACH = 3  # how far into the fill the texture reaches, in seams
SHARPEN = 0.7  # unsharp-mask amount for the whole finished picture (0: off); crisper lines, stronger print dots
SHARPEN_SIGMA = 1.5  # px at OUT_SIDE
BLEED = 0  # px at OUT_SIDE (6 was tried; undecided): how far the watercolour's edges are softened (0: off). The pencil lines are lifted
# out first and laid back on top unchanged, so only the paint softens, inside outlined shapes too
BLEED_MODE = "outward"  # outward: paint spreads past its edge, never lightens; both: plain blur of the paint edges
BLEED_LINE_DARK = 14  # a pixel this much darker (Lab L, 0-255) than its 9 px neighbourhood can be a pencil line
BLEED_LINE_MAX_L = 185  # ... if it is also at least this dark
BLEED_LINE_MIN_AREA = 15  # px; smaller dark specks are print dots, not lines
BLEED_DOT_SIGMA = 1.2  # px, smoothing that hides the halftone dots before looking for lines
BLEED_EDGE = 0.02  # colour gradient (summed over channels, per px after a 2 px blur) that counts as a paint edge
SEAM = 0.06  # width of the blend where scan meets fill, as a fraction of the drawing's size
PAPER_PERCENTILE = 90
FLAT_SIDE = 400  # px, the page is shrunk to this for the paper estimate
FLAT_SIGMA = 0.08  # smoothness of the paper estimate, as a fraction of the page size: shadows from the spine and
#                    uneven light are wider than this, strokes and most washes narrower or coloured
PAPER_CHROMA = 8  # Lab chroma below which a light pixel can be paper
WHITE_POINT = 0.96  # after whitening, values above this fraction of paper become white; gentle, so faint pencil
#                    lines survive (the erase mask removes show-through)
MIN_AGREEMENT = 0.6  # fraction of the low-res lines the scan must have in the same place, else it's a different
#                     composition (another edition's layout) and the scan is rejected
GHOST_LIGHT = 0.86  # pixels lighter than this fraction of white, and nearly colourless, are ink showing through
GHOST_CHROMA = 8  # from the other side of the page (Lab chroma); they fade to white, the lightest fastest
GAMMA = 1.3  # >1 deepens washes and lines back after whitening; paper stays white
SATURATION = 1.15  # colour boost, print washes are paler than the paintings
OUT_SIDE = 1200  # px, longest side of the result

_sift = None


def _features(gray):
    global _sift
    if _sift is None:
        _sift = cv2.SIFT_create(nfeatures=8000)
    return _sift.detectAndCompute(gray, None)


def index_scans(paths):
    """Return [(path, scale, keypoints, descriptors, shape)] for the scan pages."""
    index = []
    for path in paths:
        gray = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
        s = SCAN_SIDE / max(gray.shape)
        kp, des = _features(cv2.resize(gray, None, fx=s, fy=s, interpolation=cv2.INTER_AREA))
        index.append((path, s, kp, des, gray.shape))
    return index


def match(bgr, index):
    """Return (scan path, 2x3 affine from low-res to full-scan pixels, inliers) for the best page, or None."""
    gray = cv2.resize(cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY), None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    kp, des = _features(gray)
    if des is None:
        return None
    matcher = cv2.BFMatcher()
    best = None
    for path, s, pkp, pdes, _ in index:
        if pdes is None:
            continue
        good = [a for a, b in matcher.knnMatch(des, pdes, k=2) if a.distance < 0.75 * b.distance]
        if len(good) < MIN_INLIERS:
            continue
        a = np.float32([kp[m.queryIdx].pt for m in good])
        b = np.float32([pkp[m.trainIdx].pt for m in good])
        h, mask = cv2.estimateAffinePartial2D(a, b, method=cv2.RANSAC, ransacReprojThreshold=4)
        if h is None:
            continue
        # low-res px → doubled → scan-small → full scan
        h = np.vstack([h, [0, 0, 1]]) @ np.diag([2, 2, 1])
        h = (np.diag([1 / s, 1 / s, 1]) @ h)[:2]
        scale = float(np.hypot(h[0, 0], h[0, 1]))
        inliers = int(mask.sum())
        if inliers >= MIN_INLIERS and SCALE_RANGE[0] < scale < SCALE_RANGE[1] and (best is None or inliers > best[2]):
            best = (path, h, inliers)
    return best


def _drawing_box(bgr):
    ink = (bgr.min(axis=2) < INK).astype(np.uint8)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(ink, connectivity=8)
    big = np.flatnonzero(stats[:, cv2.CC_STAT_AREA] >= SPECK)
    ys, xs = np.nonzero(np.isin(labels, big[big > 0]))
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def flat_field(page):
    """Return the page divided by an estimate of its paper colour at each point (spine shadow, uneven light), so
    paper is white everywhere. The estimate is a smooth fill through likely-paper pixels only: light and colourless,
    not ink or washes (normalised convolution)."""
    s = FLAT_SIDE / max(page.shape[:2])
    small = cv2.resize(page, None, fx=s, fy=s, interpolation=cv2.INTER_AREA).astype(np.float32)
    lab = cv2.cvtColor(small.astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float32)
    chroma = np.hypot(lab[..., 1] - 128, lab[..., 2] - 128)
    light = lab[..., 0]
    paper = ((chroma < PAPER_CHROMA) & (light > np.percentile(light, 75))).astype(np.float32)
    sigma = FLAT_SIGMA * FLAT_SIDE
    weight = cv2.GaussianBlur(paper, (0, 0), sigma)
    background = cv2.GaussianBlur(small * paper[..., None], (0, 0), sigma) / np.maximum(weight, 1e-3)[..., None]
    # where no paper is near (inside big washes), fall back to the page's overall paper colour
    overall = np.percentile(small.reshape(-1, 3), PAPER_PERCENTILE, axis=0)
    trust = np.clip(weight / 0.2, 0, 1)[..., None]
    background = background * trust + overall * (1 - trust)
    background = cv2.resize(background, (page.shape[1], page.shape[0]), interpolation=cv2.INTER_LINEAR)
    return np.clip(page.astype(np.float32) / np.maximum(background, 1) * 255, 0, 255).astype(np.uint8)


def _whiten(bgr):
    f = bgr.astype(np.float32)
    paper = np.percentile(f.reshape(-1, 3), PAPER_PERCENTILE, axis=0)
    return np.clip(f / paper / WHITE_POINT * 255, 0, 255).astype(np.uint8)


def _remove_show_through(bgr, reference=None):
    """Fade pale, colourless marks (ink from the reverse page) to white; washes keep their colour, pencil its dark.
    With reference (the low-res version, aligned), only where it is plain paper: it has no show-through, so a pale
    grey wash it does have (a stone wall) stays."""
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    light = lab[..., 0] / 255
    chroma = np.hypot(lab[..., 1] - 128, lab[..., 2] - 128)
    pale = np.clip((light - GHOST_LIGHT) / (1 - GHOST_LIGHT), 0, 1)
    grey = np.clip(1 - chroma / GHOST_CHROMA, 0, 1)
    lift = (pale * grey) ** 0.5  # 0 keeps the pixel, 1 makes it white
    if reference is not None:
        paper = np.clip((reference.min(axis=2).astype(np.float32) - INK) / (255 - INK), 0, 1)
        lift *= cv2.GaussianBlur(paper, (0, 0), 3)
    out = bgr.astype(np.float32) * (1 - lift[..., None]) + 255 * lift[..., None]
    return out.astype(np.uint8)


OBJECT_MASK = "silhouette"  # how the drawing is told apart from the page around it. margin: the low-res drawing
# grown by KEEP_MARGIN (wide, so nearby printed text survives); silhouette: the low-res silhouette (closed, holes
# filled) grown by OBJECT_BAND only; grabcut: GrabCut settles the band from the scan's colours (cut into outer
# lines and pale washes: not used)
OBJECT_SURE = 0.004  # silhouette shrunk by this (fraction of the drawing's size) is surely drawing
OBJECT_BAND = 0.012  # silhouette grown by this may still be drawing; beyond is surely page
OBJECT_FEATHER = 0.004  # edge softness of the resulting mask
OBJECT_SIDE = 1000  # px, GrabCut runs at this size


def _object_mask(bgr, site, valid, size):
    """Where the drawing is: the low-res drawing's silhouette (closed, holes filled), refined by GrabCut on the
    scan inside a thin band around it, so text or marks just next to the drawing are cut away along the scan's
    real edges. Also leaves the silhouette in debug["silhouette"], for where the scan is missing."""
    ink = (site.min(axis=2) < INK).astype(np.uint8)
    disk = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * max(int(r), 1) + 1,) * 2)
    sil = cv2.morphologyEx(ink, cv2.MORPH_CLOSE, disk(0.004 * size))
    holes = sil.copy()
    ff = np.zeros((sil.shape[0] + 2, sil.shape[1] + 2), np.uint8)
    cv2.floodFill(holes, ff, (0, 0), 1)  # paper reachable from the corner; the rest (enclosed) joins sil
    sil = sil | (1 - holes)
    mask = np.full(sil.shape, cv2.GC_BGD, np.uint8)
    mask[cv2.dilate(sil, disk(OBJECT_BAND * size)) > 0] = cv2.GC_PR_BGD
    mask[sil > 0] = cv2.GC_PR_FGD
    mask[cv2.erode(sil, disk(OBJECT_SURE * size)) > 0] = cv2.GC_FGD
    mask[~valid] = cv2.GC_BGD
    debug["silhouette"] = sil
    if OBJECT_MASK == "silhouette":
        return cv2.dilate(sil, disk(OBJECT_BAND * size)).astype(bool)
    s = min(OBJECT_SIDE / max(bgr.shape[:2]), 1)
    small = cv2.resize(bgr, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    m = cv2.resize(mask, (small.shape[1], small.shape[0]), interpolation=cv2.INTER_NEAREST)
    if (m == cv2.GC_FGD).any() and (m == cv2.GC_BGD).any():
        bg, fg = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
        cv2.grabCut(small, m, None, bg, fg, 4, cv2.GC_INIT_WITH_MASK)
    fgm = ((m == cv2.GC_FGD) | (m == cv2.GC_PR_FGD)).astype(np.uint8)
    fgm = cv2.resize(fgm, (bgr.shape[1], bgr.shape[0]), interpolation=cv2.INTER_LINEAR) > 0
    debug["object_init"] = mask
    debug["silhouette"] = sil
    return fgm


def _deepen(bgr):
    """Darken mid-tones (gamma) and boost colour; pure white stays white."""
    f = 255 * (bgr.astype(np.float32) / 255) ** GAMMA
    lab = cv2.cvtColor(np.clip(f, 0, 255).astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float32)
    lab[..., 1:] = (lab[..., 1:] - 128) * SATURATION + 128
    return cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)


def _split_lines(bgr):
    """Return (paint, lines): paint is the picture with the pencil lines filled in from the colour around them;
    lines is a multiplier (1 = no line) such that paint * lines ≈ the picture."""
    # smoothed first, so the print's halftone dots don't count as lines
    light = cv2.GaussianBlur(cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)[..., 0], (0, 0), BLEED_DOT_SIGMA)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    mask = ((cv2.morphologyEx(light, cv2.MORPH_BLACKHAT, k) > BLEED_LINE_DARK)
            & (light < BLEED_LINE_MAX_L)).astype(np.uint8)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    mask = np.isin(labels, np.flatnonzero(stats[:, cv2.CC_STAT_AREA] >= BLEED_LINE_MIN_AREA)[1:]).astype(np.uint8)
    mask = cv2.dilate(mask, None, iterations=1)
    paint = cv2.inpaint(bgr, mask, 3, cv2.INPAINT_TELEA)
    f, p = bgr.astype(np.float32), paint.astype(np.float32)
    lines = np.where(mask[..., None] > 0, np.clip(f / np.maximum(p, 1), 0, 1), 1.0)
    return paint, lines


def _bleed(bgr, sigma, mode=None):
    """Soften the watercolour's edges, not the pencil lines: lift the lines out, blur the paint across its edges
    (keeping the print grain), lay the lines back on top."""
    mode = mode or BLEED_MODE
    paint, lines = _split_lines(bgr)
    f = paint.astype(np.float32)
    sm = cv2.GaussianBlur(f / 255, (0, 0), 2)
    grad = sum(np.hypot(cv2.Sobel(sm[..., c], cv2.CV_32F, 1, 0, ksize=3),
                        cv2.Sobel(sm[..., c], cv2.CV_32F, 0, 1, ksize=3)) for c in range(3))
    edge = cv2.GaussianBlur(np.clip(grad / BLEED_EDGE - 0.3, 0, 1), (0, 0), sigma)
    edge = np.clip(edge * 1.5, 0, 1)[..., None]
    fine = f - cv2.GaussianBlur(f, (0, 0), 1.2)  # print grain, kept
    soft = cv2.GaussianBlur(f, (0, 0), sigma) + fine
    if mode == "outward":
        soft = np.minimum(f, soft)
    paint = f * (1 - edge) + soft * edge
    return np.clip(paint * lines, 0, 255).astype(np.uint8)


def _sharpen(bgr, sigma, amount):
    """Unsharp mask on Lab lightness only, so colours don't fringe."""
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    blur = cv2.GaussianBlur(lab[..., 0], (0, 0), sigma)
    lab[..., 0] = lab[..., 0] + amount * (lab[..., 0] - blur)
    return cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)


FRAME_FADE = 0.08  # where the drawing runs into the low-res picture's frame (a straight cut through a wash), fade
# it to white over this fraction of the drawing's size; 0: off
FRAME_FADE_ROUGH = 0.25  # irregularity of the faded edge, as a fraction of FRAME_FADE (brushed, not a ruler line)
FRAME_FADE_GRAIN = 0.03  # size of the irregularities, as a fraction of the drawing's size
FRAME_CUT = 0.04  # a side counts as cutting the drawing when ink covers at least this fraction of its outermost
# pixels; below it the drawing only grazes the frame (a coat tip) and keeps its own edge


def _frame_fade(low, hc, shape, size, seed=0):
    """Weight (0 outside, 1 inside) that fades the picture out toward the sides of low's frame that its drawing
    touches. The faded edge wanders (smoothed noise), so it reads as a wash petering out, not a cut."""
    ht, w = shape
    lh, lw = low.shape[:2]
    ink = low.min(axis=2) < INK
    reach = max(int(FRAME_FADE * size / max(abs(np.linalg.det(hc[:, :2])), 1e-6) ** 0.5), 1)
    # which sides of low's frame cut through the drawing (rather than just being grazed by it)
    edge = 3
    sides = [ink[:, :edge].any(1).mean() >= FRAME_CUT, ink[:, -edge:].any(1).mean() >= FRAME_CUT,
             ink[:edge].any(0).mean() >= FRAME_CUT, ink[-edge:].any(0).mean() >= FRAME_CUT]
    # distances on low's grid padded on every side, so the weight is defined just outside the frame too: past a
    # side the drawing touches it is 0 (white), past the others it stays 1
    pad = 4 * reach
    ys, xs = np.mgrid[-pad:lh + pad, -pad:lw + pad].astype(np.float32)
    dist = np.full(xs.shape, 4.0 * reach, np.float32)
    for touches, d in zip(sides, (xs, lw - 1 - xs, ys, lh - 1 - ys)):
        if touches:
            dist = np.minimum(dist, np.maximum(d, 0))
    if not any(sides):
        return np.ones((ht, w), np.float32)
    # distance in box pixels: warp the padded low-res distances and scale them
    scale = max(abs(np.linalg.det(hc[:, :2])), 1e-6) ** 0.5
    hp = hc @ np.array([[1, 0, -pad], [0, 1, -pad], [0, 0, 1]], np.float64)
    d = cv2.warpAffine(dist * scale, hp, (w, ht), flags=cv2.INTER_LINEAR, borderValue=float(4 * reach * scale))
    fade = FRAME_FADE * size
    rng = np.random.default_rng(seed)
    noise = cv2.GaussianBlur(rng.standard_normal((ht, w)).astype(np.float32), (0, 0), max(FRAME_FADE_GRAIN * size, 1))
    noise /= max(noise.std(), 1e-6)
    t = np.clip((d + noise * FRAME_FADE_ROUGH * fade * 0.5) / fade, 0, 1)
    return t * t * (3 - 2 * t)  # smoothstep


FILL_ONLY_WHERE_NEEDED = True  # blend the low-res picture in only near drawing the scan lacks, not along every
# edge of the scan page (which brought the low-res picture's tinted background over clean scan)
BORDER_FIT_SIGMA = 0.01  # local-average radius for the border fit, as a fraction of the drawing's size
FILL_STEPS = ("border_fit",)  # which fill corrections run: border_fit, tones, continue, texture
last_fill_stats = {}
debug = {}  # intermediate images of the last extract() call, for review pages  # ΔE in the border band before and after border_fit, for reporting


def _delta_e(a, b, mask):
    la = cv2.cvtColor(a, cv2.COLOR_BGR2LAB).astype(np.float32)
    lb = cv2.cvtColor(b, cv2.COLOR_BGR2LAB).astype(np.float32)
    la[..., 0] *= 100 / 255
    lb[..., 0] *= 100 / 255
    return float(np.linalg.norm(la[mask] - lb[mask], axis=1).mean())


def _fit_to_border(fill, scan, band, apply_mask, sigma):
    """Lighten/recolour fill so its values in the border band equal the scan's: per BGR channel, the gain and
    offset (least squares) that map fill to scan, fitted on local averages (both blurred by sigma, so print dots,
    grain and slight misalignment don't count), applied to the fill's drawing."""
    fs = cv2.GaussianBlur(fill.astype(np.float32), (0, 0), sigma)
    ss = cv2.GaussianBlur(scan.astype(np.float32), (0, 0), sigma)
    out = fill.astype(np.float32)
    fitted = fs.copy()
    for c in range(3):
        a = np.vstack([fs[..., c][band], np.ones(band.sum())]).T
        gain, offset = np.linalg.lstsq(a, ss[..., c][band], rcond=None)[0]
        out[..., c][apply_mask] = out[..., c][apply_mask] * gain + offset
        fitted[..., c] = fs[..., c] * gain + offset
    out = np.clip(out, 0, 255).astype(np.uint8)
    u8 = lambda x: np.clip(x, 0, 255).astype(np.uint8)
    last_fill_stats.update(before=_delta_e(u8(fs), u8(ss), band), after=_delta_e(u8(fitted), u8(ss), band),
                           pixels=int(band.sum()))
    return out


def _match_tones(src, ref, overlap, apply_mask):
    """Map src's Lab channels onto ref's by histogram matching over overlap (where both have the drawing), for
    the pixels in apply_mask: the site's darker, more saturated tones take the scan's."""
    if overlap.sum() < 200:
        return src
    a = cv2.cvtColor(src, cv2.COLOR_BGR2LAB)
    b = cv2.cvtColor(ref, cv2.COLOR_BGR2LAB)
    out = a.copy()
    for c in range(3):
        sa = np.sort(a[..., c][overlap].ravel())
        sb = np.sort(b[..., c][overlap].ravel())
        q = np.linspace(0, 1, 256)
        lut = np.interp(np.arange(256), np.quantile(sa, q), np.quantile(sb, q))
        out[..., c][apply_mask] = lut[a[..., c][apply_mask]].round().astype(np.uint8)
    return cv2.cvtColor(out, cv2.COLOR_LAB2BGR)


def _add_texture(fill, scan, rect, valid, seam):
    """Give the fill the scan's fine texture (paper grain, print dots, wash granulation): the scan's detail layer,
    mirrored across the page edge into the missing area, strongest near the edge."""
    y0, y1, x0, x1 = rect
    inner = scan[y0:y1, x0:x1].astype(np.float32)
    h, w = fill.shape[:2]
    mirrored = cv2.copyMakeBorder(inner, y0, h - y1, x0, w - x1, cv2.BORDER_REFLECT_101)
    detail = mirrored - cv2.GaussianBlur(mirrored, (0, 0), TEXTURE_SIGMA)
    outside = cv2.distanceTransform((~valid).astype(np.uint8), cv2.DIST_L2, 5)
    strength = np.clip(1 - outside / (TEXTURE_REACH * seam), 0, 1) * (~valid)
    # only on drawn parts of the fill, paper stays clean
    drawn = np.clip((250 - fill.min(axis=2).astype(np.float32)) / 30, 0, 1)
    out = fill.astype(np.float32) + detail * (strength * drawn)[..., None]
    return np.clip(out, 0, 255).astype(np.uint8)


def _continue_border_colours(fill, scan, valid, ink, seam):
    """Correct fill so its colours continue those of the scan's pixels along the scan's edge: the Lab difference
    scan − fill, measured in a band just inside the edge where both have the drawing, is spread outward
    (normalised convolution) and added to the fill's drawing."""
    inside = cv2.distanceTransform(valid.astype(np.uint8), cv2.DIST_L2, 5)
    band = valid & (inside < seam) & ink & (scan.min(axis=2) < INK)
    if band.sum() < 50:
        return fill
    a = cv2.cvtColor(fill, cv2.COLOR_BGR2LAB).astype(np.float32)
    b = cv2.cvtColor(scan, cv2.COLOR_BGR2LAB).astype(np.float32)
    diff = (b - a) * band[..., None]
    sigma = seam
    weight = cv2.GaussianBlur(band.astype(np.float32), (0, 0), sigma)
    spread = cv2.GaussianBlur(diff, (0, 0), sigma) / np.maximum(weight, 1e-4)[..., None]
    # far from any measured border pixel, fall back to the band's mean difference
    mean = diff[band].mean(0)
    trust = np.clip(weight / 0.05, 0, 1)[..., None]
    spread = spread * trust + mean * (1 - trust)
    target = (fill.min(axis=2) < INK) & ~valid | ((fill.min(axis=2) < INK) & (inside < seam))
    out = a.copy()
    out[target] += spread[target]
    return cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)


def _match_colours(src, ref, src_mask, ref_mask, apply_mask=None):
    """Shift src's colours (Lab mean and spread inside src_mask) to those of ref inside ref_mask, for the pixels in
    apply_mask (default src_mask)."""
    a = cv2.cvtColor(src, cv2.COLOR_BGR2LAB).astype(np.float32)
    b = cv2.cvtColor(ref, cv2.COLOR_BGR2LAB).astype(np.float32)
    ma, sa = a[src_mask].mean(0), a[src_mask].std(0) + 1e-3
    mb, sb = b[ref_mask].mean(0), b[ref_mask].std(0) + 1e-3
    out = (a - ma) / sa * sb + mb
    keep = ~(src_mask if apply_mask is None else apply_mask)
    out[keep] = a[keep]
    return cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)


def extract(low, scan_path, h, fill=True, match_colours=False, low_up=None):
    """Return (high-res version of low, fraction filled from low), or None when the scan lacks too much of it or
    its drawing doesn't line up with low's. fill=False crops to what the scan has instead of filling the rest.
    low_up: low enlarged by an integer factor (e.g. Real-ESRGAN), used for the fill instead of low."""
    scan = flat_field(cv2.imread(str(scan_path)))
    sh, sw = scan.shape[:2]
    x0, y0, x1, y1 = _drawing_box(low)
    corners = cv2.transform(np.float32([[[x0, y0], [x1, y0], [x0, y1], [x1, y1]]]), h)[0]
    (cx0, cy0), (cx1, cy1) = corners.min(0), corners.max(0)
    size = max(cx1 - cx0, cy1 - cy0)
    pad = int(KEEP_MARGIN * size) + 2
    bx0, by0, bx1, by1 = int(cx0) - pad, int(cy0) - pad, int(cx1) + pad, int(cy1) + pad
    w, ht = bx1 - bx0, by1 - by0

    # the scan where it covers the box, else white; valid marks scan pixels
    crop = np.full((ht, w, 3), 255, np.uint8)
    valid = np.zeros((ht, w), bool)
    sx0, sy0, sx1, sy1 = max(bx0, 0), max(by0, 0), min(bx1, sw), min(by1, sh)
    crop[sy0 - by0:sy1 - by0, sx0 - bx0:sx1 - bx0] = _whiten(scan[sy0:sy1, sx0:sx1])
    valid[sy0 - by0:sy1 - by0, sx0 - bx0:sx1 - bx0] = True

    # the low-res drawing, warped onto the box: where ink belongs, and the fill
    shift = np.array([[1, 0, -bx0], [0, 1, -by0]], np.float64)
    hc = shift @ np.vstack([h, [0, 0, 1]])
    warped = cv2.warpAffine(low, hc, (w, ht), flags=cv2.INTER_CUBIC, borderValue=(255, 255, 255))
    ink = (warped.min(axis=2) < INK).astype(np.uint8)
    missing = (ink.astype(bool) & ~valid).sum() / max(ink.sum(), 1)
    if fill and missing > MAX_MISSING:
        return None
    scan_ink = ((crop.min(axis=2) < INK) & valid).astype(np.uint8)
    near = max(int(0.01 * size), 1) * 2 + 1
    near_scan = cv2.dilate(scan_ink, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (near, near))).astype(bool)
    site_ink = ink.astype(bool) & valid
    agreement = (site_ink & near_scan).sum() / max(site_ink.sum(), 1)
    if agreement < MIN_AGREEMENT:
        return None
    k = int(KEEP_MARGIN * size) * 2 + 1
    keep = cv2.dilate(ink, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))).astype(bool)
    if OBJECT_MASK != "margin":
        keep = _object_mask(crop, warped, valid, size)
    # fade, don't cut, outside the drawing: washes end softly
    feather = max(int((OBJECT_FEATHER if OBJECT_MASK != "margin" else KEEP_MARGIN) * size), 1) * 2 + 1
    weight = cv2.GaussianBlur(keep.astype(np.float32), (feather, feather), 0)[..., None]
    debug.update(before_erase=crop.copy(), erase_weight=weight[..., 0], valid=valid, site=warped)
    crop = (crop * weight + 255 * (1 - weight)).astype(np.uint8)
    crop = _deepen(_remove_show_through(crop, warped))
    if match_colours:
        crop = _match_colours(crop, warped, (crop.min(axis=2) < INK) & valid, ink.astype(bool))

    if not fill:
        ys, xs = np.nonzero(valid)
        crop = crop[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        missing = 0.0
    elif missing > 0:
        seam = max(int(SEAM * size), 1)
        if low_up is not None:
            k = low_up.shape[1] / low.shape[1]
            hu = hc @ np.diag([1 / k, 1 / k, 1])
            warped = cv2.warpAffine(low_up, hu, (w, ht), flags=cv2.INTER_AREA, borderValue=(255, 255, 255))
        elif FILL_SHARPEN:
            warped = _sharpen(warped, max(FILL_SHARPEN_SIGMA * size, 1), FILL_SHARPEN)
        both = ink.astype(bool) & valid & (crop.min(axis=2) < INK)
        drawn = warped.min(axis=2) < INK
        last_fill_stats.clear()
        if "border_fit" in FILL_STEPS:
            inside = cv2.distanceTransform(valid.astype(np.uint8), cv2.DIST_L2, 5)
            band = both & (inside < seam)
            if band.sum() > 100:
                warped = _fit_to_border(warped, crop, band, drawn, max(BORDER_FIT_SIGMA * size, 1))
        if "tones" in FILL_STEPS:
            warped = _match_tones(warped, crop, both, drawn)
        if "continue" in FILL_STEPS:
            warped = _continue_border_colours(warped, crop, valid, ink.astype(bool), seam)
        if "texture" in FILL_STEPS:
            warped = _add_texture(warped, crop, (sy0 - by0, sy1 - by0, sx0 - bx0, sx1 - bx0), valid, seam)
        inside = cv2.distanceTransform(valid.astype(np.uint8), cv2.DIST_L2, 5)
        debug.update(processed=crop.copy(), fill=warped.copy())
        weight = np.clip(inside / seam, 0, 1)
        if FILL_ONLY_WHERE_NEEDED:
            # blend only near drawing the scan lacks; elsewhere the scan (or, past its edge, white paper) stays
            # drawing past the scan's edge by more than the alignment tolerance: a few px of the low-res drawing
            # poking out (it is a slightly different print, xwz15's scarf) is not missing drawing
            outside = cv2.distanceTransform((~valid).astype(np.uint8), cv2.DIST_L2, 5)
            lacking = (ink.astype(bool) & (outside > OBJECT_BAND * size)).astype(np.uint8)
            near = cv2.distanceTransform(1 - lacking, cv2.DIST_L2, 5) < 2 * seam
            near = cv2.GaussianBlur(near.astype(np.float32), (0, 0), seam / 2)
            weight = weight * near + 1 - near
        weight = weight[..., None]
        crop = (crop * weight + warped * (1 - weight)).astype(np.uint8)
        debug.update(blended=crop.copy(), fill_weight=1 - weight[..., 0])
        if OBJECT_MASK != "margin":
            # cut the blend out once more: the seam carries the low-res picture's tinted background (JPEG halo)
            # in, also over scan that was already cut out. The drawing is keep where the scan exists, the
            # low-res silhouette where it doesn't
            k = np.where(valid, keep, debug["silhouette"].astype(bool)).astype(np.float32)
            k = cv2.GaussianBlur(k, (0, 0), max(OBJECT_FEATHER * size, 1))[..., None]
            crop = (crop * k + 255 * (1 - k)).astype(np.uint8)
    if FRAME_FADE and fill:
        fw = _frame_fade(low, hc, (ht, w), size)[..., None]
        crop = (crop * fw + 255 * (1 - fw)).astype(np.uint8)
    s = OUT_SIDE / max(crop.shape[:2])
    if s < 1:
        crop = cv2.resize(crop, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    if SHARPEN:
        crop = _sharpen(crop, SHARPEN_SIGMA, SHARPEN)
    if BLEED:
        crop = _bleed(crop, BLEED)
    return crop, float(missing)
