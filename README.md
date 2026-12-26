---
pretty_name: BJJ-VQA
license: cc-by-sa-4.0
tags:
  - vision-language-models
  - visual-question-answering
  - benchmark
  - inspect-ai
  - bjj
  - brazilian-jiu-jitsu
task_categories:
  - visual-question-answering
language:
  - en
size_categories:
  - n<1K
configs:
  - config_name: default
    data_files:
      - split: test
        path: data/test-*
---

# BJJ-VQA

A Visual Question Answering benchmark testing whether Vision-Language Models can reason about Brazilian Jiu-Jitsu mechanics from still frames, not just recognize technique names.

Each question pairs a frame from a Creative Commons instructional video with four choices. Answering correctly requires both reading the image and applying BJJ domain knowledge.

Dataset: [huggingface.co/datasets/couto/bjj-vqa](https://huggingface.co/datasets/couto/bjj-vqa) · Task spec: [`eval.yaml`](eval.yaml)

## Setup

```bash
uv sync
```

## Run an evaluation

```bash
uv run inspect eval src/bjj_vqa/task.py@bjj_vqa --model hf-inference-providers/google/gemma-4-31B-it
uv run inspect view
```

To run the text-only ablation (no images):

```bash
uv run inspect eval src/bjj_vqa/task.py@bjj_vqa_no_images --model hf-inference-providers/google/gemma-4-31B-it
```

Any provider supported by [inspect-ai](https://inspect.aisi.org.uk/providers.html) works (including `openrouter/<model>`).

## App

```bash
uv run python -m bjj_vqa.app
```

Two tabs. Leaderboard reads `bjj_vqa` `.eval` logs from `logs/` (override with `BJJ_VQA_LOGS_DIR`) and filters by `experience_level`, `category`, and `subject`. Questions is a human quiz over the dataset: answer a question to reveal the correct choice and each model's outcome on it. The first answer counts; image-choice questions are skipped.

## Question quality backpressure

Question quality checks combine deterministic format rules with calibrated System One (`JevEval`) checks via Hugging Face Inference (`hf auth login` / `HF_TOKEN`) or OpenRouter (`OPENROUTER_API_KEY`):

```bash
uv run --group evals pytest evals/
```

## Dataset validation & publishing

```bash
uv run bjj-vqa validate
uv run bjj-vqa publish --repo couto/bjj-vqa --tag v0.2.0
```

Source attributions live in [`data/sources.json`](data/sources.json).

## Limitations

- **Single-frame only**: Still frames do not capture motion or transition timing.
- **English only**: Questions and choices are in English.
- **Small initial set**: Early questions come from a single channel and are being rebuilt with stricter quality checks; interpret small-bucket accuracy with care.

## Citation

```bibtex
@dataset{bjj_vqa_2026,
  author  = {Matheus Couto},
  title   = {BJJ-VQA: Brazilian Jiu-Jitsu Visual Question Answering Benchmark},
  year    = {2026},
  url     = {https://huggingface.co/datasets/couto/bjj-vqa},
  license = {CC BY-SA 4.0}
}
```

**Code**: GPL-3.0 · **Dataset**: CC BY-SA 4.0
