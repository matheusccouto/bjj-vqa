"""On-demand question quality backpressure for BJJ-VQA.

Combines deterministic format checks with text-only System One (`JevEval`)
anti-gaming checks via Hugging Face Inference (`hf auth login` / `HF_TOKEN`,
preferred) or OpenRouter (`OPENROUTER_API_KEY`, fallback).

Run all checks:
    uv run --group evals pytest evals/

Filter to a single question while authoring:
    uv run --group evals pytest evals/ -k "00001"
"""

from __future__ import annotations

import json
import os
import re

import pytest
from deepeval import assert_test
from deepeval.metrics import JevEval
from deepeval.metrics.jev_eval import Noul
from deepeval.models.system_one import TypeSafeModel
from deepeval.test_case import LLMTestCase, SingleTurnParams
from huggingface_hub import get_token

from bjj_vqa.schema import SampleRecord, get_data_dir

HF_ROUTER_BASE_URL = "https://router.huggingface.co"
HF_DEFAULT_MODEL = "Cloudflare/clef-2"
OPENROUTER_BASE_URL = "https://openrouter.ai/api"
OPENROUTER_DEFAULT_MODEL = "typesafe/jev-1.16"

FORBIDDEN_WORDS_RE = re.compile(
    r"\b(usually|sometimes|often|generally|typically|but|although|however|yet)\b",
    re.IGNORECASE,
)
MAX_LENGTH_RATIO = 2.5
DEFAULT_THRESHOLD = 0.7


def _load_questions() -> list[SampleRecord]:
    samples_path = get_data_dir() / "samples.json"
    raw = json.loads(samples_path.read_text(encoding="utf-8"))
    return [SampleRecord.model_validate(item) for item in raw]


def _format_question(record: SampleRecord) -> str:
    texts = record.choice_texts()
    choices = "\n".join(
        f"{letter}) {text}" for letter, text in zip("ABCD", texts, strict=False)
    )
    answer_text = texts["ABCD".index(record.answer)]
    context = f"Context: {record.context}\n" if record.context else ""
    return (
        f"{context}Question: {record.question}\n"
        f"Choices:\n{choices}\n"
        f"Marked answer ({record.answer}): {answer_text}"
    )


def _build_system_one_model() -> TypeSafeModel:
    """Create a DeepEval TypeSafeModel pointed at HF Router or OpenRouter."""
    model_override = os.environ.get("BJJ_VQA_EVAL_MODEL")
    base_url_override = os.environ.get("BJJ_VQA_EVAL_BASE_URL")

    if hf_token := get_token():
        return TypeSafeModel(
            model=model_override or HF_DEFAULT_MODEL,
            api_key=hf_token,
            base_url=base_url_override or HF_ROUTER_BASE_URL,
            compression=False,
        )

    if or_key := os.environ.get("OPENROUTER_API_KEY"):
        return TypeSafeModel(
            model=model_override or OPENROUTER_DEFAULT_MODEL,
            api_key=or_key,
            base_url=base_url_override or OPENROUTER_BASE_URL,
            compression=False,
        )

    pytest.fail(
        "Authenticate with `hf auth login` (or set HF_TOKEN / OPENROUTER_API_KEY) "
        "to run System One quality evals",
    )


_QUESTION_BY_ID = {q.id: q for q in _load_questions()}


@pytest.fixture(scope="session")
def quality_metric() -> JevEval:
    """Build the calibrated System One anti-gaming metric once per session."""
    threshold = float(os.environ.get("BJJ_VQA_EVAL_THRESHOLD") or DEFAULT_THRESHOLD)
    return JevEval(
        name="QuestionQuality",
        evaluation_params=[SingleTurnParams.INPUT],
        questions=[
            Noul(
                "Reading only the question text without seeing any image, a BJJ "
                "practitioner cannot eliminate two or more choices based on hints "
                "or technique names leaked in the stem.",
            ),
            Noul(
                "Answering this question reliably requires seeing the accompanying "
                "image; BJJ domain knowledge plus the text alone is not enough.",
            ),
            Noul(
                "All four choices are coherent, plausible BJJ coaching cues with "
                "no grammatical mismatch or obvious nonsense distractor.",
            ),
            Noul(
                "The marked answer does not stand out from the distractors through "
                "extra specificity, hedging, or giveaway phrasing.",
            ),
        ],
        system_one_model=_build_system_one_model(),
        threshold=threshold,
    )


@pytest.mark.parametrize("question_id", list(_QUESTION_BY_ID))
def test_format_compliance(question_id: str) -> None:
    """Enforce deterministic anti-bias formatting rules on every question."""
    record = _QUESTION_BY_ID[question_id]
    if not all(isinstance(c, str) for c in record.choices):
        # Minimal pair: image choices carry no text to game; the context
        # and question are the only text surface, checked by the metric.
        assert record.context, f"{question_id}: minimal pair needs a context"
        return
    lengths = [len(c.strip()) for c in record.choices if isinstance(c, str)]
    answer_idx = "ABCD".index(record.answer)
    other_lengths = [length for i, length in enumerate(lengths) if i != answer_idx]

    assert lengths[answer_idx] <= max(other_lengths), (
        f"{question_id}: correct answer ({record.answer}) is strictly the longest"
    )
    assert min(lengths) > 0, f"{question_id}: empty choice text"
    assert max(lengths) / min(lengths) <= MAX_LENGTH_RATIO, (
        f"{question_id}: choice lengths too unbalanced ({min(lengths)}..{max(lengths)})"
    )

    text_choices = [c for c in record.choices if isinstance(c, str)]
    for letter, choice in zip("ABCD", text_choices, strict=False):
        match = FORBIDDEN_WORDS_RE.search(choice)
        assert match is None, (
            f"{question_id}: choice {letter} contains forbidden word '{match.group(0)}'"
        )


@pytest.mark.parametrize("question_id", list(_QUESTION_BY_ID))
def test_unbiased_question(
    question_id: str,
    quality_metric: JevEval,
) -> None:
    """Verify via calibrated System One probabilities that text alone cannot game it."""
    formatted = _format_question(_QUESTION_BY_ID[question_id])
    assert_test(LLMTestCase(input=formatted), [quality_metric])
