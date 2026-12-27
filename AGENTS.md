# AGENTS.md

## Verification

Run before finishing any change:

```bash
uv run ruff format --check
uv run ruff check
uv run ty check
uv run pytest
uv run bjj-vqa validate
```

## Commands

- Run benchmark eval: `uv run inspect eval src/bjj_vqa/task.py@bjj_vqa --model hf-inference-providers/<model>`
- Run question quality evals: `uv run --group evals pytest evals/`
- Run leaderboard app: `uv run python -m bjj_vqa.app`

## Rules

- Do not weaken `ruff` or `ty` rules in `pyproject.toml` or add `# noqa` / `# ty: ignore` suppressions without a specific reason.
- Keep `eval.yaml` and `README.md` YAML frontmatter valid for HuggingFace Community Evals.
- When adding or editing benchmark questions, follow `.agents/skills/create-questions/SKILL.md`.
- When adding minimal pairs to `data_pairs/`, follow `.agents/skills/create-minimal-pairs/SKILL.md`.
- Keep `data/sources.json` updated with attribution for every video referenced in `data/samples.json`.

## Docs

- inspect-ai: https://inspect.aisi.org.uk/llms.txt
- uv: https://docs.astral.sh/uv/llms.txt
- ruff: https://docs.astral.sh/ruff/llms.txt
- ty: https://docs.astral.sh/ty/llms.txt
- pytest: https://docs.pytest.org/en/stable/_sources/index.rst.txt
- DeepEval: https://docs.confident-ai.com/llms.txt
- HuggingFace Hub: https://huggingface.co/docs/hub/llms.txt
