# /// script
# requires-python = "==3.12.*"
# dependencies = ["onnxruntime", "opencv-contrib-python", "numpy"]
# ///
"""Pose-detection backpressure for mannequin renders.

Runs YOLO11m-pose (official ONNX weights, CPU, hand-written pre/post
processing) on each render, writes a skeleton overlay next to it as
`<stem>-pose.png`, and prints the detected person count with box and
keypoint confidence summaries. Weights download once from the Ultralytics
assets release into ~/.cache/bjj-vqa-pose. Weights are AGPL-3.0.

Chosen by benchmark on the 15 pilot renders (2026-12-26), persons==2 count:
YOLO11m-pose 12/15 at conf 0.25, RTMPose Body performance 10/15, RTMPose
balanced and Wholebody/DWPose 9/15, MediaPipe PoseLandmarker heavy 7/15.

Exit code is 1 when any image does not yield exactly two persons. That is a
flag to inspect, not proof of bad anatomy: entangled ground poses can hide an
athlete from the detector, and a clean count can still hide a wrong limb.
Read the overlay against the render and audit the skeleton chains by eye.

Usage: uv run scripts/pose_check.py render.webp [more.webp ...]
"""

import sys
import urllib.request
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort

MODEL_URL = (
    "https://github.com/ultralytics/assets/releases/download/v8.4.0/yolo11m-pose.onnx"
)
MODEL_PATH = Path.home() / ".cache" / "bjj-vqa-pose" / "yolo11m-pose.onnx"
EXPECTED_PERSONS = 2
CONF_THRESHOLD = 0.25
IOU_THRESHOLD = 0.7
KEYPOINT_DRAW_THRESHOLD = 0.3
INPUT_SIZE = 640
KEYPOINT_COUNT = 17
SKELETON = [
    (5, 6),
    (5, 7),
    (7, 9),
    (6, 8),
    (8, 10),
    (5, 11),
    (6, 12),
    (11, 12),
    (11, 13),
    (13, 15),
    (12, 14),
    (14, 16),
    (0, 5),
    (0, 6),
]
COLORS = [(255, 200, 0), (0, 200, 255), (0, 255, 0), (255, 0, 255)]


def letterbox(image: np.ndarray) -> tuple[np.ndarray, float, int, int]:
    """Resize into a square canvas, returning blob, scale, and padding."""
    height, width = image.shape[:2]
    scale = min(INPUT_SIZE / height, INPUT_SIZE / width)
    new_width, new_height = round(width * scale), round(height * scale)
    resized = cv2.resize(image, (new_width, new_height), interpolation=cv2.INTER_LINEAR)
    canvas = np.full((INPUT_SIZE, INPUT_SIZE, 3), 114, dtype=np.uint8)
    pad_x = (INPUT_SIZE - new_width) // 2
    pad_y = (INPUT_SIZE - new_height) // 2
    canvas[pad_y : pad_y + new_height, pad_x : pad_x + new_width] = resized
    blob = canvas[:, :, ::-1].transpose(2, 0, 1).astype(np.float32) / 255.0
    return blob[None], scale, pad_x, pad_y


def nms(boxes: np.ndarray, scores: np.ndarray) -> list[int]:
    """Greedy non-maximum suppression by box IoU."""
    order = scores.argsort()[::-1]
    keep = []
    while len(order):
        index = order[0]
        keep.append(int(index))
        if len(order) == 1:
            break
        rest = order[1:]
        inter_x1 = np.maximum(boxes[index, 0], boxes[rest, 0])
        inter_y1 = np.maximum(boxes[index, 1], boxes[rest, 1])
        inter_x2 = np.minimum(boxes[index, 2], boxes[rest, 2])
        inter_y2 = np.minimum(boxes[index, 3], boxes[rest, 3])
        inter = np.maximum(0, inter_x2 - inter_x1) * np.maximum(0, inter_y2 - inter_y1)
        area_index = (boxes[index, 2] - boxes[index, 0]) * (
            boxes[index, 3] - boxes[index, 1]
        )
        area_rest = (boxes[rest, 2] - boxes[rest, 0]) * (
            boxes[rest, 3] - boxes[rest, 1]
        )
        iou = inter / (area_index + area_rest - inter + 1e-9)
        order = rest[iou <= IOU_THRESHOLD]
    return keep


def detect(session: ort.InferenceSession, image: np.ndarray) -> list[dict]:
    """Detect persons with boxes and 17 keypoints each."""
    blob, scale, pad_x, pad_y = letterbox(image)
    output = session.run(None, {session.get_inputs()[0].name: blob})[0][0]
    predictions = output.T
    predictions = predictions[predictions[:, 4] >= CONF_THRESHOLD]
    if len(predictions) == 0:
        return []
    boxes = np.empty((len(predictions), 4), dtype=np.float32)
    boxes[:, 0] = (predictions[:, 0] - predictions[:, 2] / 2 - pad_x) / scale
    boxes[:, 1] = (predictions[:, 1] - predictions[:, 3] / 2 - pad_y) / scale
    boxes[:, 2] = (predictions[:, 0] + predictions[:, 2] / 2 - pad_x) / scale
    boxes[:, 3] = (predictions[:, 1] + predictions[:, 3] / 2 - pad_y) / scale
    persons = []
    for index in nms(boxes, predictions[:, 4]):
        keypoints = predictions[index, 5:].reshape(KEYPOINT_COUNT, 3).copy()
        keypoints[:, 0] = (keypoints[:, 0] - pad_x) / scale
        keypoints[:, 1] = (keypoints[:, 1] - pad_y) / scale
        persons.append(
            {
                "box": boxes[index],
                "box_conf": float(predictions[index, 4]),
                "keypoints": keypoints,
            }
        )
    return persons


def draw(image: np.ndarray, persons: list[dict]) -> np.ndarray:
    """Draw boxes, skeleton lines, and keypoints over the render."""
    overlay = image.copy()
    for person_index, person in enumerate(persons):
        color = COLORS[person_index % len(COLORS)]
        keypoints = person["keypoints"]
        for start, end in SKELETON:
            if (
                keypoints[start, 2] > KEYPOINT_DRAW_THRESHOLD
                and keypoints[end, 2] > KEYPOINT_DRAW_THRESHOLD
            ):
                cv2.line(
                    overlay,
                    tuple(keypoints[start, :2].astype(int)),
                    tuple(keypoints[end, :2].astype(int)),
                    color,
                    3,
                )
        for x, y, conf in keypoints:
            if conf > KEYPOINT_DRAW_THRESHOLD:
                cv2.circle(overlay, (int(x), int(y)), 6, color, -1)
        x1, y1, x2, y2 = (int(value) for value in person["box"])
        cv2.rectangle(overlay, (x1, y1), (x2, y2), color, 2)
        cv2.putText(
            overlay,
            f"{person['box_conf']:.2f}",
            (x1, max(y1 - 8, 20)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.9,
            color,
            2,
        )
    return overlay


def load_session() -> ort.InferenceSession:
    """Download the weights once, then open a CPU inference session."""
    if not MODEL_PATH.exists():
        MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
    return ort.InferenceSession(str(MODEL_PATH), providers=["CPUExecutionProvider"])


def main() -> int:
    """Check each render, write skeleton overlays, return 1 on any flag."""
    session = load_session()
    flagged = 0
    for path in sys.argv[1:]:
        image = cv2.imread(path)
        if image is None:
            sys.stdout.write(f"{path}: unreadable\n")
            flagged += 1
            continue
        persons = detect(session, image)
        out = Path(path).with_name(f"{Path(path).stem}-pose.png")
        cv2.imwrite(str(out), draw(image, persons))
        sys.stdout.write(f"{Path(path).stem}: persons={len(persons)} overlay={out}\n")
        for index, person in enumerate(persons):
            keypoint_conf = person["keypoints"][:, 2]
            sys.stdout.write(
                f"  person{index} box_conf={person['box_conf']:.2f} "
                f"keypoint_mean={float(keypoint_conf.mean()):.2f} "
                f"keypoint_min={float(keypoint_conf.min()):.2f}\n"
            )
        if len(persons) != EXPECTED_PERSONS:
            flagged += 1
    return 1 if flagged else 0


if __name__ == "__main__":
    sys.exit(main())
