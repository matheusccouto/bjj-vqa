# /// script
# requires-python = "==3.12.*"
# dependencies = ["pillow"]
# ///
"""Measure how much of the frame changes between the two sides of a pair.

Usage: uv run scripts/pair_diff.py <side-a> <side-b>
Prints the share of pixels that change materially and the bounding box of
the change in 0-1000 grid units. A minimal pair concentrates the change in
the region of the chosen detail; a large share or a frame-wide box means
the composition moved and the item is not minimal, whatever the renders
look like side by side. First five pairs measured 2026-12-27: edited
pairs 2.8-6.5%, a hip-height edit 9.6%, a regenerated composition 16.7%.
"""

import sys
from pathlib import Path

from PIL import Image, ImageChops

THRESHOLD = 40


def main() -> None:
    """Report changed-pixel share and bounding box for one pair."""
    first_path, second_path = sys.argv[1], sys.argv[2]
    with Image.open(first_path) as first, Image.open(second_path) as second:
        if first.size != second.size:
            sys.exit(f"sizes differ: {first.size} vs {second.size}")
        diff = ImageChops.difference(first.convert("RGB"), second.convert("RGB"))
    mask = diff.convert("L").point(lambda value: 255 if value > THRESHOLD else 0)
    width, height = mask.size
    changed = mask.histogram()[255]
    box = mask.getbbox()
    share = changed / (width * height) * 100
    if box is None:
        sys.stdout.write(f"{Path(first_path).name}: identical\n")
        return
    left, upper, right, lower = box
    sys.stdout.write(
        f"{Path(first_path).stem} vs {Path(second_path).stem}: "
        f"{share:.1f}% changed, bbox x {left / width * 1000:.0f}-"
        f"{right / width * 1000:.0f}, y {upper / height * 1000:.0f}-"
        f"{lower / height * 1000:.0f}\n",
    )


if __name__ == "__main__":
    main()
