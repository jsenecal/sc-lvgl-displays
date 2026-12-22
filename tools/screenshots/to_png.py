"""Convert the host program's BMP snapshots to PNG.

Usage: to_png.py <snapshot dir> <output dir> <pages.txt>. Exits non-zero if a page listed in
pages.txt has no snapshot.
"""

from pathlib import Path
import sys

from PIL import Image


def main():
    shots, out, pages_file = (Path(a) for a in sys.argv[1:4])
    pages = [p for p in pages_file.read_text(encoding="utf-8").split() if p]
    missing = []
    for page in pages:
        bmp = shots / f"{page}.bmp"
        if not bmp.exists():
            missing.append(page)
            continue
        png = out / f"{page}.png"
        with Image.open(bmp) as img:
            img.convert("RGB").save(png, optimize=True)
            print(f"{png} {img.size[0]}x{img.size[1]}")
    if missing:
        print(f"no snapshot for: {', '.join(missing)}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
