"""Public contract tests for the minimal Gradio leaderboard."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

from inspect_ai.log import (
    EvalConfig,
    EvalDataset,
    EvalLog,
    EvalMetric,
    EvalResults,
    EvalSample,
    EvalScore,
    EvalSpec,
    write_eval_log,
)
from inspect_ai.scorer import Score

from bjj_vqa.app import (
    EvalRun,
    SampleResult,
    filter_questions,
    leaderboard_rows,
    load_runs,
    reveal_markdown,
)
from bjj_vqa.schema import SampleRecord

if TYPE_CHECKING:
    from pathlib import Path


def _write_log(
    path: Path,
    model: str,
    created: str,
    samples: list[tuple[str, str, str, str]],
    *,
    task: str = "bjj_vqa",
) -> None:
    """Write a minimal inspect-ai .eval log with (score, level, category, subject)."""
    eval_samples = [
        EvalSample(
            id=str(i),
            epoch=1,
            input="q",
            target="A",
            scores={"choice": Score(value=val)},
            metadata={
                "experience_level": level,
                "category": cat,
                "subject": subj,
            },
        )
        for i, (val, level, cat, subj) in enumerate(samples, start=1)
    ]
    acc = sum(val == "C" for val, *_ in samples) / len(samples)
    log = EvalLog(
        status="success",
        eval=EvalSpec(
            created=created,
            task=task,
            dataset=EvalDataset(samples=len(samples)),
            model=model,
            config=EvalConfig(),
        ),
        samples=eval_samples,
        results=EvalResults(
            total_samples=len(samples),
            completed_samples=len(samples),
            scores=[
                EvalScore(
                    name="choice",
                    scorer="choice",
                    metrics={"accuracy": EvalMetric(name="accuracy", value=acc)},
                ),
            ],
        ),
    )
    write_eval_log(log, str(path))


def test_load_runs_deduplicates_across_timezones_and_filters_metadata(
    tmp_path: Path,
) -> None:
    """Leaderboard keeps latest run by timestamp, strips prefixes, and filters."""
    _write_log(
        tmp_path / "older_tz.eval",
        model="openrouter/vendor/model-a",
        created="2026-02-01T12:00:00+03:00",  # 09:00 UTC
        samples=[("I", "beginner", "gi", "guard")],
    )
    _write_log(
        tmp_path / "newer_utc.eval",
        model="openrouter/vendor/model-a",
        created="2026-02-01T10:00:00+00:00",  # 10:00 UTC (actually newer!)
        samples=[
            ("C", "beginner", "gi", "guard"),
            ("I", "advanced", "no_gi", "submissions"),
        ],
    )
    _write_log(
        tmp_path / "model_b.eval",
        model="hf-inference-providers/vendor/model-b",
        created="2026-02-01T10:00:00+00:00",
        samples=[
            ("C", "beginner", "gi", "guard"),
            ("C", "advanced", "no_gi", "submissions"),
        ],
    )

    runs = load_runs(tmp_path)
    assert leaderboard_rows(runs) == [
        ["vendor/model-b", "100.0%", "2"],
        ["vendor/model-a", "50.0%", "2"],
    ]
    assert leaderboard_rows(runs, experience_level="advanced", category="no_gi") == [
        ["vendor/model-b", "100.0%", "1"],
        ["vendor/model-a", "0.0%", "1"],
    ]


def test_load_runs_ignores_ablations_failed_and_corrupt_logs(tmp_path: Path) -> None:
    """Text-only ablations, failed runs, and corrupt .eval files never pollute runs."""
    _write_log(
        tmp_path / "real.eval",
        model="openrouter/vendor/model-a",
        created="2026-02-01T10:00:00+00:00",
        samples=[("C", "beginner", "gi", "guard")],
    )
    _write_log(
        tmp_path / "ablation.eval",
        model="openrouter/vendor/model-a",
        created="2026-02-02T10:00:00+00:00",
        task="bjj_vqa_no_images",
        samples=[("I", "beginner", "gi", "guard")],
    )
    failed = EvalLog(
        status="error",
        eval=EvalSpec(
            created="2026-02-03T10:00:00+00:00",
            task="bjj_vqa",
            dataset=EvalDataset(samples=1),
            model="openrouter/vendor/model-a",
            config=EvalConfig(),
        ),
    )
    write_eval_log(failed, str(tmp_path / "failed.eval"))
    (tmp_path / "corrupt.eval").write_bytes(b"not a zip archive")

    assert leaderboard_rows(load_runs(tmp_path)) == [
        ["vendor/model-a", "100.0%", "1"],
    ]


def test_questions_filter_and_reveal_model_outcomes() -> None:
    """Quiz helpers filter questions and reveal answer plus model outcomes."""
    question = SampleRecord(
        id="q1",
        image="images/q1.jpg",
        question="Why does this grip matter?",
        choices=["a", "b", "c", "d"],
        answer="B",
        experience_level="beginner",
        category="gi",
        subject="guard",
        source="https://example.com/video",
        timestamp=10,
    )
    run = EvalRun(
        model="vendor/model-a",
        created=datetime(2026, 2, 1, tzinfo=UTC),
        overall_accuracy=0.0,
        samples=(
            SampleResult(
                id="q1",
                outcome="no_response",
                experience_level="beginner",
                category="gi",
                subject="guard",
            ),
        ),
    )

    assert filter_questions((question,), subject="guard") == (question,)
    assert filter_questions((question,), subject="passing") == ()
    reveal = reveal_markdown(question, "A", [run])
    assert "Wrong." in reveal
    assert "Answer: **B**" in reveal
    assert "vendor/model-a: no response" in reveal
