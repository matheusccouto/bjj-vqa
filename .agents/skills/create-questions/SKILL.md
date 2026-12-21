---
name: create-questions
description: Author or revise BJJ-VQA benchmark questions from Creative Commons instructional videos, extract still frames, update dataset attribution, and verify question quality against anti-gaming evals.
---

# Create BJJ-VQA Questions

## 1. Verify license and fetch video locally

Antigravity watches local video files natively via `read_file`, not remote YouTube URLs. Download to `/tmp/` and verify the license first:

```bash
yt-dlp --dump-json --no-download "<youtube_url>" | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d.get("title"), "|", d.get("uploader"), "|", d.get("license"))'
yt-dlp -f "best[height<=720][ext=mp4]/best[height<=720]" -o "/tmp/bjj_video.%(ext)s" "<youtube_url>"
```

Only proceed if the video is `cc_by`, `cc_by_sa`, or explicitly `permissioned`.

## 2. Watch the video and pick visual concepts

Use `read_file` on `/tmp/bjj_video.mp4` (`ContentLayers: ["frames", "transcript"]`, `FPS: 0.2` to skim, then higher `FPS` around candidate moments).

Select 3 to 8 concepts where a single still frame shows a concrete mechanical detail the instructor explains *why* it matters. Skip concepts that require motion or can be answered without seeing the frame.

## 3. Extract and inspect still frames

For each selected timestamp (seconds), extract a single frame (`<=720p`) named with an 8-char hex UUID:

```bash
ffmpeg -y -ss <seconds> -i /tmp/bjj_video.mp4 -vframes 1 -q:v 2 data/images/<id>.jpg
```

Open every extracted image with `read_file` to confirm the key grip, angle, or limb placement is clearly visible. Adjust `<seconds>` if blurred or occluded.

## 4. Write unbiased questions

**Core validity rule**: Answering correctly must require **both** the image and BJJ domain knowledge. If text alone or the image alone suffices, rewrite or discard.

**Stem formats** (mix both across the dataset):
- **COMPLETION**: Finish an instructor statement naturally; choices are endings.
- **CLASSIFICATION**: Ask what role, priority, or effect a visible detail has.
- Do not name the technique or position in the stem when the image carries that context.

**Four option types** (one of each per question):
- **CORRECT**: The mechanical outcome the instructor taught.
- **WRONG-CONTEXT**: Real BJJ principle, wrong position or goal.
- **WRONG-MECHANISM**: Right outcome, wrong physical reason.
- **WRONG-DIRECTION**: Right mechanism, reversed effect.

**Format rules** (enforced deterministically in `evals/`):
- Exactly 4 choices labeled A–D, similar in length, reading like confident coaching cues.
- The correct answer must **not** be strictly longer than all distractors.
- No hedge words (`usually`, `sometimes`, `often`, `generally`, `typically`) or contrast words (`but`, `although`, `however`, `yet`) inside choices.
- Spread correct answer letters across A/B/C/D.

## 5. Update dataset files

1. Append each record to `data/samples.json` matching `SampleRecord` in `src/bjj_vqa/schema.py` (`id`, `image`, `question`, `choices`, `answer`, `experience_level`, `category`, `subject`, `source`, `timestamp`).
2. Add the video entry (`url`, `title`, `creator`, `license_type`) to `data/sources.json` if not already present.

## 6. Run backpressure gates

```bash
uv run bjj-vqa validate
uv run --group evals pytest evals/ -k "<question_id>"
```

Do not accept a question until both `bjj-vqa validate` and `evals/` pass. Revise any failing stem or distractor and re-run until green. Remove `/tmp/bjj_video.*` when finished.
