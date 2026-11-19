"""AI upscaling with Real-ESRGAN (realesrgan-ncnn-vulkan, vendor/realesrgan/, git-ignored; GitHub release
v0.2.5.0). The general model keeps watercolour texture; the anime one flattens it."""
import subprocess
import tempfile
from pathlib import Path

import cv2

from .. import REPO_DIR

BINARY = REPO_DIR / "vendor" / "realesrgan" / "realesrgan-ncnn-vulkan"
MODEL = "realesrgan-x4plus"
FACTOR = 4


def upscale(path, cache_dir):
    """Return the image at path enlarged FACTOR× (BGR), cached as cache_dir/<stem>.png."""
    cache_dir = Path(cache_dir)
    target = cache_dir / f"{Path(path).stem}.png"
    if not target.exists():
        if not BINARY.exists():
            raise SystemExit(f"Real-ESRGAN not found at {BINARY}; see this module's docstring")
        cache_dir.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "in.png"
            cv2.imwrite(str(source), cv2.imread(str(path)))  # a clean input; ERASE etc. applied by the caller
            subprocess.run([str(BINARY), "-i", str(source), "-o", str(target), "-n", MODEL, "-s", str(FACTOR)],
                           check=True, capture_output=True, cwd=BINARY.parent)
    return cv2.imread(str(target))
