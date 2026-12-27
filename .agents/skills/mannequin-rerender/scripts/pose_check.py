# /// script
# requires-python = "==3.12.*"
# dependencies = ["rtmlib", "onnxruntime", "opencv-contrib-python", "numpy"]
# ///
"""Pose-detection backpressure for mannequin renders.

Runs RTMPose (YOLOX HumanArt detector + RTMPose-m, ONNX, CPU) on each render,
writes a skeleton overlay next to it as `<stem>-pose.png`, and prints the
detected person count with per-person keypoint score summaries.

Exit code is 1 when any image does not yield exactly two persons. That is a
flag to inspect, not proof of bad anatomy: entangled ground poses can hide an
athlete from the detector, and a clean count can still hide a wrong limb.
Read the overlay against the render and audit the skeleton chains by eye.

Usage: uv run scripts/pose_check.py render.webp [more.webp ...]
Models download once from OpenMMLab into ~/.cache/rtmlib.
"""

import json
import sys
from pathlib import Path

import cv2
from rtmlib import Body, draw_skeleton

EXPECTED_PERSONS = 2
LOW_SCORE = 0.5
KEYPOINTS = [
    "nose",
    "l_eye",
    "r_eye",
    "l_ear",
    "r_ear",
    "l_shoulder",
    "r_shoulder",
    "l_elbow",
    "r_elbow",
    "l_wrist",
    "r_wrist",
    "l_hip",
    "r_hip",
    "l_knee",
    "r_knee",
    "l_ankle",
    "r_ankle",
]


def main() -> int:
    """Check each render, write skeleton overlays, return 1 on any flag."""
    body = Body(mode="balanced", backend="onnxruntime", device="cpu")
    flagged = 0
    for path in sys.argv[1:]:
        image = cv2.imread(path)
        if image is None:
            sys.stdout.write(f"{path}: unreadable\n")
            flagged += 1
            continue
        keypoints, scores = body(image)
        overlay = draw_skeleton(image.copy(), keypoints, scores, kpt_thr=0.3)
        out = Path(path).with_name(f"{Path(path).stem}-pose.png")
        cv2.imwrite(str(out), overlay)
        sys.stdout.write(f"{Path(path).stem}: persons={len(keypoints)} overlay={out}\n")
        for index, person_scores in enumerate(scores):
            low = {
                KEYPOINTS[j]: round(float(person_scores[j]), 2)
                for j in range(len(KEYPOINTS))
                if person_scores[j] < LOW_SCORE
            }
            sys.stdout.write(
                f"  person{index} mean={float(person_scores.mean()):.2f} "
                f"min={float(person_scores.min()):.2f} low={json.dumps(low)}\n"
            )
        if len(keypoints) != EXPECTED_PERSONS:
            flagged += 1
    return 1 if flagged else 0


if __name__ == "__main__":
    sys.exit(main())
