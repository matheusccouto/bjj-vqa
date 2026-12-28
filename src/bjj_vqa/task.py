"""BJJ-VQA inspect-ai benchmark tasks."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

from inspect_ai import Task, task
from inspect_ai.dataset import MemoryDataset, Sample, json_dataset
from inspect_ai.model import (
    ChatMessageUser,
    Content,
    ContentImage,
    ContentText,
    GenerateConfig,
)
from inspect_ai.scorer import (
    CORRECT,
    MetricProtocol,
    SampleScore,
    Value,
    accuracy,
    choice,
    grouped,
    metric,
)
from inspect_ai.solver import multiple_choice

from bjj_vqa.schema import Choice, SampleRecord, get_data_dir

if TYPE_CHECKING:
    from pathlib import Path


def format_question(record: SampleRecord) -> str:
    """Render populated context and the question as plain text."""
    lines = []
    if record.subject != "unknown":
        lines.append(f"Subject: {record.subject.replace('_', ' ').title()}")
    if record.types:
        types = ", ".join(value.replace("_", " ").title() for value in record.types)
        lines.append(f"Type: {types}")
    categories = {"gi": "Gi", "no_gi": "No-Gi", "both": "Gi and No-Gi"}
    category = categories.get(record.category)
    if category is not None:
        lines.append(f"Style: {category}")
    lines.append("Answer from the perspective described in the context.")
    if record.context is not None:
        lines.extend(["", f"Context: {record.context}"])
    lines.extend(["", record.question])
    return "\n".join(lines)


def record_to_sample(
    record: dict[str, Any],
    *,
    images: bool = True,
    data_dir: Path | None = None,
) -> Sample:
    """Convert a raw JSON record into an inspect-ai Sample."""
    resolved_dir = get_data_dir(data_dir)
    parsed = SampleRecord.model_validate(record)

    content: list[Content] = []
    if images and parsed.image is not None:
        content.append(ContentImage(image=str(resolved_dir / parsed.image)))
    content.append(ContentText(text=format_question(parsed)))

    choices = parsed.choice_texts()
    for index, answer_choice in enumerate(parsed.choices):
        letter = "ABCD"[index]
        if (
            isinstance(answer_choice, Choice)
            and images
            and answer_choice.image is not None
        ):
            content.append(ContentText(text=f"{letter}:"))
            content.append(
                ContentImage(image=str(resolved_dir / answer_choice.image)),
            )

    return Sample(
        id=parsed.id,
        input=[ChatMessageUser(content=content)],
        choices=choices,
        target=parsed.answer,
        metadata={
            "experience_level": parsed.experience_level,
            "category": parsed.category,
            "subject": parsed.subject,
            "types": parsed.types,
            "source": parsed.source,
            "timestamp": parsed.timestamp,
        },
    )


def _make_task(*, images: bool) -> Task:
    data_dir = get_data_dir()
    dataset = json_dataset(
        json_file=str(data_dir / "samples.json"),
        sample_fields=lambda r: record_to_sample(r, images=images, data_dir=data_dir),
    )
    return Task(
        dataset=dataset,
        solver=multiple_choice(),
        scorer=choice(),
        config=GenerateConfig(max_tokens=8192),
        metrics=[
            accuracy(),
            grouped(accuracy(), "experience_level"),
            grouped(accuracy(), "category"),
            grouped(accuracy(), "subject"),
        ],
    )


@task
def bjj_vqa() -> Task:
    """Evaluate vision-language models on BJJ-VQA."""
    return _make_task(images=True)


@task
def bjj_vqa_no_images() -> Task:
    """Text-only ablation baseline without images."""
    return _make_task(images=False)


def pair_samples(
    record: dict[str, Any],
    *,
    images: bool = True,
    data_dir: Path | None = None,
) -> list[Sample]:
    """Expand a two-image-choice record into original and side-swapped samples."""
    parsed = SampleRecord.model_validate(record)
    pair_size = 2
    if len(parsed.choices) != pair_size or not all(
        isinstance(c, Choice) and c.image is not None for c in parsed.choices
    ):
        msg = f"minimal pair {parsed.id} needs exactly two image choices"
        raise ValueError(msg)
    swapped = dict(record)
    swapped["id"] = f"{parsed.id}-swapped"
    swapped["choices"] = list(reversed(record["choices"]))
    swapped["answer"] = "B" if parsed.answer == "A" else "A"
    samples = []
    for variant, raw in (("original", record), ("swapped", swapped)):
        sample = record_to_sample(raw, images=images, data_dir=data_dir)
        sample.metadata = {
            **(sample.metadata or {}),
            "pair_id": parsed.id,
            "variant": variant,
        }
        samples.append(sample)
    return samples


@metric(scores="unreduced")
def double_hit() -> MetricProtocol:
    """Fraction of pairs correct in both side orders; guessing scores 25%."""

    def compute(scores: list[SampleScore]) -> Value:
        by_pair: dict[str, list[bool]] = {}
        for sample_score in scores:
            pair_id = str((sample_score.sample_metadata or {})["pair_id"])
            by_pair.setdefault(pair_id, []).append(
                sample_score.score.value == CORRECT,
            )
        pair_size = 2
        hits = sum(
            1
            for results in by_pair.values()
            if len(results) == pair_size and all(results)
        )
        return hits / len(by_pair) if by_pair else 0.0

    return compute


def _make_pair_task(*, images: bool) -> Task:
    data_dir = get_data_dir()
    records = json.loads((data_dir / "samples.json").read_text())
    samples = [
        sample
        for record in records
        for sample in pair_samples(record, images=images, data_dir=data_dir)
    ]
    return Task(
        dataset=MemoryDataset(samples=samples, name="minimal-pairs"),
        solver=multiple_choice(),
        scorer=choice(),
        config=GenerateConfig(max_tokens=8192),
        metrics=[double_hit(), accuracy()],
    )


@task
def bjj_vqa_pairs() -> Task:
    """Minimal pairs with double-hit scoring: both side orders must be right."""
    return _make_pair_task(images=True)


@task
def bjj_vqa_pairs_no_images() -> Task:
    """No-image ablation for minimal pairs; double-hit should sit near 25%."""
    return _make_pair_task(images=False)
