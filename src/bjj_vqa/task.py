"""BJJ-VQA inspect-ai benchmark tasks."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from inspect_ai import Task, task
from inspect_ai.dataset import Sample, json_dataset
from inspect_ai.model import (
    ChatMessageUser,
    Content,
    ContentImage,
    ContentText,
    GenerateConfig,
)
from inspect_ai.scorer import accuracy, choice, grouped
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
    lines.extend(
        ["Answer from the perspective described in the context.", "", record.question],
    )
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

    choices: list[str] = []
    for index, answer_choice in enumerate(parsed.choices):
        letter = "ABCD"[index]
        if isinstance(answer_choice, Choice):
            choices.append(answer_choice.text or f"Option {letter}")
            if images and answer_choice.image is not None:
                content.append(ContentText(text=f"{letter}:"))
                content.append(
                    ContentImage(image=str(resolved_dir / answer_choice.image)),
                )
        else:
            choices.append(answer_choice)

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
        config=GenerateConfig(max_tokens=2048),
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
