"""Public contract tests for the bjj-vqa CLI."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import TYPE_CHECKING, Any
from unittest.mock import MagicMock, patch

import pytest
from PIL import Image

from bjj_vqa.cli import main, publish, validate
from bjj_vqa.schema import SampleRecord
from bjj_vqa.task import format_question

if TYPE_CHECKING:
    from collections.abc import Callable

    from datasets import DatasetDict

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def _copy_fixtures(tmp_path: Path) -> Path:
    data_dir = tmp_path / "data"
    shutil.copytree(FIXTURES_DIR, data_dir)
    return data_dir


def _mutate_first_sample(data_dir: Path, **updates: object) -> None:
    path = data_dir / "samples.json"
    samples = json.loads(path.read_text(encoding="utf-8"))
    samples[0].update(updates)
    path.write_text(json.dumps(samples), encoding="utf-8")


def _duplicate_first_sample(data_dir: Path) -> None:
    path = data_dir / "samples.json"
    samples = json.loads(path.read_text(encoding="utf-8"))
    samples.append(dict(samples[0]))
    path.write_text(json.dumps(samples), encoding="utf-8")


def _clear_samples(data_dir: Path) -> None:
    (data_dir / "samples.json").write_text("[]", encoding="utf-8")


def _pair_mutation(**updates: object) -> Callable[[Path], None]:
    """Mutate the first sample into a minimal pair, then apply updates."""
    pair = {
        "image": None,
        "context": "You are the red athlete.",
        "choices": [
            {"id": "a", "correct": True, "image": "images/00001.jpg"},
            {"id": "b", "correct": False, "image": "images/00002.jpg"},
        ],
        "answer": "A",
    }
    pair.update(updates)
    return lambda d: _mutate_first_sample(d, **pair)


def _mismatched_size_pair(data_dir: Path) -> None:
    Image.new("RGB", (20, 10)).save(data_dir / "images" / "00003.jpg")
    _pair_mutation(
        choices=[
            {"id": "a", "correct": True, "image": "images/00001.jpg"},
            {"id": "b", "correct": False, "image": "images/00003.jpg"},
        ],
    )(data_dir)


def _reused_pair_image(data_dir: Path) -> None:
    _pair_mutation()(data_dir)
    path = data_dir / "samples.json"
    samples = json.loads(path.read_text(encoding="utf-8"))
    twin = dict(samples[0])
    twin["id"] = "pair-twin"
    samples.append(twin)
    path.write_text(json.dumps(samples), encoding="utf-8")


def _byte_identical_pair(data_dir: Path) -> None:
    shutil.copyfile(
        data_dir / "images" / "00001.jpg",
        data_dir / "images" / "00003.jpg",
    )
    _pair_mutation(
        choices=[
            {"id": "a", "correct": True, "image": "images/00001.jpg"},
            {"id": "b", "correct": False, "image": "images/00003.jpg"},
        ],
    )(data_dir)


def _near_identical_pair(data_dir: Path) -> None:
    """Re-encode side A as side B: bytes differ, no visible detail does."""
    with Image.open(data_dir / "images" / "00001.jpg") as image:
        image.save(data_dir / "images" / "00003.jpg", quality=40)
    _pair_mutation(
        choices=[
            {"id": "a", "correct": True, "image": "images/00001.jpg"},
            {"id": "b", "correct": False, "image": "images/00003.jpg"},
        ],
    )(data_dir)


def _mismatched_format_pair(data_dir: Path) -> None:
    with Image.open(data_dir / "images" / "00002.jpg") as image:
        image.save(data_dir / "images" / "00003.png")
    _pair_mutation(
        choices=[
            {"id": "a", "correct": True, "image": "images/00001.jpg"},
            {"id": "b", "correct": False, "image": "images/00003.png"},
        ],
    )(data_dir)


def _metadata_tell_pair(data_dir: Path) -> None:
    """Plant a verdict in one side's EXIF; pixels and format stay clean."""
    _pair_mutation()(data_dir)
    path = data_dir / "images" / "00001.jpg"
    with Image.open(path) as image:
        exif = image.getexif()
        exif[0x010E] = "correct side, hand posted"
        image.save(path, exif=exif)


def _filename_tell_pair(data_dir: Path) -> None:
    shutil.copyfile(
        data_dir / "images" / "00001.jpg",
        data_dir / "images" / "correct.jpg",
    )
    shutil.copyfile(
        data_dir / "images" / "00002.jpg",
        data_dir / "images" / "wrong.jpg",
    )
    _pair_mutation(
        choices=[
            {"id": "a", "correct": True, "image": "images/correct.jpg"},
            {"id": "b", "correct": False, "image": "images/wrong.jpg"},
        ],
    )(data_dir)


def _unrelated_pair(data_dir: Path) -> None:
    """Side B is a different scene entirely, not one changed detail."""
    Image.new("RGB", (100, 100), "black").save(data_dir / "images" / "00003.jpg")
    _pair_mutation(
        choices=[
            {"id": "a", "correct": True, "image": "images/00001.jpg"},
            {"id": "b", "correct": False, "image": "images/00003.jpg"},
        ],
    )(data_dir)


def _mismatched_mode_pair(data_dir: Path) -> None:
    with Image.open(data_dir / "images" / "00001.jpg") as image:
        image.save(data_dir / "images" / "00003.png")
        image.convert("RGBA").save(data_dir / "images" / "00004.png")
    _pair_mutation(
        choices=[
            {"id": "a", "correct": True, "image": "images/00003.png"},
            {"id": "b", "correct": False, "image": "images/00004.png"},
        ],
    )(data_dir)


def _good_bad_filename_pair(data_dir: Path) -> None:
    shutil.copyfile(data_dir / "images" / "00001.jpg", data_dir / "images" / "good.jpg")
    shutil.copyfile(data_dir / "images" / "00002.jpg", data_dir / "images" / "bad.jpg")
    _pair_mutation(
        choices=[
            {"id": "a", "correct": True, "image": "images/good.jpg"},
            {"id": "b", "correct": False, "image": "images/bad.jpg"},
        ],
    )(data_dir)


def _win_lose_filename_pair(data_dir: Path) -> None:
    shutil.copyfile(data_dir / "images" / "00001.jpg", data_dir / "images" / "win.jpg")
    shutil.copyfile(
        data_dir / "images" / "00002.jpg",
        data_dir / "images" / "lose.jpg",
    )
    _pair_mutation(
        choices=[
            {"id": "a", "correct": True, "image": "images/win.jpg"},
            {"id": "b", "correct": False, "image": "images/lose.jpg"},
        ],
    )(data_dir)


def _duplicate_pair_text(data_dir: Path) -> None:
    """Duplicate the first pair's text with different renders."""
    _pair_mutation()(data_dir)
    for source, name in (("00001.jpg", "00003.jpg"), ("00002.jpg", "00004.jpg")):
        with Image.open(data_dir / "images" / source) as image:
            image.save(data_dir / "images" / name, quality=50)
    path = data_dir / "samples.json"
    samples = json.loads(path.read_text(encoding="utf-8"))
    twin = dict(samples[0])
    twin["id"] = "pair-twin"
    twin["choices"] = [
        {"id": "a", "correct": True, "image": "images/00003.jpg"},
        {"id": "b", "correct": False, "image": "images/00004.jpg"},
    ]
    samples.append(twin)
    path.write_text(json.dumps(samples), encoding="utf-8")


def _winner_loser_filename_pair(data_dir: Path) -> None:
    shutil.copyfile(
        data_dir / "images" / "00001.jpg",
        data_dir / "images" / "winner.jpg",
    )
    shutil.copyfile(
        data_dir / "images" / "00002.jpg",
        data_dir / "images" / "loser.jpg",
    )
    _pair_mutation(
        choices=[
            {"id": "a", "correct": True, "image": "images/winner.jpg"},
            {"id": "b", "correct": False, "image": "images/loser.jpg"},
        ],
    )(data_dir)


def _identical_metadata_pair(description: str) -> Callable[[Path], None]:
    """Plant the same EXIF description on both sides, so metadata matches."""

    def corrupt(data_dir: Path) -> None:
        _pair_mutation()(data_dir)
        for name in ("00001.jpg", "00002.jpg"):
            path = data_dir / "images" / name
            with Image.open(path) as image:
                exif = image.getexif()
                exif[0x010E] = description
                image.save(path, exif=exif)

    return corrupt


def _animated_pair(data_dir: Path) -> None:
    with (
        Image.open(data_dir / "images" / "00001.jpg") as first,
        Image.open(data_dir / "images" / "00002.jpg") as second,
    ):
        first.save(
            data_dir / "images" / "anim-a.webp",
            save_all=True,
            append_images=[second],
            duration=500,
            loop=0,
        )
        second.save(
            data_dir / "images" / "anim-b.webp",
            save_all=True,
            append_images=[first],
            duration=500,
            loop=0,
        )
    _pair_mutation(
        choices=[
            {"id": "a", "correct": True, "image": "images/anim-a.webp"},
            {"id": "b", "correct": False, "image": "images/anim-b.webp"},
        ],
    )(data_dir)


def _corrupt_pair_image(data_dir: Path) -> None:
    _pair_mutation()(data_dir)
    (data_dir / "images" / "00002.jpg").write_bytes(b"not an image at all")


def _trailing_bytes_pair(data_dir: Path) -> None:
    """Append the verdict past the JPEG container end; pixels stay clean."""
    _pair_mutation()(data_dir)
    with (data_dir / "images" / "00001.jpg").open("ab") as image:
        image.write(b"correct answer A")


def _fake_end_marker_pair(image_format: str) -> Callable[[Path], None]:
    """Append the verdict plus a fake container end, hiding the append."""

    def corrupt(data_dir: Path) -> None:
        suffix = {"PNG": "png", "WEBP": "webp", "JPEG": "jpg"}[image_format]
        names = []
        for source, stem in (("00001.jpg", "render-a"), ("00002.jpg", "render-b")):
            name = f"{stem}.{suffix}"
            with Image.open(data_dir / "images" / source) as image:
                image.save(data_dir / "images" / name, image_format)
            names.append(name)
        _pair_mutation(
            choices=[
                {"id": "a", "correct": True, "image": f"images/{names[0]}"},
                {"id": "b", "correct": False, "image": f"images/{names[1]}"},
            ],
        )(data_dir)
        path = data_dir / "images" / names[0]
        data = path.read_bytes()
        if image_format == "PNG":
            data += b"correct" + b"\x00\x00\x00\x00IEND\xaeB`\x82"
        elif image_format == "WEBP":
            data = bytearray(data + b"correct!")
            data[4:8] = (len(data) - 8).to_bytes(4, "little")
            data = bytes(data)
        else:
            data += b"correct\xff\xd9"
        path.write_bytes(data)

    return corrupt


def _duplicate_pair_text_repunctuated(data_dir: Path) -> None:
    """Duplicate the first pair's text, changing only case and punctuation."""
    _duplicate_pair_text(data_dir)
    path = data_dir / "samples.json"
    samples = json.loads(path.read_text(encoding="utf-8"))
    samples[-1]["question"] = samples[-1]["question"].upper() + "!!"
    samples[-1]["context"] = samples[-1]["context"].replace(".", " ...")
    path.write_text(json.dumps(samples), encoding="utf-8")


def _duplicate_json_key(data_dir: Path) -> None:
    _pair_mutation()(data_dir)
    path = data_dir / "samples.json"
    text = path.read_text(encoding="utf-8").replace(
        '"answer": "A"',
        '"answer": "B", "answer": "A"',
        1,
    )
    path.write_text(text, encoding="utf-8")


def _verdict_filename_pair(first: str, second: str) -> Callable[[Path], None]:
    """Name the sides with verdict words instead of neutral filenames."""

    def corrupt(data_dir: Path) -> None:
        shutil.copyfile(data_dir / "images" / "00001.jpg", data_dir / "images" / first)
        shutil.copyfile(data_dir / "images" / "00002.jpg", data_dir / "images" / second)
        _pair_mutation(
            choices=[
                {"id": "a", "correct": True, "image": f"images/{first}"},
                {"id": "b", "correct": False, "image": f"images/{second}"},
            ],
        )(data_dir)

    return corrupt


def _transparent_pair(data_dir: Path) -> None:
    """Hide half of side B behind transparency; RGB pixels stay clean."""
    names = []
    for source, stem in (("00001.jpg", "render-a"), ("00002.jpg", "render-b")):
        name = f"{stem}.png"
        with Image.open(data_dir / "images" / source) as image:
            rgba = image.convert("RGBA")
            if stem == "render-b":
                alpha = rgba.getchannel("A")
                alpha.paste(0, (0, 0, rgba.width // 2, rgba.height))
                rgba.putalpha(alpha)
            rgba.save(data_dir / "images" / name)
        names.append(name)
    _pair_mutation(
        choices=[
            {"id": "a", "correct": True, "image": f"images/{names[0]}"},
            {"id": "b", "correct": False, "image": f"images/{names[1]}"},
        ],
    )(data_dir)


def _exotic_format_pair(suffix: str) -> Callable[[Path], None]:
    """Append the verdict past a container validate does not walk."""

    def corrupt(data_dir: Path) -> None:
        names = []
        for source, stem in (("00001.jpg", "render-a"), ("00002.jpg", "render-b")):
            name = f"{stem}.{suffix}"
            with Image.open(data_dir / "images" / source) as image:
                image.save(data_dir / "images" / name)
            names.append(name)
        _pair_mutation(
            choices=[
                {"id": "a", "correct": True, "image": f"images/{names[0]}"},
                {"id": "b", "correct": False, "image": f"images/{names[1]}"},
            ],
        )(data_dir)
        with (data_dir / "images" / names[0]).open("ab") as image:
            image.write(b"correct side verdict")

    return corrupt


def _blank_source_attribution(data_dir: Path) -> None:
    path = data_dir / "sources.json"
    sources = json.loads(path.read_text(encoding="utf-8"))
    sources[0].update(title=" ", creator="  ")
    path.write_text(json.dumps(sources), encoding="utf-8")


def _duplicate_source(data_dir: Path) -> None:
    path = data_dir / "sources.json"
    sources = json.loads(path.read_text(encoding="utf-8"))
    sources.append({**sources[0], "title": "Other", "license_type": "permissioned"})
    path.write_text(json.dumps(sources), encoding="utf-8")


def test_validate_cli_passes_on_valid_dataset(tmp_path: Path) -> None:
    """`bjj-vqa validate` succeeds on valid data including youtu.be URLs."""
    data_dir = _copy_fixtures(tmp_path)
    _mutate_first_sample(data_dir, source="https://youtu.be/SzL_uObk8fk?t=70")
    main(["validate", "--data-dir", str(data_dir)])


def test_validate_accepts_two_image_choices_without_main_image(
    tmp_path: Path,
) -> None:
    """Validation checks choice images and permits text-only questions."""
    data_dir = _copy_fixtures(tmp_path)
    _mutate_first_sample(
        data_dir,
        image=None,
        context="You are the red athlete.",
        choices=[
            {"id": "a", "correct": False, "image": "images/00001.jpg"},
            {"id": "b", "correct": True, "image": "images/00002.jpg"},
        ],
        answer="B",
        experience_level="unknown",
        category="both",
        subject="unknown",
        types=["offense", "leg_entanglement"],
    )
    main(["validate", "--data-dir", str(data_dir)])


@pytest.mark.parametrize(
    "corrupt",
    [
        lambda d: _mutate_first_sample(d, subject="invalid"),
        lambda d: _mutate_first_sample(d, choices=["A"]),
        lambda d: _mutate_first_sample(d, image="images/missing.jpg"),
        lambda d: _mutate_first_sample(d, image="../outside.jpg"),
        lambda d: _mutate_first_sample(
            d,
            choices=[
                {"id": "a", "correct": True, "text": "A"},
                {"id": "b", "correct": True, "text": "B"},
            ],
            answer="A",
        ),
        lambda d: _mutate_first_sample(
            d,
            choices=[
                {"id": "a", "correct": False, "image": "images/missing.jpg"},
                {"id": "b", "correct": True, "text": "B"},
            ],
            answer="B",
        ),
        lambda d: _mutate_first_sample(
            d,
            source="https://youtube.com/watch?v=UNLISTED",
        ),
        _duplicate_first_sample,
        _clear_samples,
        _pair_mutation(
            choices=[
                {"id": "a", "correct": True, "image": "images/00001.jpg"},
                {"id": "b", "correct": False, "image": "images/00002.jpg"},
                {"id": "c", "correct": False, "image": "images/00001.jpg"},
            ],
        ),
        _pair_mutation(
            choices=[
                {"id": "a", "correct": True, "image": "images/00001.jpg"},
                {"id": "b", "correct": False, "image": "images/00001.jpg"},
            ],
        ),
        _pair_mutation(image="images/00001.jpg"),
        _pair_mutation(context=None),
        _pair_mutation(
            choices=[
                {"id": "b", "correct": True, "image": "images/00001.jpg"},
                {"id": "a", "correct": False, "image": "images/00002.jpg"},
            ],
        ),
        _byte_identical_pair,
        _near_identical_pair,
        _mismatched_format_pair,
        _pair_mutation(context="   "),
        _mismatched_size_pair,
        _reused_pair_image,
        # Planted leakage and tells: each escaped validate before 2026-12-28.
        _pair_mutation(context="You are red. Option A shows the correct base."),
        _pair_mutation(question="Which is better, the first image or the second?"),
        _metadata_tell_pair,
        _filename_tell_pair,
        lambda d: _mutate_first_sample(d, choices=["x", "y"], answer="D"),
        lambda d: _mutate_first_sample(
            d,
            choices=["same", "same", "other", "fourth"],
            answer="A",
        ),
        lambda d: _mutate_first_sample(d, question="   "),
        # Attribution pointing at a different moment than the record claims.
        lambda d: _mutate_first_sample(d, timestamp=71),
        # Planted 2026-12-28: each escaped validate before this round.
        _unrelated_pair,
        _mismatched_mode_pair,
        _good_bad_filename_pair,
        _pair_mutation(context="You are red. The left one keeps the base."),
        _pair_mutation(question="Which configuration on the right serves you?"),
        lambda d: _mutate_first_sample(d, answer_note="B is the correct side"),
        # Planted 2026-12-28 16:37: each escaped validate before this round.
        _pair_mutation(context="You are red. The former configuration keeps base."),
        _pair_mutation(context="You are red. The latter image is wrong."),
        _pair_mutation(context="You are red. The upper image shows the base."),
        _pair_mutation(context="You are red. The image above is correct."),
        _pair_mutation(context="You are red. Answer A."),
        _pair_mutation(context="You are red. Pick A to keep the base."),
        _win_lose_filename_pair,
        lambda d: _mutate_first_sample(
            d,
            source="https://www.youtube.com/watch?v=SzL_uObk8fk&t=1h0m10s",
        ),
        lambda d: _mutate_first_sample(
            d,
            source="https://www.youtube.com/watch?v=SzL_uObk8fk#t=999",
        ),
        _duplicate_pair_text,
        _duplicate_source,
        # Planted 2026-12-28 20:07: each escaped validate before this round.
        _pair_mutation(context="You are red. Side A keeps the base."),
        _pair_mutation(context="You are red. Panel B is wrong."),
        _pair_mutation(question="Does the image on your left serve you?"),
        _pair_mutation(context="You are red. The leftmost image keeps base."),
        _pair_mutation(types=["answer_a"]),
        _winner_loser_filename_pair,
        _identical_metadata_pair("answer A is correct"),
        _animated_pair,
        _corrupt_pair_image,
        _duplicate_json_key,
        lambda d: (d / "images" / "00001.jpg").write_bytes(b"not an image"),
        # Planted 2026-12-29: each escaped validate before this round.
        _pair_mutation(id="correct-side-pair"),
        _pair_mutation(types=["a"]),
        _pair_mutation(types=[" "]),
        _pair_mutation(context="You are red. The first shown keeps the base."),
        _pair_mutation(context="You are red. The earlier image keeps the base."),
        _pair_mutation(context="You are red. Pick the first to keep the base."),
        _verdict_filename_pair("right.jpg", "left.jpg"),
        _verdict_filename_pair("yes.jpg", "no.jpg"),
        _blank_source_attribution,
        _pair_mutation(
            source="https://youtube.com/watch?v=SzL_uObk8fk&t=abc",
            timestamp=999,
        ),
        _pair_mutation(
            source="https://youtube.com/watch?v=SzL_uObk8fk",
            timestamp=999,
        ),
        # Planted 2026-12-29 15:07: punctuation and marks evaded the
        # side-leak pattern, and appended bytes hid past the container.
        _pair_mutation(context="You are red. Option: A keeps the base."),
        _pair_mutation(context="You are red. The answer: A."),
        _pair_mutation(context="You are red. Choose (a) to keep the base."),
        _pair_mutation(context="You are red. Image #1 keeps the base."),
        _pair_mutation(context="You are red. The A configuration keeps base."),
        _pair_mutation(context="You are red. A is the correct configuration."),
        _pair_mutation(context="You are red. Image number one keeps base."),
        _pair_mutation(context="You are red. The first of the two keeps base."),
        _pair_mutation(context="You are red. The image on left keeps base."),
        _pair_mutation(context="You are red. Option\u200bA keeps the base."),
        _pair_mutation(context="You are red. Option \uff21 keeps the base."),
        _trailing_bytes_pair,
        # Planted 2026-12-29 18:37: position phrasings, separator and
        # zero-width evasions outside the prompt text, and fake container
        # ends hiding appended verdicts each escaped validate.
        _pair_mutation(context="You are red. The one on the left keeps base."),
        _pair_mutation(context="You are red. The left-hand image keeps base."),
        _pair_mutation(context="You are red. The topmost option keeps base."),
        _pair_mutation(context="You are red. The A side keeps the base."),
        _pair_mutation(context="You are red. The image at the left keeps base."),
        _pair_mutation(context="You are red. The correct one is the first."),
        _pair_mutation(types=["first"]),
        _pair_mutation(types=["left"]),
        _verdict_filename_pair("first-image.jpg", "second-image.jpg"),
        _verdict_filename_pair("corr\u200bect.jpg", "render-b.jpg"),
        _pair_mutation(id="corr\u200bect-pair"),
        _identical_metadata_pair("option_a"),
        _duplicate_pair_text_repunctuated,
        _fake_end_marker_pair("PNG"),
        _fake_end_marker_pair("WEBP"),
        _fake_end_marker_pair("JPEG"),
        # Planted 2026-12-29 21:37: verdict adjectives and bare
        # former/latter references escaped validate.
        _pair_mutation(context="You are red. The one presented first keeps base."),
        _pair_mutation(context="You are red. Prefer the latter."),
        _pair_mutation(context="You are red. Go with the former."),
        _pair_mutation(context="You are red. The winning configuration keeps base."),
        _pair_mutation(context="You are red. The chosen configuration keeps base."),
        _pair_mutation(context="You are red. The second is correct."),
        _pair_mutation(context="You are red. B wins."),
        _pair_mutation(context="You are red. The A one keeps the base."),
        _pair_mutation(context="You are red. The correct choice is B."),
        _pair_mutation(context="You are red. The preferred option keeps base."),
        _verdict_filename_pair("winning.jpg", "render-b.jpg"),
        _verdict_filename_pair("chosen.jpg", "render-b.jpg"),
        _verdict_filename_pair("preferred.jpg", "render-b.jpg"),
        _verdict_filename_pair("selected.jpg", "render-b.jpg"),
        _pair_mutation(types=["chosen"]),
        _pair_mutation(types=["preferred"]),
        _pair_mutation(types=["selected"]),
        _pair_mutation(id="chosen-pair"),
        # Planted 2026-12-29 23:07: order synonyms, verdicts without a
        # side noun, and bare order types escaped validate.
        _pair_mutation(context="You are red. The previous image keeps base."),
        _pair_mutation(context="You are red. The next configuration is wrong."),
        _pair_mutation(context="You are red. The image shown earlier keeps base."),
        _pair_mutation(context="You are red. Go with A to keep the base."),
        _pair_mutation(context="You are red. Go with the second."),
        _pair_mutation(context="You are red. The latter is correct."),
        _pair_mutation(context="You are red. The better side is the left."),
        _pair_mutation(context="You are red. The 1st image keeps the base."),
        _pair_mutation(context="You are red. The other image is correct."),
        _pair_mutation(context="You are red. The answer: the second."),
        _pair_mutation(context="You are red. The above configuration keeps base."),
        _pair_mutation(context="You are red. Prefer the second."),
        _pair_mutation(context="You are red. The winning side keeps the base."),
        _pair_mutation(context="You are red. B side is better."),
        _pair_mutation(context="You are red. The first side keeps the base."),
        _pair_mutation(context="You are red. The first wins."),
        _pair_mutation(types=["earlier"]),
        _pair_mutation(types=["previous"]),
        _verdict_filename_pair("previous.jpg", "render-b.jpg"),
        _verdict_filename_pair("next-image.jpg", "render-b.jpg"),
        # Planted 2026-12-30 03:37: lookalike letters, roman numerals,
        # bare order filenames and ids, and a mismatched extension
        # escaped validate.
        _pair_mutation(context="You are red. Option \u0410 keeps the base."),
        _pair_mutation(context="You are red. Option \u0392 is wrong."),
        _pair_mutation(question="Which serves you, option I or option II?"),
        _verdict_filename_pair("first.jpg", "second.jpg"),
        _verdict_filename_pair("render-one.jpg", "render-two.jpg"),
        _verdict_filename_pair("render-1.jpg", "render-2.jpg"),
        _pair_mutation(id="first-pair"),
        _identical_metadata_pair("first"),
        _verdict_filename_pair("render-a.jpg", "render-b.png"),
        # Planted 2026-12-30 04:37: top/bottom position, alpha/beta
        # labels, penultimate and verdict adjectives, bare position
        # filenames and ids, and a verdict in a metadata key escaped.
        _pair_mutation(context="You are red. The one at the top keeps base."),
        _pair_mutation(context="You are red. The image at the bottom is wrong."),
        _pair_mutation(context="You are red. Choose the left to keep base."),
        _pair_mutation(context="You are red. Prefer the top."),
        _pair_mutation(context="You are red. Option alpha keeps the base."),
        _pair_mutation(context="You are red. The beta configuration is wrong."),
        _pair_mutation(context="You are red. Answer alpha."),
        _pair_mutation(context="You are red. The penultimate image keeps base."),
        _pair_mutation(context="You are red. The second-to-last image is wrong."),
        _pair_mutation(context="You are red. The superior configuration wins."),
        _pair_mutation(context="You are red. The optimal image keeps base."),
        _pair_mutation(context="You are red. The ideal one keeps the base."),
        _pair_mutation(context="You are red. The one above keeps the base."),
        _verdict_filename_pair("top.jpg", "bottom.jpg"),
        _verdict_filename_pair("alpha.jpg", "beta.jpg"),
        _verdict_filename_pair("superior.jpg", "render-b.jpg"),
        _pair_mutation(id="alpha-pair"),
        _pair_mutation(id="top-pair"),
        _pair_mutation(types=["alpha"]),
        _pair_mutation(types=["superior"]),
        _identical_metadata_pair("alpha"),
        # Planted 2026-12-30 06:07: last/opening/closing and compass
        # position, mentioned-order, Portuguese side names, a verdict
        # without a side noun, transparent pixels, and containers the
        # trailing-byte walk does not cover escaped validate.
        _pair_mutation(context="You are red. The last image keeps base."),
        _pair_mutation(context="You are red. The opening configuration is wrong."),
        _pair_mutation(context="You are red. The closing image keeps base."),
        _pair_mutation(context="You are red. The image on the west keeps base."),
        _pair_mutation(context="You are red. The north configuration is wrong."),
        _pair_mutation(context="You are red. The first-mentioned image keeps base."),
        _pair_mutation(context="You are red. The image shown last is wrong."),
        _pair_mutation(context="You are red. The left is correct."),
        _pair_mutation(context="You are red. The stronger configuration keeps base."),
        _pair_mutation(context="Voce e o vermelho. A primeira imagem mantem a base."),
        _pair_mutation(
            context="Voce e o vermelho. A imagem da esquerda mantem a base."
        ),
        _pair_mutation(context="Voce e o vermelho. A opcao A mantem a base."),
        _verdict_filename_pair("last.jpg", "render-b.jpg"),
        _verdict_filename_pair("west.jpg", "render-b.jpg"),
        _verdict_filename_pair("primeira.jpg", "render-b.jpg"),
        _pair_mutation(id="last-pair"),
        _pair_mutation(types=["last"]),
        _pair_mutation(types=["west"]),
        _identical_metadata_pair("last"),
        _transparent_pair,
        _exotic_format_pair("bmp"),
        _exotic_format_pair("tiff"),
    ],
)
def test_validate_rejects_broken_dataset(
    tmp_path: Path,
    corrupt: Callable[[Path], None],
) -> None:
    """`validate` exits non-zero on schema, image, path, ID, or attribution errors."""
    data_dir = _copy_fixtures(tmp_path)
    corrupt(data_dir)
    with pytest.raises(SystemExit) as exc_info:
        validate(data_dir=data_dir)
    assert exc_info.value.code == 1


def test_publish_pushes_dataset_metadata_and_tag(tmp_path: Path) -> None:
    """`publish` pushes data URI parquet, uploads eval.yaml + sources.json, and tags."""
    data_dir = _copy_fixtures(tmp_path)
    (tmp_path / "eval.yaml").write_text("name: BJJ-VQA\n", encoding="utf-8")
    (tmp_path / "README.md").write_text("# BJJ-VQA\n", encoding="utf-8")
    expected_auth = "hf-example-credential"
    captured: dict[str, Any] = {}

    def fake_push(
        self: DatasetDict,
        *,
        repo_id: str,
        token: str,
        commit_message: str,
    ) -> None:
        captured["dataset"] = self["test"]
        captured["repo_id"] = repo_id
        captured["auth"] = token
        captured["commit_message"] = commit_message

    mock_api = MagicMock()
    with (
        patch("bjj_vqa.cli.get_token", return_value=expected_auth),
        patch("bjj_vqa.cli.DatasetDict.push_to_hub", new=fake_push),
        patch("bjj_vqa.cli.HfApi", return_value=mock_api),
    ):
        publish(repo="couto/bjj-vqa", tag="v0.2.0", data_dir=data_dir)

    assert captured["repo_id"] == "couto/bjj-vqa"
    assert captured["auth"] == expected_auth
    assert captured["commit_message"] == "Release v0.2.0"
    assert len(captured["dataset"]) == 2
    first_raw = json.loads((data_dir / "samples.json").read_text(encoding="utf-8"))[0]
    assert captured["dataset"][0]["question"] == format_question(
        SampleRecord.model_validate(first_raw),
    )
    assert captured["dataset"][0]["image"].startswith("data:image/jpeg;base64,")

    commit_ops = mock_api.create_commit.call_args.kwargs["operations"]
    uploaded_paths = {op.path_in_repo for op in commit_ops}
    assert uploaded_paths == {"data/sources.json", "eval.yaml", "README.md"}
    mock_api.create_tag.assert_called_once_with(
        repo_id="couto/bjj-vqa",
        tag="v0.2.0",
        repo_type="dataset",
        exist_ok=True,
    )


def test_publish_rejects_structured_choices(tmp_path: Path) -> None:
    """`publish` rejects records its official export format cannot represent."""
    data_dir = _copy_fixtures(tmp_path)
    _mutate_first_sample(
        data_dir,
        image=None,
        context="You are the red athlete.",
        choices=[
            {"id": "a", "correct": False, "image": "images/00001.jpg"},
            {"id": "b", "correct": True, "image": "images/00002.jpg"},
        ],
        answer="B",
    )
    mock_push = MagicMock()
    with (
        patch("bjj_vqa.cli.get_token", return_value="hf-example-credential"),
        patch("bjj_vqa.cli.DatasetDict.push_to_hub", mock_push),
        pytest.raises(SystemExit) as exc_info,
    ):
        publish(repo="couto/bjj-vqa", tag="v0.2.0", data_dir=data_dir)

    assert exc_info.value.code == 1
    mock_push.assert_not_called()


def test_publish_requires_hf_token(tmp_path: Path) -> None:
    """`publish` fails fast when no Hugging Face token is available."""
    data_dir = _copy_fixtures(tmp_path)
    mock_push = MagicMock()
    with (
        patch("bjj_vqa.cli.get_token", return_value=None),
        patch("bjj_vqa.cli.DatasetDict.push_to_hub", mock_push),
        pytest.raises(SystemExit) as exc_info,
    ):
        publish(repo="couto/bjj-vqa", tag="v0.2.0", data_dir=data_dir)

    assert exc_info.value.code == 1
    mock_push.assert_not_called()
