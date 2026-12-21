"""Minimal Gradio leaderboard for BJJ-VQA evaluation logs."""

from __future__ import annotations

import os
import zipfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import get_args

import gradio as gr
from inspect_ai.log import EvalLog, list_eval_logs, read_eval_log
from inspect_ai.scorer import value_to_float

from bjj_vqa.schema import Category, ExperienceLevel, Subject

ALL_OPTION = "All"
EXPERIENCE_CHOICES = [ALL_OPTION, *get_args(ExperienceLevel)]
CATEGORY_CHOICES = [ALL_OPTION, *get_args(Category)]
SUBJECT_CHOICES = [ALL_OPTION, *get_args(Subject)]
_TO_FLOAT = value_to_float()


@dataclass(frozen=True)
class SampleResult:
    """Single evaluated sample outcome with metadata."""

    correct: bool
    experience_level: str
    category: str
    subject: str


@dataclass(frozen=True)
class EvalRun:
    """Parsed evaluation run for a single model."""

    model: str
    created: datetime
    overall_accuracy: float
    samples: tuple[SampleResult, ...]


def _is_benchmark_log(log: EvalLog) -> bool:
    """Match completed main benchmark logs, excluding text-only ablations."""
    return log.status == "success" and log.eval.task.rsplit("/", maxsplit=1)[-1] == (
        "bjj_vqa"
    )


def _display_model(model: str) -> str:
    return model.removeprefix("openrouter/").removeprefix("hf-inference-providers/")


def _parse_log(log_uri: str) -> EvalRun | None:
    """Extract leaderboard data from a completed bjj_vqa .eval log."""
    try:
        header = read_eval_log(log_uri, header_only=True)
        if not _is_benchmark_log(header):
            return None
        log = read_eval_log(log_uri)
    except OSError, ValueError, KeyError, zipfile.BadZipFile:
        return None
    results = log.results
    if not results or not results.scores:
        return None
    metrics = results.scores[0].metrics
    if "accuracy" not in metrics:
        return None

    samples: list[SampleResult] = []
    for sample in log.samples or ():
        scores = sample.scores or {}
        if not scores:
            continue
        score = next(iter(scores.values()))
        meta = sample.metadata or {}
        samples.append(
            SampleResult(
                correct=_TO_FLOAT(score.value) == 1.0,
                experience_level=str(meta.get("experience_level", "")),
                category=str(meta.get("category", "")),
                subject=str(meta.get("subject", "")),
            ),
        )

    return EvalRun(
        model=_display_model(log.eval.model),
        created=datetime.fromisoformat(log.eval.created),
        overall_accuracy=float(metrics["accuracy"].value),
        samples=tuple(samples),
    )


def load_runs(logs_dir: Path) -> list[EvalRun]:
    """Load the latest completed bjj_vqa eval run per model from a directory."""
    if not logs_dir.is_dir():
        return []

    log_infos = list_eval_logs(str(logs_dir), formats=["eval"], recursive=False)
    latest_by_model: dict[str, EvalRun] = {}
    for info in log_infos:
        run = _parse_log(info.name)
        if run is None:
            continue
        previous = latest_by_model.get(run.model)
        if previous is None or run.created >= previous.created:
            latest_by_model[run.model] = run

    return list(latest_by_model.values())


def leaderboard_rows(
    runs: list[EvalRun],
    *,
    experience_level: str = ALL_OPTION,
    category: str = ALL_OPTION,
    subject: str = ALL_OPTION,
) -> list[list[str]]:
    """Compute sorted [Model, Accuracy, Samples] rows for the selected filters."""
    filtered = any(val != ALL_OPTION for val in (experience_level, category, subject))
    scored: list[tuple[float, str, int]] = []

    for run in runs:
        if not filtered and not run.samples:
            scored.append((run.overall_accuracy, run.model, 0))
            continue

        matched = [
            s
            for s in run.samples
            if experience_level in {ALL_OPTION, s.experience_level}
            and category in {ALL_OPTION, s.category}
            and subject in {ALL_OPTION, s.subject}
        ]
        if not matched:
            continue
        acc = sum(s.correct for s in matched) / len(matched)
        scored.append((acc, run.model, len(matched)))

    scored.sort(key=lambda item: (-item[0], item[1]))
    return [
        [model, f"{acc:.1%}", str(count) if count else "-"]
        for acc, model, count in scored
    ]


def build_app(logs_dir: Path | None = None) -> gr.Blocks:
    """Create the minimal BJJ-VQA leaderboard Gradio app."""
    resolved_dir = logs_dir or Path(os.getenv("BJJ_VQA_LOGS_DIR") or "logs")

    def _update(
        experience_level: str,
        category: str,
        subject: str,
    ) -> list[list[str]]:
        return leaderboard_rows(
            load_runs(resolved_dir),
            experience_level=experience_level,
            category=category,
            subject=subject,
        )

    app = gr.Blocks(title="BJJ-VQA Leaderboard")
    with app:
        gr.Markdown("# BJJ-VQA Leaderboard")
        with gr.Row():
            exp_dd = gr.Dropdown(
                choices=EXPERIENCE_CHOICES,
                value=ALL_OPTION,
                label="Experience Level",
            )
            cat_dd = gr.Dropdown(
                choices=CATEGORY_CHOICES,
                value=ALL_OPTION,
                label="Category",
            )
            subj_dd = gr.Dropdown(
                choices=SUBJECT_CHOICES,
                value=ALL_OPTION,
                label="Subject",
            )
        table = gr.Dataframe(
            headers=["Model", "Accuracy", "Samples"],
            value=leaderboard_rows(load_runs(resolved_dir)),
            interactive=False,
        )
        for dropdown in (exp_dd, cat_dd, subj_dd):
            dropdown.change(
                fn=_update,
                inputs=[exp_dd, cat_dd, subj_dd],
                outputs=table,
            )

    return app


if __name__ == "__main__":
    build_app().launch()
