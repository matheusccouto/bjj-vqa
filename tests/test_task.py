"""Public contract tests for inspect-ai benchmark tasks."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from inspect_ai.model import ChatMessageUser, ContentImage, ContentText

from bjj_vqa.task import bjj_vqa, bjj_vqa_no_images

if TYPE_CHECKING:
    import pytest

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def test_bjj_vqa_task_builds_multimodal_samples(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`bjj_vqa()` loads samples with image + question text and required metadata."""
    monkeypatch.setenv("BJJ_VQA_DATA_DIR", str(FIXTURES_DIR))
    task = bjj_vqa()
    samples = list(task.dataset)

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
