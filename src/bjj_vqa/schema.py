"""Dataset schema and path helpers for BJJ-VQA."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

Answer = Literal["A", "B", "C", "D"]
ExperienceLevel = Literal["beginner", "intermediate", "advanced"]
Category = Literal["gi", "no_gi"]
Subject = Literal["guard", "passing", "submissions", "controls", "escapes", "takedowns"]
SourceLicense = Literal["cc_by", "cc_by_sa", "permissioned"]

DEFAULT_DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def get_data_dir(path: Path | None = None) -> Path:
    """Return path if given, else BJJ_VQA_DATA_DIR env var, else repo data/."""
    if path is not None:
        return path
    return Path(os.environ.get("BJJ_VQA_DATA_DIR") or DEFAULT_DATA_DIR)


class SampleRecord(BaseModel):
    """Single-frame multiple-choice BJJ-VQA record."""

    id: str = Field(min_length=1)
    image: str = Field(min_length=1)
    question: str = Field(min_length=1)
    choices: list[str] = Field(min_length=4, max_length=4)
    answer: Answer
    experience_level: ExperienceLevel
    category: Category
    subject: Subject
    source: str = Field(min_length=1)
    timestamp: int = Field(ge=0)


class Source(BaseModel):
    """Attribution metadata for a video source in data/sources.json."""

    url: str = Field(min_length=1)
    title: str = Field(min_length=1)
    creator: str = Field(min_length=1)
    license_type: SourceLicense
