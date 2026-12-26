"""Minimal Gradio app: leaderboard and a human quiz over BJJ-VQA questions."""

from __future__ import annotations

import json
import os
import zipfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Literal, TypedDict, get_args

import gradio as gr
from inspect_ai.log import EvalLog, list_eval_logs, read_eval_log
from inspect_ai.scorer import Score, value_to_float

if TYPE_CHECKING:
    from collections.abc import Callable

from bjj_vqa.schema import (
    Category,
    ExperienceLevel,
    SampleRecord,
    Subject,
    get_data_dir,
)

ALL_OPTION = "All"
EXPERIENCE_CHOICES = [ALL_OPTION, *get_args(ExperienceLevel)]
CATEGORY_CHOICES = [ALL_OPTION, *get_args(Category)]
SUBJECT_CHOICES = [ALL_OPTION, *get_args(Subject)]
_TO_FLOAT = value_to_float()

Outcome = Literal["correct", "wrong", "no_response"]


class QuizState(TypedDict):
    """Human quiz session state: position and answers by question id."""

    index: int
    answers: dict[str, str]


_OUTCOME_LABELS: dict[Outcome, str] = {
    "correct": "correct",
    "wrong": "wrong",
    "no_response": "no response",
}


@dataclass(frozen=True)
class SampleResult:
    """Single evaluated sample outcome with metadata."""

    id: str
    outcome: Outcome
    experience_level: str
    category: str
    subject: str

    @property
    def correct(self) -> bool:
        """Whether the model answered this sample correctly."""
        return self.outcome == "correct"


@dataclass(frozen=True)
class EvalRun:
    """Parsed evaluation run for a single model."""

    model: str
    created: datetime
    overall_accuracy: float
    samples: tuple[SampleResult, ...]

    def outcome_for(self, sample_id: str) -> Outcome | None:
        """Return this run's first-epoch outcome for one sample, if evaluated."""
        return next((s.outcome for s in self.samples if s.id == sample_id), None)


def _is_benchmark_log(log: EvalLog) -> bool:
    """Match completed main benchmark logs, excluding text-only ablations."""
    return log.status == "success" and log.eval.task.rsplit("/", maxsplit=1)[-1] == (
        "bjj_vqa"
    )


def _display_model(model: str) -> str:
    return model.removeprefix("openrouter/").removeprefix("hf-inference-providers/")


def _outcome(score: Score) -> Outcome:
    if _TO_FLOAT(score.value) == 1.0:
        return "correct"
    return "no_response" if score.reason == "no_response" else "wrong"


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
                id=str(sample.id),
                outcome=_outcome(score),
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


def load_questions(data_dir: Path) -> tuple[SampleRecord, ...]:
    """Load text-choice questions; empty when the dataset is missing or invalid.

    Image-choice records are skipped: the quiz shows one frame, so a human
    could not see those choices. A missing dataset must not take the
    leaderboard down with the quiz.
    """
    try:
        records = json.loads((data_dir / "samples.json").read_text(encoding="utf-8"))
        questions = tuple(SampleRecord.model_validate(record) for record in records)
    except OSError, ValueError:
        return ()
    return tuple(
        q
        for q in questions
        if all(isinstance(choice, str) or choice.image is None for choice in q.choices)
    )


def filter_questions(
    questions: tuple[SampleRecord, ...],
    *,
    experience_level: str = ALL_OPTION,
    category: str = ALL_OPTION,
    subject: str = ALL_OPTION,
) -> tuple[SampleRecord, ...]:
    """Keep questions matching the selected filters."""
    return tuple(
        q
        for q in questions
        if experience_level in {ALL_OPTION, q.experience_level}
        and category in {ALL_OPTION, q.category}
        and subject in {ALL_OPTION, q.subject}
    )


def choice_labels(question: SampleRecord) -> list[tuple[str, str]]:
    """Return (label, letter) pairs for a question's choices."""
    return [
        (f"{letter}. {text}", letter)
        for letter, text in zip("ABCD", question.choice_texts(), strict=False)
    ]


def reveal_markdown(
    question: SampleRecord,
    picked: str,
    runs: list[EvalRun],
) -> str:
    """Describe the answer, the human pick, and each model's outcome."""
    verdict = "Correct." if picked == question.answer else "Wrong."
    lines = [f"**{verdict}** Answer: **{question.answer}**."]
    for run in sorted(runs, key=lambda r: r.model):
        outcome = run.outcome_for(question.id)
        if outcome is not None:
            lines.append(f"- {run.model}: {outcome.replace('_', ' ')}")
    lines.extend(["", f"[Source video]({question.source})"])
    return "\n".join(lines)


def _filter_row() -> tuple[gr.Dropdown, gr.Dropdown, gr.Dropdown]:
    with gr.Row():
        experience = gr.Dropdown(
            choices=EXPERIENCE_CHOICES,
            value=ALL_OPTION,
            label="Experience Level",
        )
        category = gr.Dropdown(
            choices=CATEGORY_CHOICES,
            value=ALL_OPTION,
            label="Category",
        )
        subject = gr.Dropdown(
            choices=SUBJECT_CHOICES,
            value=ALL_OPTION,
            label="Subject",
        )
    return experience, category, subject


def _tags(question: SampleRecord) -> list[str]:
    values = (question.experience_level, question.category, question.subject)
    return list(dict.fromkeys(value.replace("_", " ") for value in values))


def _leaderboard_tab(runs: list[EvalRun]) -> None:
    def update(
        experience_level: str,
        category: str,
        subject: str,
    ) -> list[list[str]]:
        return leaderboard_rows(
            runs,
            experience_level=experience_level,
            category=category,
            subject=subject,
        )

    filters = _filter_row()
    table = gr.Dataframe(
        headers=["Model", "Accuracy", "Samples"],
        value=leaderboard_rows(runs),
        interactive=False,
    )
    for dropdown in filters:
        dropdown.change(fn=update, inputs=list(filters), outputs=table)


def _record_answer(
    matched: tuple[SampleRecord, ...],
    quiz: QuizState,
    picked: str,
) -> QuizState:
    """Record the first pick for the current question; later picks do not count."""
    current = min(max(quiz["index"], 0), len(matched) - 1)
    answers = quiz["answers"]
    if matched[current].id not in answers:
        answers = {**answers, matched[current].id: picked}
    return {"index": current, "answers": answers}


def _questions_tab(
    data_dir: Path,
    runs: list[EvalRun],
) -> tuple[list[gr.Component], Callable[[], tuple[object, ...]]]:
    questions = load_questions(data_dir)
    by_id = {q.id: q for q in questions}

    filters = _filter_row()
    position = gr.Markdown()
    tags = gr.CheckboxGroup(choices=[], label="Tags", interactive=False)
    image = gr.Image(label="Frame", interactive=False)
    prompt = gr.Markdown()
    choices = gr.Radio(choices=[], label="Your answer")
    reveal = gr.Markdown()
    score = gr.Markdown()
    with gr.Row():
        previous_button = gr.Button("Previous")
        next_button = gr.Button("Next")
    state = gr.State({"index": 0, "answers": {}})

    def render(
        experience_level: str,
        category: str,
        subject: str,
        quiz: QuizState,
    ) -> tuple[object, ...]:
        matched = filter_questions(
            questions,
            experience_level=experience_level,
            category=category,
            subject=subject,
        )
        answered = {
            qid: picked for qid, picked in quiz["answers"].items() if qid in by_id
        }
        correct = sum(picked == by_id[qid].answer for qid, picked in answered.items())
        score_text = f"Score {correct} / {len(answered)}" if answered else ""
        if not matched:
            return (
                "",
                gr.CheckboxGroup(choices=[], value=[]),
                None,
                "No questions match these filters.",
                gr.Radio(choices=[], value=None),
                "",
                score_text,
                {"index": 0, "answers": answered},
            )
        current = min(max(quiz["index"], 0), len(matched) - 1)
        question = matched[current]
        picked = answered.get(question.id)
        return (
            f"{current + 1} / {len(matched)}",
            gr.CheckboxGroup(choices=_tags(question), value=_tags(question)),
            str(data_dir / question.image) if question.image is not None else None,
            question.question,
            gr.Radio(choices=choice_labels(question), value=picked),
            reveal_markdown(question, picked, runs) if picked is not None else "",
            score_text,
            {"index": current, "answers": answered},
        )

    def reset(
        experience_level: str,
        category: str,
        subject: str,
        quiz: QuizState,
    ) -> tuple[object, ...]:
        return render(experience_level, category, subject, {**quiz, "index": 0})

    def previous(
        experience_level: str,
        category: str,
        subject: str,
        quiz: QuizState,
    ) -> tuple[object, ...]:
        moved: QuizState = {**quiz, "index": quiz["index"] - 1}
        return render(experience_level, category, subject, moved)

    def next_question(
        experience_level: str,
        category: str,
        subject: str,
        quiz: QuizState,
    ) -> tuple[object, ...]:
        moved: QuizState = {**quiz, "index": quiz["index"] + 1}
        return render(experience_level, category, subject, moved)

    def answer(
        picked: str | None,
        experience_level: str,
        category: str,
        subject: str,
        quiz: QuizState,
    ) -> tuple[object, ...]:
        matched = filter_questions(
            questions,
            experience_level=experience_level,
            category=category,
            subject=subject,
        )
        if picked is not None and matched:
            quiz = _record_answer(matched, quiz, picked)
        return render(experience_level, category, subject, quiz)

    outputs = [position, tags, image, prompt, choices, reveal, score, state]
    inputs = [*filters, state]
    for dropdown in filters:
        dropdown.change(fn=reset, inputs=inputs, outputs=outputs)
    previous_button.click(fn=previous, inputs=inputs, outputs=outputs)
    next_button.click(fn=next_question, inputs=inputs, outputs=outputs)
    choices.change(fn=answer, inputs=[choices, *inputs], outputs=outputs)

    def load() -> tuple[object, ...]:
        return render(ALL_OPTION, ALL_OPTION, ALL_OPTION, {"index": 0, "answers": {}})

    return outputs, load


def build_app(
    logs_dir: Path | None = None,
    data_dir: Path | None = None,
) -> gr.Blocks:
    """Create the BJJ-VQA Gradio app with leaderboard and questions tabs."""
    resolved_logs = logs_dir or Path(os.getenv("BJJ_VQA_LOGS_DIR") or "logs")
    resolved_data = get_data_dir(data_dir)

    runs = load_runs(resolved_logs)
    app = gr.Blocks(title="BJJ-VQA")
    with app, gr.Tabs():
        with gr.Tab("Leaderboard"):
            _leaderboard_tab(runs)
        with gr.Tab("Questions"):
            outputs, load = _questions_tab(resolved_data, runs)
        app.load(fn=load, outputs=outputs)
    return app


if __name__ == "__main__":
    build_app().launch()
