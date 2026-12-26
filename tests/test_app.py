"""Public contract tests for the minimal Gradio leaderboard."""

from __future__ import annotations

import json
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
    filter_questions,
    leaderboard_rows,
    load_questions,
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
    samples: list[tuple[str, str, str, str, str]],
    *,
    task: str = "bjj_vqa",
) -> None:
    """Write a minimal .eval log; samples are (id, score, level, category, subject).

    Score "N" writes a no_response reason, as inspect-ai does.
    """
    eval_samples = [
        EvalSample(
            id=sample_id,
            epoch=1,
            input="q",
            target="A",
            scores={
                "choice": Score(
                    value=val,
                    reason="no_response" if val == "N" else None,
                ),
            },
            metadata={
                "experience_level": level,
                "category": cat,
                "subject": subj,
            },
        )
        for sample_id, val, level, cat, subj in samples
    ]
    acc = sum(sample[1] == "C" for sample in samples) / len(samples)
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
        samples=[("1", "I", "beginner", "gi", "guard")],
    )
    _write_log(
        tmp_path / "newer_utc.eval",
        model="openrouter/vendor/model-a",
        created="2026-02-01T10:00:00+00:00",  # 10:00 UTC (actually newer!)
        samples=[
            ("1", "C", "beginner", "gi", "guard"),
            ("2", "I", "advanced", "no_gi", "submissions"),
        ],
    )
    _write_log(
        tmp_path / "model_b.eval",
        model="hf-inference-providers/vendor/model-b",
        created="2026-02-01T10:00:00+00:00",
        samples=[
            ("1", "C", "beginner", "gi", "guard"),
            ("2", "C", "advanced", "no_gi", "submissions"),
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
        samples=[("1", "C", "beginner", "gi", "guard")],
    )
    _write_log(
        tmp_path / "ablation.eval",
        model="openrouter/vendor/model-a",
        created="2026-02-02T10:00:00+00:00",
        task="bjj_vqa_no_images",
        samples=[("1", "I", "beginner", "gi", "guard")],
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


def test_questions_filter_and_reveal_model_outcomes(tmp_path: Path) -> None:
    """Quiz helpers filter questions and reveal answer plus model outcomes.

    The model outcome travels the real path: log sample id and score reason
    through load_runs into the reveal, so breaking either fails here.
    """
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
    _write_log(
        tmp_path / "model_a.eval",
        model="openrouter/vendor/model-a",
        created="2026-02-01T10:00:00+00:00",
        samples=[("q1", "N", "beginner", "gi", "guard")],
    )

    assert filter_questions((question,), subject="guard") == (question,)
    assert filter_questions((question,), subject="passing") == ()
    reveal = reveal_markdown(question, "A", load_runs(tmp_path))
    assert "Wrong." in reveal
    assert "Answer: **B**" in reveal
    assert "vendor/model-a: no response" in reveal


def test_load_questions_missing_dataset_and_image_choices(tmp_path: Path) -> None:
    """Missing dataset yields no questions; image-choice records are skipped."""
    assert load_questions(tmp_path) == ()

    record = {
        "id": "q1",
        "image": "images/q1.jpg",
        "question": "Which grip?",
        "choices": [
            {"id": "a", "correct": True, "image": "images/a.jpg"},
            {"id": "b", "correct": False, "text": "b"},
        ],
        "answer": "A",
        "experience_level": "beginner",
        "category": "gi",
        "subject": "guard",
        "source": "https://example.com/video",
        "timestamp": 10,
    }
    (tmp_path / "samples.json").write_text(json.dumps([record]), encoding="utf-8")
    assert load_questions(tmp_path) == ()
