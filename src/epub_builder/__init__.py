"""Shared code for building reading epubs in Chinese: zhuyin, vertical layout, figures, pandoc."""
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
ASSETS = PACKAGE_DIR / "assets"
REPO_DIR = PACKAGE_DIR.parents[1]
BOOKS_DIR = REPO_DIR.parents[1] / "books"  # ~/Documents/Chinese/books, the copies to upload
COVER_SIZE = (1480, 2048)  # px, as 巧克力冒險工廠's cover; the default for covers we make
