"""Dataset schema and path helpers for BJJ-VQA."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Answer = Literal["A", "B", "C", "D"]
ExperienceLevel = Literal["beginner", "intermediate", "advanced", "unknown"]
Category = Literal["gi", "no_gi", "both", "unknown"]
Subject = Literal[
    "guard",
    "passing",
    "submissions",
    "controls",
    "escapes",
    "takedowns",
    "unknown",
]
SourceLicense = Literal["cc_by", "cc_by_sa", "permissioned"]

DEFAULT_DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def get_data_dir(path: Path | None = None) -> Path:
    """Return path if given, else BJJ_VQA_DATA_DIR env var, else repo data/."""
    if path is not None:
        return path
    return Path(os.environ.get("BJJ_VQA_DATA_DIR") or DEFAULT_DATA_DIR)


class Choice(BaseModel):
    """Text or image answer choice with its canonical correctness flag."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    correct: bool
    text: str | None = Field(default=None, min_length=1)
    image: str | None = Field(default=None, min_length=1)

    @model_validator(mode="after")
    def validate_content(self) -> Choice:
        """Require exactly one choice representation."""
        if (self.text is None) == (self.image is None):
            msg = "choice must contain exactly one of text or image"
            raise ValueError(msg)
        if self.text is not None and not self.text.strip():
            msg = "choice text must not be blank"
            raise ValueError(msg)
        return self


class SampleRecord(BaseModel):
    """Multiple-choice BJJ-VQA record with optional visual content."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    image: str | None = Field(default=None, min_length=1)
    context: str | None = Field(default=None, min_length=1)
    question: str = Field(min_length=1)
    choices: list[str] | list[Choice] = Field(min_length=2, max_length=4)
    answer: Answer
    experience_level: ExperienceLevel
    category: Category
    subject: Subject
    types: list[str] = Field(default_factory=list)
    source: str = Field(min_length=1)
    timestamp: int = Field(ge=0)

    def choice_texts(self) -> list[str]:
        """Return choice texts, naming image choices by letter."""
        texts = []
        for index, choice in enumerate(self.choices):
            if isinstance(choice, Choice):
                texts.append(choice.text or f"Option {'ABCD'[index]}")
            else:
                texts.append(choice)
        return texts

    @model_validator(mode="after")
    def validate_answer(self) -> SampleRecord:
        """Require a real question and an answer naming an existing choice."""
        if not self.question.strip():
            msg = "question must not be blank"
            raise ValueError(msg)
        if any(not value.strip() for value in self.types):
            msg = "types must not be blank"
            raise ValueError(msg)
        if "ABCD".index(self.answer) >= len(self.choices):
            msg = "answer must name one of the choices"
            raise ValueError(msg)
        texts = [
            choice.text if isinstance(choice, Choice) else choice
            for choice in self.choices
        ]
        normalized = [text.strip().casefold() for text in texts if text is not None]
        if "" in normalized:
            msg = "choice text must not be blank"
            raise ValueError(msg)
        if len(set(normalized)) != len(normalized):
            msg = "choice texts must differ, a duplicate makes the answer ambiguous"
            raise ValueError(msg)
        structured = [choice for choice in self.choices if isinstance(choice, Choice)]
        if structured and len(structured) != len(self.choices):
            msg = "choices must be all text or all structured choices"
            raise ValueError(msg)
        if structured:
            correct = [
                index for index, choice in enumerate(structured) if choice.correct
            ]
            if correct != ["ABCD".index(self.answer)]:
                msg = "answer must identify the only correct choice"
                raise ValueError(msg)
        return self


class Source(BaseModel):
    """Attribution metadata for a source in data/sources.json."""

    model_config = ConfigDict(extra="forbid")

    url: str = Field(min_length=1)
    title: str = Field(min_length=1)
    creator: str = Field(min_length=1)
    license_type: SourceLicense

    @model_validator(mode="after")
    def validate_attribution(self) -> Source:
        """Require attribution text, not whitespace padding."""
        if not self.url.strip() or not self.title.strip() or not self.creator.strip():
            msg = "source url, title, and creator must not be blank"
            raise ValueError(msg)
        return self
