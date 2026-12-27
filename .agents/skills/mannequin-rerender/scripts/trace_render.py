# /// script
# requires-python = "==3.12.*"
# dependencies = ["pillow"]
# ///
"""Render a manual skeleton trace over a render.

Magenta on the red athlete, cyan on the blue athlete.

Usage: uv run scripts/trace_render.py <render> <trace.json>
The trace JSON holds joints_red and joints_blue objects mapping joint
names (head_center, neck, shoulder_l, elbow_l, wrist_l, hip_l, knee_l,
ankle_l, and the _r counterparts) to [x, y] in 0-1000 grid units or
null for an occluded joint. Writes <stem>-trace.png beside the render.
"""

import itertools
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

CHAINS = [
    ["neck", "shoulder_l", "elbow_l", "wrist_l"],
    ["neck", "shoulder_r", "elbow_r", "wrist_r"],
    ["neck", "hip_l", "knee_l", "ankle_l"],
    ["neck", "hip_r", "knee_r", "ankle_r"],
    ["head_center", "neck"],
]


def main() -> None:
    """Draw the trace chains and joint dots over the render."""
    render_path, trace_path = sys.argv[1], sys.argv[2]
    trace = json.loads(Path(trace_path).read_text())
    image = Image.open(render_path).convert("RGB")
    width, height = image.size
    draw = ImageDraw.Draw(image)
    for joints, color in [
        (trace["joints_red"], (255, 0, 255)),
        (trace["joints_blue"], (0, 220, 255)),
    ]:

        def point(name: str, joints: dict = joints) -> tuple[float, float] | None:
            value = joints.get(name)
            if value is None:
                return None
            return (value[0] / 1000 * width, value[1] / 1000 * height)

        for chain in CHAINS:
            points = [point(name) for name in chain]
            for start, end in itertools.pairwise(points):
                if start and end:
                    draw.line([start, end], fill=color, width=8)
        for name in joints:
            center = point(name)
            if center:
                radius = 14
                draw.ellipse(
                    [
                        center[0] - radius,
                        center[1] - radius,
                        center[0] + radius,
                        center[1] + radius,
                    ],
                    fill=color,
                )
    out = Path(render_path).with_name(f"{Path(render_path).stem}-trace.png")
    image.save(out)
    sys.stdout.write(f"{out}\n")


if __name__ == "__main__":
    main()
