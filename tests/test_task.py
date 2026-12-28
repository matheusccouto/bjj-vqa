"""Public contract tests for inspect-ai benchmark tasks."""

from __future__ import annotations

from pathlib import Path
from typing import Any, cast

import pytest
from inspect_ai.model import ChatMessageUser, ContentImage, ContentText
from inspect_ai.scorer import CORRECT, INCORRECT, MetricProtocol, SampleScore, Score

from bjj_vqa.schema import SampleRecord
from bjj_vqa.task import (
    bjj_vqa,
    bjj_vqa_no_images,
    double_hit,
    format_question,
    pair_samples,
    record_to_sample,
)

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def test_bjj_vqa_task_builds_multimodal_samples(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`bjj_vqa()` loads samples with image + question text and required metadata."""
    monkeypatch.setenv("BJJ_VQA_DATA_DIR", str(FIXTURES_DIR))
    task = bjj_vqa()
    samples = list(task.dataset)

    assert task.config.max_tokens == 8192
    assert len(samples) == 2
    first = samples[0]
    assert first.id == "00001"
    assert first.target == "B"
    assert first.choices is not None
    assert len(first.choices) == 4
    assert first.metadata is not None
    assert first.metadata["experience_level"] == "intermediate"
    assert first.metadata["category"] == "gi"
    assert first.metadata["subject"] == "submissions"

    assert isinstance(first.input, list)
    message = first.input[0]
    assert isinstance(message, ChatMessageUser)
    assert isinstance(message.content, list)
    assert isinstance(message.content[0], ContentImage)
    assert isinstance(message.content[1], ContentText)
    assert message.content[1].text == (
        "Subject: Submissions\n"
        "Style: Gi\n"
        "Answer from the perspective described in the context.\n\n"
        "When your opponent reacts to your armlock setup like this, you make space "
        "to pass your leg by"
    )


def test_bjj_vqa_no_images_omits_image_content(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`bjj_vqa_no_images()` builds text-only samples for ablation."""
    monkeypatch.setenv("BJJ_VQA_DATA_DIR", str(FIXTURES_DIR))
    task = bjj_vqa_no_images()
    first = next(iter(task.dataset))

    assert isinstance(first.input, list)
    message = first.input[0]
    assert isinstance(message, ChatMessageUser)
    assert isinstance(message.content, list)
    assert len(message.content) == 1
    assert isinstance(message.content[0], ContentText)


def test_record_to_sample_renders_labelled_image_choices(tmp_path: Path) -> None:
    """Image choices retain their answer labels in the multimodal prompt."""
    record = {
        "id": "image-choice",
        "image": None,
        "question": "Which position is shown?",
        "choices": [
            {"id": "a", "correct": True, "image": "images/a.jpg"},
            {"id": "b", "correct": False, "image": "images/b.jpg"},
        ],
        "answer": "A",
        "experience_level": "advanced",
        "category": "both",
        "subject": "guard",
        "types": ["offense", "leg_entanglement", "arm_&_leg"],
        "source": "course:example",
        "timestamp": 0,
    }

    sample = record_to_sample(record, data_dir=tmp_path)

    assert sample.choices == ["Option A", "Option B"]
    assert sample.target == "A"
    assert isinstance(sample.input, list)
    message = sample.input[0]
    assert isinstance(message, ChatMessageUser)
    assert isinstance(message.content, list)
    assert [type(item) for item in message.content] == [
        ContentText,
        ContentText,
        ContentImage,
        ContentText,
        ContentImage,
    ]
    prompt = message.content[0]
    assert isinstance(prompt, ContentText)
    assert prompt.text == (
        "Subject: Guard\n"
        "Type: Offense, Leg Entanglement, Arm & Leg\n"
        "Style: Gi and No-Gi\n"
        "Answer from the perspective described in the context.\n\n"
        "Which position is shown?"
    )
    assert "Advanced" not in prompt.text
    image = message.content[2]
    assert isinstance(image, ContentImage)
    assert image.image == str(tmp_path / "images/a.jpg")


def test_format_question_includes_context_when_present() -> None:
    """A populated context field is rendered before the question."""
    record = SampleRecord.model_validate(
        {
            "id": "ctx-1",
            "image": None,
            "context": "You are the red athlete on the bottom.",
            "question": "Which configuration keeps distance?",
            "choices": [
                {"id": "a", "correct": True, "image": "images/a.jpg"},
                {"id": "b", "correct": False, "image": "images/b.jpg"},
            ],
            "answer": "A",
            "experience_level": "beginner",
            "category": "no_gi",
            "subject": "guard",
            "source": "https://youtube.com/watch?v=example",
            "timestamp": 0,
        },
    )

    assert format_question(record) == (
        "Subject: Guard\n"
        "Style: No-Gi\n"
        "Answer from the perspective described in the context.\n"
        "\n"
        "Context: You are the red athlete on the bottom.\n"
        "\n"
        "Which configuration keeps distance?"
    )


def _pair_record() -> dict[str, Any]:
    return {
        "id": "pair1",
        "context": "Red is on bottom.",
        "question": "Which configuration keeps posture broken?",
        "choices": [
            {"id": "a", "correct": True, "image": "images/a.webp"},
            {"id": "b", "correct": False, "image": "images/b.webp"},
        ],
        "answer": "A",
        "experience_level": "beginner",
        "category": "gi",
        "subject": "guard",
        "types": [],
        "source": "https://www.youtube.com/watch?v=x&t=1s",
        "timestamp": 1,
    }


def test_pair_samples_swaps_sides_and_answer() -> None:
    """Swapped variant flips image order and the answer letter."""
    original, swapped = pair_samples(_pair_record())
    assert original.target == "A"
    assert swapped.target == "B"
    assert swapped.id == "pair1-swapped"
    assert original.metadata is not None
    assert swapped.metadata is not None
    assert original.metadata["pair_id"] == swapped.metadata["pair_id"] == "pair1"


def test_pair_samples_rejects_text_choices() -> None:
    """Minimal pairs require image choices."""
    record = _pair_record()
    record["choices"] = ["x", "y"]
    with pytest.raises(ValueError, match="two image choices"):
        pair_samples(record)


def test_double_hit_requires_both_orders() -> None:
    """A pair counts only when both side orders are correct."""

    def score(pair: str, value: str) -> SampleScore:
        return SampleScore(
            score=Score(value=value),
            sample_id=pair,
            sample_metadata={"pair_id": pair},
        )

    compute = cast("MetricProtocol", double_hit())
    scores = [
        score("p1", CORRECT),
        score("p1", CORRECT),
        score("p2", CORRECT),
        score("p2", INCORRECT),
        # Planted mutation: one order missing must not count as a hit.
        score("p3", CORRECT),
    ]
    assert compute(scores) == pytest.approx(1 / 3)
