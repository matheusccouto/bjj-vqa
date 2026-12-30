# /// script
# requires-python = "==3.12.*"
# dependencies = ["pillow"]
# ///
"""Audit aggregate visual tells across a minimal-pair dataset.

Usage: uv run scripts/tell_audit.py [data_dir]   (default: data_pairs)
For each feature, prints how often the correct side is greater and the
share a model could score by always picking the greater (or smaller)
side, without understanding anything. A share near 50% is noise; a share
far from it is a tell the authoring process leaks. Measured 2026-12-30
on 102 pairs: file size predicts the correct side 88% of the time
(correct usually smaller, median -9.9%), while contrast, saturation,
and luminance each predict 62% with median relative differences under
1%, a direction consistency too small per item to exploit reliably.
Identical post-processing of both sides (Gaussian blur, downscale,
added noise) left the contrast tell unchanged, so it is content, not
encoding: the correct configuration usually makes contact and merges
shapes, while the wrong side opens a gap and adds edges.
"""

import json
import statistics
import sys
from pathlib import Path

from PIL import Image, ImageStat

PAIR_SIDES = 2


def features(path: Path) -> dict[str, float]:
    """Cheap global image statistics on a thumbnail."""
    with Image.open(path) as image:
        thumb = image.convert("RGB")
        thumb.thumbnail((512, 512))
        gray = thumb.convert("L")
        saturation = thumb.convert("HSV").getchannel("S")
        return {
            "file_size": float(path.stat().st_size),
            "luminance": ImageStat.Stat(gray).mean[0],
            "contrast": ImageStat.Stat(gray).stddev[0],
            "saturation": ImageStat.Stat(saturation).mean[0],
        }


def main() -> None:
    """Report per-feature correct-side predictability for the dataset."""
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "data_pairs")
    records = json.loads((root / "samples.json").read_text())
    pairs = [record for record in records if record.get("choices")]
    greater: dict[str, int] = {}
    relative: dict[str, list[float]] = {}
    for record in pairs:
        sides = {
            choice["id"]: features(root / choice["image"])
            for choice in record["choices"]
            if choice.get("image")
        }
        if len(sides) != PAIR_SIDES:
            continue
        correct_id = record["answer"].lower()
        wrong_id = "b" if correct_id == "a" else "a"
        for name, value in sides[correct_id].items():
            other = sides[wrong_id][name]
            greater[name] = greater.get(name, 0) + (value > other)
            if other:
                relative.setdefault(name, []).append((value - other) / other)
    total = len(pairs)
    for name in sorted(greater):
        count = greater[name]
        predictability = max(count, total - count) / total
        median = statistics.median(relative.get(name, [0.0])) * 100
        sys.stdout.write(
            f"{name}: correct greater {count}/{total}, "
            f"predictability {predictability:.3f}, "
            f"median relative difference {median:+.1f}%\n",
        )


if __name__ == "__main__":
    main()
