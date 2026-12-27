# /// script
# requires-python = "==3.12.*"
# dependencies = ["pillow"]
# ///
"""Overlay a 0-1000 coordinate grid (lines every 100, labeled) on renders.

Usage: uv run scripts/trace_grid.py <render>...
Writes <stem>-grid.png beside each render. A fresh agent reads joint
coordinates off the grid for the manual skeleton trace in step 3.
"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

for path in sys.argv[1:]:
    image = Image.open(path).convert("RGB")
    width, height = image.size
    draw = ImageDraw.Draw(image, "RGBA")
    try:
        font = ImageFont.load_default(size=28)
    except TypeError:
        font = ImageFont.load_default()
    for step in range(0, 1001, 100):
        x = step / 1000 * width
        y = step / 1000 * height
        draw.line([(x, 0), (x, height)], fill=(0, 0, 0, 110), width=2)
        draw.line([(0, y), (width, y)], fill=(0, 0, 0, 110), width=2)
        draw.text((x + 4, 4), str(step), fill=(0, 0, 0), font=font)
        draw.text((4, y + 4), str(step), fill=(0, 0, 0), font=font)
    out = Path(path).with_name(f"{Path(path).stem}-grid.png")
    image.save(out)
    sys.stdout.write(f"{out}\n")
