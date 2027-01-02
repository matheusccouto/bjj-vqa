"""CLI for validating and publishing the BJJ-VQA dataset."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import mimetypes
import re
import sys
import unicodedata
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from datasets import Dataset, DatasetDict
from huggingface_hub import CommitOperationAdd, HfApi, get_token
from huggingface_hub.utils import HfHubHTTPError
from PIL import Image, ImageChops
from pydantic import TypeAdapter, ValidationError

from bjj_vqa.schema import Choice, SampleRecord, Source, get_data_dir
from bjj_vqa.task import format_question


def _youtube_video_id(url: str) -> str | None:
    """Extract the YouTube video ID from common YouTube URL formats."""
    parsed = urlparse(url)
    host = parsed.netloc.lower().removeprefix("www.").removeprefix("m.")
    if host == "youtu.be":
        segment = parsed.path.strip("/").split("/", maxsplit=1)[0]
        return segment or None
    if host in {"youtube.com", "youtube-nocookie.com"}:
        ids = parse_qs(parsed.query).get("v", [])
        if ids:
            return ids[0]
        parts = [p for p in parsed.path.split("/") if p]
        match parts:
            case ["shorts" | "embed" | "live", video_id, *_]:
                return video_id
            case _:
                return None
    return None


def _source_timestamp(url: str) -> int | None:
    """Seconds named by a YouTube ``t=`` parameter, when present."""
    parsed = urlparse(url)
    values = parse_qs(parsed.query).get("t", []) or parse_qs(parsed.fragment).get(
        "t",
        [],
    )
    if not values:
        return None
    match = re.fullmatch(r"(?:(\d+)h)?(?:(\d+)m)?(\d+)s?", values[0])
    if match is None:
        return None
    hours, minutes, seconds = match.groups()
    return int(hours or 0) * 3600 + int(minutes or 0) * 60 + int(seconds)


def _image_to_data_uri(image_path: Path) -> str:
    """Encode an image file as a data URI for inspect-ai HF Community Evals."""
    # inspect-ai's hf/ loader passes `input_image` directly to ContentImage(image=...),
    # which expects a data URI or HTTP URL rather than a datasets.Image PIL object.
    mime = mimetypes.guess_type(image_path.name)[0] or "image/jpeg"
    encoded = base64.b64encode(image_path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def _no_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Build a JSON object, rejecting a repeated key instead of last-wins."""
    keys = [key for key, _ in pairs]
    if len(set(keys)) != len(keys):
        msg = f"duplicate key in JSON object: {sorted(keys)}"
        raise ValueError(msg)
    return dict(pairs)


def _load_json_list(path: Path) -> list[object]:
    """Read a JSON array from disk or exit with a clear error."""
    try:
        raw = json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=_no_duplicate_keys,
        )
    except ValueError as exc:
        sys.stderr.write(f"ERROR: invalid JSON in {path}: {exc}\n")
        sys.exit(1)
    except FileNotFoundError:
        sys.stderr.write(f"ERROR: file not found: {path}\n")
        sys.exit(1)

    if not isinstance(raw, list):
        sys.stderr.write(f"ERROR: expected JSON array in {path}\n")
        sys.exit(1)
    return TypeAdapter(list[object]).validate_python(raw)


# Smallest legitimate pair changes 0.8% of pixels; a re-encode of the same
# render changes ~0%. The floor only rejects pairs with no visible detail.
# Largest legitimate pair changes 9.6%; a regenerated composition measured
# 16.7% and carried a framing tell, so the ceiling rejects non-minimal pairs.
MIN_CHANGED_SHARE = 0.001
MAX_CHANGED_SHARE = 0.15
PIXEL_DIFF_THRESHOLD = 40

# Pair text must not name a side: "option A" or "the first image" answers
# the item without looking, and the no-image gate would only catch it after
# a paid model run. Limb sides ("your left hand") stay allowed.
SIDE_LEAK_RE = re.compile(
    r"\b(?:option|image|choice|photo|picture|configuration|side|panel|version|"
    r"variant)\s*[:\-#]?\s*\(?['\"]?\s*(?:[ab]|one|two|1|2|ii|i|left|right)\b"
    r"|\b(?:first|second|left|right|top|bottom|former|latter|upper|lower|"
    r"leftmost|rightmost|uppermost|lowermost|topmost|bottommost|earlier|"
    r"later|preceding|following|initial|final|previous|next)(?:\s+hand)?\s+"
    r"(?:image|option|choice|photo|picture|configuration|one|side|panel|"
    r"version|variant|answer)\b"
    r"|\b(?:1st|2nd)\s+(?:image|option|choice|photo|picture|"
    r"configuration|one|side|panel|version|variant)\b"
    r"|\b(?:above|below)\s+(?:image|option|choice|photo|picture|"
    r"configuration|one)\b"
    r"|\b(?:image|option|choice|photo|picture|configuration)\s+shown\s+"
    r"(?:above|below|earlier|later)\b"
    r"|\b(?:image|option|choice|photo|picture|configuration)\s+"
    r"(?:on|at|to)\s+(?:(?:the|your)\s+)?(?:left|right)\b"
    r"|\bone\s+(?:on|at|to)\s+(?:the\s+)?(?:left|right)\b"
    r"|\b(?:correct|right|better)\s+one\s+is\s+(?:the\s+)?"
    r"(?:first|second|left|right)\b"
    r"|\b(?:image|option|choice|photo|picture|configuration)\s+(?:above|below)\b"
    r"|\b(?:image|option|choice|photo|picture|configuration)\s+number\s+"
    r"(?:one|two|1|2)\b"
    r"|\b(?:answer|pick|choose|select)(?:\s+is)?\s*[:\-]?\s*\(?['\"]?\s*[ab]\b"
    r"|\b(?:first|second|initially|finally|earlier|later)\s+shown\b"
    r"|\bshown\s+(?:first|second|initially|finally|earlier|later)\b"
    r"|\b(?:pick|choose|select)\s+the\s+(?:first|second)\b"
    r"|\b(?:first|second)\s+of\s+the\s+two\b"
    r"|\bthe\s+(?-i:[AB])\s+(?:configuration|image|option|photo|picture|"
    r"choice|side|panel|version|variant|one)\b"
    r"|\b(?-i:[AB])\s+is\s+(?:the\s+)?(?:correct|right|better)\b"
    r"|\b(?:presented|displayed|listed)\s+(?:first|second)\b"
    r"|\b(?:first|second)\s+(?:presented|displayed|listed)\b"
    r"|\b(?:prefer|choose|pick|select|take|go\s+with)\s+(?:the\s+)?"
    r"(?:former|latter)\b"
    r"|\b(?:winning|chosen|preferred|selected|correct|better)\s+"
    r"(?:configuration|image|option|choice|photo|picture|one|side|panel|"
    r"version|variant)\b"
    r"|\b(?:first|second|former|latter)\s+is\s+(?:the\s+)?"
    r"(?:correct|right|better)\b"
    r"|\b(?:correct|better|right)\s+side\s+is\s+(?:the\s+)?"
    r"(?:left|right|first|second|(?-i:[AB]))\b"
    r"|\b(?:other|remaining)\s+(?:image|option|choice|photo|picture|"
    r"configuration|one)\s+is\s+(?:the\s+)?(?:correct|right|better)\b"
    r"|\b(?:first|second|left|right)\s+wins\b"
    r"|\b(?-i:[AB])\s+(?:side|panel|version|variant)\s+is\s+"
    r"(?:the\s+)?(?:correct|right|better)\b"
    r"|\b(?:prefer|take|go\s+with)\s+(?:the\s+)?(?:first|second)"
    r"(?:\s+(?:image|option|choice|photo|picture|configuration|one)\b"
    r"|\s*(?:[.!?,;:]|$))"
    r"|\b(?:prefer|take|go\s+with)\s+(?-i:[AB])\b"
    r"|\banswer(?:\s+is)?\s*[:\-]?\s*(?:the\s+)?"
    r"(?:first|second|former|latter)\b"
    r"|\b(?-i:[AB])\s+wins\b"
    r"|\b(?:correct|right|better)\s+(?:choice|option|answer|image|"
    r"configuration)\s+is\s+(?:the\s+)?(?-i:[AB])\b"
    r"|\b(?:option|image|choice|photo|picture|configuration|side|panel|"
    r"version|variant)\s+(?:alpha|beta)\b"
    r"|\b(?:alpha|beta)\s+(?:configuration|image|option|photo|picture|"
    r"choice|side|panel|version|variant|one)\b"
    r"|\b(?:answer|pick|choose|select|prefer|take|go\s+with)"
    r"(?:\s+is)?\s*[:\-]?\s*(?:the\s+)?(?:alpha|beta)\b"
    r"|\b(?:penultimate|foremost)\s+(?:image|option|choice|photo|"
    r"picture|configuration|one|side|panel|version|variant)\b"
    r"|\bsecond\s+to\s+last\s+(?:image|option|choice|photo|picture|"
    r"configuration|one|side|panel|version|variant)\b"
    r"|\b(?:superior|optimal|ideal|champion)\s+(?:configuration|image|"
    r"option|choice|photo|picture|one|side|panel|version|variant)\b"
    r"|\b(?:image|option|choice|photo|picture|configuration|one)\s+"
    r"(?:at|on)\s+(?:the\s+)?(?:top|bottom)\b"
    r"|\bone\s+(?:above|below)\b"
    r"|\bshown\s+(?:above|below)\b"
    r"|\b(?:choose|pick|select)\s+the\s+(?:left|right)\b"
    r"|\b(?:prefer|take|go\s+with)\s+the\s+(?:top|bottom|upper|lower)"
    r"\s*(?:[.!?,;:]|$)"
    r"|\b(?:last|opening|closing|antecedent|subsequent|north|south|east|west)\s+"
    r"(?:image|option|choice|photo|picture|configuration|one|side|panel|"
    r"version|variant)\b"
    r"|\b(?:first|last|earlier|later)\s+mentioned\s+"
    r"(?:image|option|choice|photo|picture|configuration|one|side|panel|"
    r"version|variant)\b"
    r"|\b(?:image|option|choice|photo|picture|configuration)\s+"
    r"(?:on|at|to)\s+(?:(?:the|your)\s+)?(?:north|south|east|west)\b"
    r"|\bone\s+(?:on|at|to)\s+(?:the\s+)?(?:north|south|east|west)\b"
    r"|\b(?:shown|presented|displayed|listed)\s+last\b"
    r"|\blast\s+(?:shown|presented|displayed|listed)\b"
    r"|\b(?:left|right)(?:\s+one)?\s+is\s+(?:the\s+)?"
    r"(?:correct|right|better)\b"
    r"|\b(?:stronger|proper|sound)\s+"
    r"(?:configuration|image|option|choice|photo|picture|one|side|panel|"
    r"version|variant)\b"
    r"|\b(?:primeira|segunda|ultima|última)\s+"
    r"(?:imagem|configuracao|configuração|opcao|opção|foto)\b"
    r"|\b(?:imagem|configuracao|configuração|opcao|opção|foto)\s+"
    r"(?:da\s+(?:esquerda|direita)|de\s+(?:cima|baixo)|[ab12])\b",
    re.IGNORECASE,
)
# A filename naming the verdict leaks wherever the dataset is browsed,
# even when the prompt itself only embeds pixels.
FILENAME_TELL_RE = re.compile(
    r"correct|wrong|answer|winning|chosen|preferred|selected"
    r"|(?<![a-z])(?:good|bad|better|worse|true|false|win|lose|winner|loser|previous|next|superior|optimal|champion|"
    r"best|worst|ideal|proper|right|left|yes|no|pass|fail|valid|invalid|"
    r"keep|drop)(?![a-z])",
    re.IGNORECASE,
)
# A filename naming an order or position ("first-image") leaks like a
# verdict word; a bare side letter ("pair-a", "choice-b") is just a label.
FILENAME_SIDE_RE = re.compile(
    r"\b(?:first|second|former|latter|one|two|1|2|top|bottom|upper|lower|alpha|beta|penultimate|last|opening|closing|north|south|east|west|antecedent|subsequent|primeira|segunda|ultima|esquerda|direita)\b"
    r"|\b(?:first|second|former|latter|upper|lower|top|bottom|leftmost|"
    r"rightmost|uppermost|lowermost|topmost|bottommost|earlier|later|"
    r"initial|final|previous|next|1st|2nd)(?:\s+hand)?\s+"
    r"(?:image|option|choice|photo|picture|configuration|one|side|panel|"
    r"version|variant)\b"
    r"|\b(?:image|option|choice|photo|picture|configuration)\s+"
    r"(?:on|at|to)\s+(?:the\s+)?(?:left|right)\b",
    re.IGNORECASE,
)
# Bare order words in metadata name a side; bare digits stay allowed
# there, since generator XMP carries version numbers like "1.1".
ORDER_WORD_RE = re.compile(
    r"\b(?:first|second|former|latter|one|two|top|bottom|alpha|beta|last|"
    r"opening|closing|north|south|east|west|antecedent|subsequent|primeira|"
    r"segunda|ultima|esquerda|direita)\b",
    re.IGNORECASE,
)
# A record id naming the verdict leaks wherever the dataset is browsed,
# like a filename does. "bad" stays out: a hex id can start with it.
ID_TELL_RE = re.compile(
    r"correct|wrong|answer|winning|chosen|preferred|selected"
    r"|(?<![a-z])(?:good|better|worse|true|false|win|lose|winner|loser|first|second|former|latter|one|two|top|bottom|upper|lower|alpha|beta|superior|optimal|champion|penultimate|last|opening|closing|north|south|east|west|antecedent|subsequent|primeira|segunda|ultima|esquerda|direita|"
    r"best|worst|ideal|proper|right|left|yes|no|pass|fail|valid|invalid|"
    r"keep|drop)(?![a-z])",
    re.IGNORECASE,
)


def _normalize_leak_text(text: str) -> str:
    """Fold fullwidth letters, drop zero-width marks, and space separators.

    Underscores and hyphens become spaces so "option_a", "first-image",
    and "left-hand image" read as the phrases they name.
    """
    folded = unicodedata.normalize("NFKC", text)
    # Cyrillic and Greek lookalikes read as the Latin letters they mimic,
    # so "option \u0410" and "corr\u0435ct" leak like the plain spelling.
    folded = folded.translate(
        str.maketrans(
            "\u0430\u0435\u043e\u0440\u0441\u0443\u0445"
            "\u0410\u0412\u0415\u041a\u041c\u041d\u041e\u0420\u0421\u0422\u0425"
            "\u03b1\u0391\u0392",
            "aeopcyxABEKMHOPCTXaAB",
        ),
    )
    folded = "".join(
        ch for ch in folded if ch not in "\u200b\u200c\u200d\ufeff\u00ad\u2060"
    )
    return folded.replace("_", " ").replace("-", " ")


def _pair_errors(record: SampleRecord, root_dir: Path) -> list[str]:
    """Check minimal-pair invariants for records with image choices.

    A pair is exactly two distinct images, no main image, and a context
    naming the perspective; anything else breaks double-hit scoring or
    leaks the answer outside the images.
    """
    choices = [c for c in record.choices if isinstance(c, Choice)]
    if not any(c.image is not None for c in choices):
        return []
    errors: list[str] = []
    pair_size = 2
    if len(choices) != pair_size or any(c.image is None for c in choices):
        errors.append(f"  {record.id}: minimal pair needs exactly two image choices")
        return errors
    if record.image is not None:
        errors.append(f"  {record.id}: minimal pair must not set a main image")
    if not (record.context or "").strip():
        errors.append(f"  {record.id}: minimal pair needs a context")
    errors.extend(_pair_leak_errors(record, choices))
    if [c.id for c in choices] != ["a", "b"]:
        errors.append(f"  {record.id}: minimal pair choice ids must be a, b")
    paths = [str(c.image) for c in choices]
    if Path(paths[0]).suffix != Path(paths[1]).suffix:
        errors.append(
            f"  {record.id}: minimal pair image extensions differ, a visual tell",
        )
    if len(set(paths)) != pair_size:
        errors.append(f"  {record.id}: minimal pair images must differ")
        return errors
    files = [root_dir / path for path in paths if (root_dir / path).is_file()]
    if len(files) == pair_size:
        errors.extend(_pair_image_errors(record.id, files[0], files[1]))
    return errors


def _pair_leak_errors(record: SampleRecord, choices: list[Choice]) -> list[str]:
    """Flag answer leaks in pair text, types, filenames, and the record id."""
    errors: list[str] = []
    # Types print in the prompt header, so a type naming the answer leaks
    # exactly like context text does.
    prompt_text = _normalize_leak_text(
        " ".join([record.context or "", record.question, *record.types]),
    )
    if SIDE_LEAK_RE.search(prompt_text) or FILENAME_TELL_RE.search(
        _normalize_leak_text(" ".join(record.types)),
    ):
        errors.append(
            f"  {record.id}: minimal pair text names a side, leaking the answer",
        )
    if any(
        c.image
        and (
            FILENAME_TELL_RE.search(_normalize_leak_text(c.image))
            or FILENAME_SIDE_RE.search(_normalize_leak_text(c.image))
        )
        for c in choices
    ):
        errors.append(
            f"  {record.id}: minimal pair image filename names the verdict",
        )
    if ID_TELL_RE.search(_normalize_leak_text(record.id)):
        errors.append(f"  {record.id}: minimal pair id names the verdict")
    # A type that is just a side or order word prints as "Type: First" in
    # the prompt, naming a side with no noun for the pattern to catch.
    side_words = {
        "a",
        "b",
        "first",
        "second",
        "left",
        "right",
        "top",
        "bottom",
        "former",
        "latter",
        "upper",
        "lower",
        "leftmost",
        "rightmost",
        "topmost",
        "bottommost",
        "earlier",
        "later",
        "previous",
        "next",
        "initial",
        "final",
        "preceding",
        "following",
        "one",
        "two",
        "alpha",
        "beta",
        "superior",
        "optimal",
        "champion",
        "penultimate",
        "foremost",
        "last",
        "opening",
        "closing",
        "north",
        "south",
        "east",
        "west",
        "antecedent",
        "subsequent",
        "primeira",
        "segunda",
        "ultima",
        "esquerda",
        "direita",
    }
    if any(value.strip().casefold() in side_words for value in record.types):
        errors.append(f"  {record.id}: minimal pair type names a side")
    return errors


def _pair_image_errors(
    record_id: str, first_path: Path, second_path: Path
) -> list[str]:
    """Check the two sides share an encoding and differ visibly."""
    errors: list[str] = []
    try:
        with Image.open(first_path) as first, Image.open(second_path) as second:
            errors.extend(_pair_decoded_errors(record_id, first, second))
            # Bytes past the container end decode invisibly and can carry
            # the verdict where no metadata check looks.
            if _has_trailing_bytes(first_path, first.format) or _has_trailing_bytes(
                second_path,
                second.format,
            ):
                errors.append(
                    f"  {record_id}: minimal pair image has bytes after the image data",
                )
    except OSError:
        errors.append(f"  {record_id}: minimal pair image does not decode")
    return errors


def _has_trailing_bytes(path: Path, image_format: str | None) -> bool:
    """Report bytes appended past the WebP, JPEG, or PNG container end.

    The container is walked, not searched: a fake end marker appended
    after the verdict, or a RIFF size inflated to cover appended bytes,
    must not make the verdict part of the image.
    """
    data = path.read_bytes()
    if image_format == "WEBP":
        return _webp_trailing(data)
    if image_format == "JPEG":
        return _jpeg_trailing(data)
    if image_format == "PNG":
        return _png_trailing(data)
    return False


def _webp_trailing(data: bytes) -> bool:
    riff_header = 8  # "RIFF" plus the little-endian size field
    if data[:4] != b"RIFF" or len(data) < riff_header:
        return False
    declared_end = int.from_bytes(data[4:8], "little") + riff_header
    if len(data) > declared_end:
        return True
    offset = 12  # RIFF header plus the "WEBP" form type
    while offset + riff_header <= declared_end:
        chunk_size = int.from_bytes(data[offset + 4 : offset + 8], "little")
        offset += riff_header + chunk_size + (chunk_size % 2)
    return offset != declared_end


def _png_trailing(data: bytes) -> bool:
    offset = 8  # PNG signature
    while offset + 8 <= len(data):
        chunk_size = int.from_bytes(data[offset : offset + 4], "big")
        chunk_end = offset + 8 + chunk_size + 4  # header, data, CRC
        if data[offset + 4 : offset + 8] == b"IEND":
            return len(data) > chunk_end
        offset = chunk_end
    return True


JPEG_MARKER_PREFIX = 0xFF
JPEG_EOI = 0xD9
JPEG_SOS = 0xDA
JPEG_RESTART_FIRST = 0xD0
JPEG_RESTART_LAST = 0xD7
JPEG_SOI = 0xD8
JPEG_TEM = 0x01


def _jpeg_trailing(data: bytes) -> bool:
    offset = 2  # SOI marker, already decoded by PIL
    while offset + 1 < len(data):
        if data[offset] != JPEG_MARKER_PREFIX:
            return True
        marker = data[offset + 1]
        if marker == JPEG_MARKER_PREFIX:  # fill byte before the marker
            offset += 1
            continue
        if marker == JPEG_EOI:
            return len(data) > offset + 2
        if marker == JPEG_TEM or JPEG_RESTART_FIRST <= marker <= JPEG_SOI:
            offset += 2
            continue
        segment_size = int.from_bytes(data[offset + 2 : offset + 4], "big")
        offset += 2 + segment_size
        if marker == JPEG_SOS:  # entropy-coded data follows the segment
            offset = _jpeg_entropy_end(data, offset)
    return True


def _jpeg_entropy_end(data: bytes, offset: int) -> int:
    """Offset of the marker ending one entropy-coded scan."""
    while offset + 1 < len(data):
        if data[offset] != JPEG_MARKER_PREFIX:
            offset += 1
            continue
        marker = data[offset + 1]
        if marker == 0x00 or JPEG_RESTART_FIRST <= marker <= JPEG_RESTART_LAST:
            offset += 2  # stuffed 0xFF byte or restart marker
            continue
        return offset
    return offset


def _pair_decoded_errors(
    record_id: str,
    first: Image.Image,
    second: Image.Image,
) -> list[str]:
    errors: list[str] = []
    if getattr(first, "n_frames", 1) > 1 or getattr(second, "n_frames", 1) > 1:
        # A second frame can carry the verdict or the changed detail where
        # the still-image checks never look.
        errors.append(f"  {record_id}: minimal pair image is animated")
    errors.extend(_pair_encoding_errors(record_id, first, second))
    metadata = (dict(first.info), dict(first.getexif()))
    if metadata != (dict(second.info), dict(second.getexif())):
        errors.append(
            f"  {record_id}: minimal pair image metadata differs, a visual tell",
        )
    # Identical metadata on both sides can still name the verdict.
    metadata_text = _normalize_leak_text(
        " ".join(
            f"{key} {value}"
            for part in metadata
            for key, value in part.items()
            if isinstance(value, (str, bytes))
        ),
    )
    if (
        SIDE_LEAK_RE.search(metadata_text)
        or FILENAME_TELL_RE.search(metadata_text)
        or ORDER_WORD_RE.search(metadata_text)
    ):
        errors.append(
            f"  {record_id}: minimal pair image metadata names the verdict",
        )
    if first.format != second.format:
        errors.append(
            f"  {record_id}: minimal pair image formats differ "
            f"({first.format} vs {second.format}), a visual tell",
        )
    if first.size != second.size:
        errors.append(
            f"  {record_id}: minimal pair image sizes differ "
            f"({first.size} vs {second.size}), a visual tell",
        )
    if first.mode != second.mode:
        errors.append(
            f"  {record_id}: minimal pair image modes differ "
            f"({first.mode} vs {second.mode}), a visual tell",
        )
    if first.size == second.size:
        share = _changed_share(first, second)
        if share < MIN_CHANGED_SHARE:
            errors.append(
                f"  {record_id}: minimal pair images are near-identical, "
                "no visible detail differs",
            )
        elif share > MAX_CHANGED_SHARE:
            errors.append(
                f"  {record_id}: minimal pair images differ in "
                f"{share:.1%} of pixels, not one detail",
            )
    return errors


def _pair_encoding_errors(
    record_id: str,
    first: Image.Image,
    second: Image.Image,
) -> list[str]:
    """Flag containers and transparency the pixel checks cannot see into."""
    errors: list[str] = []
    if first.format not in {"WEBP", "JPEG", "PNG"} or second.format not in {
        "WEBP",
        "JPEG",
        "PNG",
    }:
        # Only these containers are walked for appended bytes; a BMP or
        # TIFF side can carry the verdict past its pixel data unchecked.
        errors.append(
            f"  {record_id}: minimal pair image format is not WebP, JPEG, or PNG",
        )
    for image in (first, second):
        # Transparent pixels composite invisibly over the page, so a side
        # can hide part of the scene the RGB checks still measure.
        alpha = image.getchannel("A") if "A" in image.getbands() else None
        if image.info.get("transparency") is not None or (
            alpha is not None and any(alpha.histogram()[:-1])
        ):
            errors.append(
                f"  {record_id}: minimal pair image has transparent pixels",
            )
            break
    return errors


def _changed_share(first: Image.Image, second: Image.Image) -> float:
    """Share of pixels differing materially, as pair_diff.py measures it."""
    diff = ImageChops.difference(first.convert("RGB"), second.convert("RGB"))
    mask = diff.convert("L").point(
        lambda value: 255 if value > PIXEL_DIFF_THRESHOLD else 0,
    )
    return mask.histogram()[255] / (mask.width * mask.height)


def _reuse_errors(
    record: SampleRecord,
    root_dir: Path,
    seen: dict[str, str],
) -> list[str]:
    """Flag a pair image reused in another pair, which leaks its answer."""
    errors: list[str] = []
    for choice in record.choices:
        if isinstance(choice, str) or choice.image is None:
            continue
        path = root_dir / choice.image
        if not path.is_file():
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        owner = seen.setdefault(digest, record.id)
        if owner != record.id:
            errors.append(f"  {record.id}: pair image already used in {owner}")
    return errors


def _validate_records(
    raw_records: list[object],
    data_dir: Path,
) -> tuple[list[SampleRecord], list[str]]:
    """Validate sample records, unique IDs, and referenced image files."""
    if not raw_records:
        return [], ["  samples.json: must contain at least one record"]

    records: list[SampleRecord] = []
    errors: list[str] = []
    seen_ids: set[str] = set()
    pair_image_digests: dict[str, str] = {}
    pair_texts: dict[str, str] = {}
    root_dir = data_dir.resolve()

    for idx, raw in enumerate(raw_records, start=1):
        rid = str(raw.get("id", f"#{idx}")) if isinstance(raw, dict) else f"#{idx}"
        try:
            record = SampleRecord.model_validate(raw)
        except ValidationError as exc:
            errors.extend(
                f"  {rid}: {'.'.join(str(p) for p in err['loc']) or 'record'} - "
                f"{err['msg']}"
                for err in exc.errors()
            )
            continue

        if record.id in seen_ids:
            errors.append(f"  {record.id}: duplicate record id")
        seen_ids.add(record.id)

        images = [record.image] if record.image is not None else []
        images.extend(
            choice.image
            for choice in record.choices
            if not isinstance(choice, str) and choice.image is not None
        )
        for image in images:
            image_path = (root_dir / image).resolve()
            if not image_path.is_relative_to(root_dir) or not image_path.is_file():
                errors.append(f"  {record.id}: image file not found at {image}")
                continue
            try:
                with Image.open(image_path) as decoded:
                    decoded.load()
            except OSError:
                errors.append(f"  {record.id}: image does not decode at {image}")

        errors.extend(_pair_errors(record, root_dir))
        errors.extend(_reuse_errors(record, root_dir, pair_image_digests))
        if any(
            not isinstance(choice, str) and choice.image is not None
            for choice in record.choices
        ):
            # Same context and question as another pair double-counts one
            # item, however different the renders are. Case, punctuation,
            # and zero-width marks do not make it a different item.
            folded = _normalize_leak_text(
                f"{record.context or ''} {record.question}",
            ).casefold()
            text_key = " ".join(
                "".join(ch if ch.isalnum() else " " for ch in folded).split(),
            )
            owner = pair_texts.setdefault(text_key, record.id)
            if owner != record.id:
                errors.append(
                    f"  {record.id}: minimal pair text duplicates {owner}",
                )
        records.append(record)

    return records, errors


def _validate_sources(
    records: list[SampleRecord],
    data_dir: Path,
) -> tuple[list[Source], list[str]]:
    """Validate data/sources.json and ensure every sample is attributed."""
    raw_sources = _load_json_list(data_dir / "sources.json")
    sources: list[Source] = []
    errors: list[str] = []

    for idx, raw in enumerate(raw_sources, start=1):
        try:
            sources.append(Source.model_validate(raw))
        except ValidationError as exc:
            errors.append(f"  sources.json[{idx}]: {exc}")

    source_video_ids = {_youtube_video_id(s.url) for s in sources}
    source_urls = {s.url for s in sources}
    if len(source_urls) != len(sources) or len(source_video_ids - {None}) != sum(
        1 for s in sources if _youtube_video_id(s.url) is not None
    ):
        # Two entries for one video can disagree on creator or license,
        # leaving attribution ambiguous.
        errors.append("  sources.json: duplicate source entry")

    for record in records:
        # A timestamp disagreeing with the source URL points attribution
        # and frame checks at the wrong moment of the video.
        named = _source_timestamp(record.source)
        if named is not None and named != record.timestamp:
            errors.append(
                f"  {record.id}: timestamp {record.timestamp} disagrees "
                f"with source t={named}s",
            )
        vid = _youtube_video_id(record.source)
        if vid is not None and named is None:
            # No readable t= leaves the claimed moment unverifiable, so
            # attribution can point at any frame of the video.
            errors.append(
                f"  {record.id}: source URL must name a readable t= timestamp",
            )
        if vid is not None:
            if vid not in source_video_ids:
                errors.append(
                    f"  {record.id}: source video '{vid}' missing from sources.json",
                )
        elif record.source not in source_urls:
            errors.append(
                f"  {record.id}: source '{record.source}' missing from sources.json",
            )

    return sources, errors


def validate(data_dir: Path | None = None) -> list[SampleRecord]:
    """Validate samples.json, image paths, and sources.json."""
    resolved_dir = get_data_dir(data_dir)
    raw_records = _load_json_list(resolved_dir / "samples.json")
    records, errors = _validate_records(raw_records, resolved_dir)
    sources, source_errors = _validate_sources(records, resolved_dir)
    errors.extend(source_errors)

    if errors:
        sys.stderr.write(f"Validation failed ({len(errors)} errors):\n")
        for err in errors:
            sys.stderr.write(f"{err}\n")
        sys.exit(1)

    sys.stdout.write(
        f"OK: {len(records)} records valid, {len(sources)} sources verified\n",
    )
    return records


def publish(repo: str, tag: str, data_dir: Path | None = None) -> None:
    """Validate and push the dataset, eval.yaml, sources.json, and tag to HF Hub."""
    token = get_token()
    if token is None:
        sys.stderr.write(
            "ERROR: Hugging Face token not found (run `hf auth login` or set HF_TOKEN)"
            "\n",
        )
        sys.exit(1)

    resolved_dir = get_data_dir(data_dir)
    records = validate(data_dir=resolved_dir)
    if any(
        not isinstance(answer_choice, str)
        for record in records
        for answer_choice in record.choices
    ):
        sys.stderr.write("ERROR: publishing structured choices is not supported\n")
        sys.exit(1)

    rows = [
        {
            **r.model_dump(),
            "question": format_question(r),
            "image": (
                _image_to_data_uri(resolved_dir / r.image)
                if r.image is not None
                else None
            ),
        }
        for r in records
    ]
    dataset = Dataset.from_list(rows)

    try:
        DatasetDict({"test": dataset}).push_to_hub(
            repo_id=repo,
            token=token,
            commit_message=f"Release {tag}",
        )
        api = HfApi(token=token)
        operations = [
            CommitOperationAdd(
                path_in_repo="data/sources.json",
                path_or_fileobj=resolved_dir / "sources.json",
            ),
        ]
        for filename in ("eval.yaml", "README.md"):
            candidate = resolved_dir.parent / filename
            if candidate.is_file():
                operations.append(
                    CommitOperationAdd(
                        path_in_repo=filename,
                        path_or_fileobj=candidate,
                    ),
                )
        api.create_commit(
            repo_id=repo,
            repo_type="dataset",
            operations=operations,
            commit_message=f"Sync metadata for {tag}",
        )
        api.create_tag(repo_id=repo, tag=tag, repo_type="dataset", exist_ok=True)
    except HfHubHTTPError as exc:
        sys.stderr.write(f"ERROR: failed to push to Hugging Face Hub: {exc}\n")
        sys.exit(1)

    sys.stdout.write(
        f"Published {len(records)} records to https://huggingface.co/datasets/{repo}\n",
    )


def main(argv: list[str] | None = None) -> None:
    """Run the BJJ-VQA CLI."""
    parser = argparse.ArgumentParser(prog="bjj-vqa", description="BJJ-VQA dataset CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate_cmd = subparsers.add_parser(
        "validate",
        help="Validate samples.json, images, and sources.json",
    )
    validate_cmd.add_argument("--data-dir", type=Path, help="Path to data directory")

    publish_cmd = subparsers.add_parser(
        "publish",
        help="Publish dataset to Hugging Face Hub",
    )
    publish_cmd.add_argument("--repo", required=True, help="Target HF dataset repo")
    publish_cmd.add_argument("--tag", required=True, help="Release tag")
    publish_cmd.add_argument("--data-dir", type=Path, help="Path to data directory")

    args = parser.parse_args(argv)
    if args.command == "validate":
        validate(data_dir=args.data_dir)
    elif args.command == "publish":
        publish(repo=args.repo, tag=args.tag, data_dir=args.data_dir)
