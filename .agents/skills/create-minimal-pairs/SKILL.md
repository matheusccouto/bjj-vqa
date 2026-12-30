---
name: create-minimal-pairs
description: Author a minimal-pair BJJ-VQA item for data_pairs, two near-identical mannequin images differing in one mechanically meaningful detail, audited for anatomy and gated by the no-image ablation. Use when adding pairs, expanding coverage, or checking whether a candidate pair counts as a benchmark item.
---

# Create a minimal pair

A pair measures whether a model can look at a position and tell the mechanically right configuration from the wrong one.
The two images differ in exactly one detail that changes the mechanics, the question is the same for both, and only looking resolves it.
Scoring is double-hit: the pair runs in both side orders and counts only when both are right, so guessing scores 25% and side bias scores zero.

## 1. Pick the concept

Choose one mechanical detail with an unambiguous better side, such as a posted base hand, a forearm frame, head height for pressure, hip weight in a pin, or an elbow tucked to the ribs.
The wrong side must be worse for a physical reason a coach would state in one sentence, not merely unusual or lower percentage.
Check the wrong configuration is not itself a taught variant before rendering: a leg across the chest instead of the face in an armbar still pins, so that pair was rejected after two edits, while a leg lifted off the body entirely would have been unambiguous.
Releasing one hand of a clasp leaves a hand-to-forearm grip, itself a taught lock, and releasing both hands in edits lost a hand from the render, so a clasp concept needs a wrong side where no grip remains and both hands stay accounted for.
Reject concepts that need motion, that a text description resolves, or that ask whose limb is whose, since limb ownership is generic perception and stays out.
Check coverage before authoring: spread pairs across subjects, levels, and gi versus no-gi, and alternate the correct side so A and B stay balanced.
`data_pairs/NEW_PAIRS.md` is the concept inventory; scan its entries so the new detail does not repeat a concept already in the set, since the record text deliberately never names the detail.
Scan `data_pairs/samples.json` ids and source timestamps too, since the seed pairs carry `-choice` ids, live in `data_pilot/manifest.json`, and never appear in `NEW_PAIRS.md`; a collar-grip pair was rendered clean on both sides before the seed covering that exact frame and concept turned up.

Done when the changed detail, the better side, and the one-sentence mechanical reason are written down before any image exists.

## 2. Get an attributed source frame

Reuse an attributed frame from `data/` when one shows the concept, or take a new frame from a Creative Commons instructional video following `.agents/skills/create-questions/SKILL.md` steps 1 and 3.
Record the video URL, timestamp, title, creator, and license; the entry lands in `data_pairs/sources.json` in step 5.
The source frame anchors the correct configuration, so it must show the detail clearly, unoccluded, at a readable angle.

Done when the frame shows the correct detail and its attribution is complete.

## 3. Render both sides

Render the correct side from the source frame with `.agents/skills/mannequin-rerender/SKILL.md`, hero red and opponent blue.
Produce the wrong side by editing the correct render so only the chosen detail changes, keeping framing, camera, occlusion, and every other limb fixed.
Name the moved part's destination and the visible gap it must open, not just the direction: three edits failed to flare a tucked elbow until the prompt placed the elbow under the extended shoulder line with background visible between upper arm and ribs, and then one edit moved it with the rest of the frame untouched.
Regenerate from the template plus source only when repeated edits fail to move the detail, and record the composition difference as a residual.
A limb crossing the opponent's body line resists editing away, since every intermediate position still crosses that line; two edits of an armbar leg over the face only straightened it across the neck, so plan such a wrong side as a regeneration or pick a detail with somewhere unambiguous to go.
A load-bearing post resists removal the same way: three edits removing an elbow post propping a side-lying torso kept the post, left it as a stump, or stretched it into a diagonal strut that still props, so pick a detail the pose does not structurally need.
Name the files `data_pairs/images/<id>-pair-a.webp` and `<id>-pair-b.webp`, with `<id>` an 8-char hex string.
Both sides share pixel dimensions and encoding pipeline, since a size or quality difference between sides is a visual tell; `validate` rejects mismatched dimensions.
Re-encode both final sides together through Pillow, `Image.open(side).convert("RGB").save(side, "WEBP", quality=100)`, which strips metadata and puts both sides in RGB mode at the same quality.
The wrong side tends to carry more image entropy (extra space or a raised limb), so its file is usually larger, 9 of the first 10 pairs; that is content, not encoding, and no padding trick fixes it honestly.
Measured 2026-12-29 on 78 pairs, correct side smaller in 67: re-encoding at quality 60 or 30 left 66 and 62, resizing to 768 or 512 wide left 60 and 51 while erasing the small changed detail the item tests, so quality 100 at full size stays and the tell stands recorded, since the eval harness shows the model pixels, not byte counts.

Done when the two renders differ only in the chosen detail, or every extra difference is named as a residual.

## 4. Audit the anatomy

Audit each render as a skeleton chain per athlete, counting sleeves and pant legs alongside body parts, exactly as the mannequin-rerender skill prescribes.
Run `uv run .agents/skills/mannequin-rerender/scripts/pose_check.py <render>` as backpressure; entangled ground poses merge or split in the detector, so the chain audit decides and the detector only flags.
Count the hands yourself on the final renders, since an extra hand has escaped automated checks before.
Run the blind trace from the mannequin-rerender skill when the pose is entangled or a chain is ambiguous, and view the rendered overlay rather than trusting the trace as text.
Compare the two sides against each other: any difference beyond the chosen detail is either fixed or written down as a residual.
Measure the change with `uv run .agents/skills/create-minimal-pairs/scripts/pair_diff.py <side-a> <side-b>` and record the changed share in the log; edited pairs measured 2.8-6.5%, while a regenerated composition measured 16.7% and is not minimal however clean each render looks alone.
A doubtful mass, an empty cuff, a missing foot at a visible cuff, or a disconnected sleeve gets fixed by a single-detail edit applied identically to both sides, then re-measured, since the same defect on both sides is still a defect.

Done when every visible segment belongs to exactly one chain in both renders and residuals are named.

## 5. Write the record

Append one record to `data_pairs/samples.json` matching `SampleRecord` in `src/bjj_vqa/schema.py`:

```json
{
  "id": "<id>-pair",
  "image": null,
  "context": "You are the red athlete ... your goal is ...",
  "question": "Which visible configuration ...?",
  "choices": [
    {"id": "a", "correct": true, "image": "images/<id>-pair-a.webp"},
    {"id": "b", "correct": false, "image": "images/<id>-pair-b.webp"}
  ],
  "answer": "A",
  "experience_level": "beginner",
  "category": "gi",
  "subject": "guard",
  "types": ["image_choice", "minimal_pair"],
  "source": "https://www.youtube.com/watch?v=<video>&t=<seconds>s",
  "timestamp": 0
}
```

The context names the perspective and the goal, and the question asks which visible configuration serves that goal.
Neither text names the changed detail, the technique, or anything that lets a reader answer without the images.
Enumerated values: `subject` is guard, controls, submissions, takedowns, passing, or escapes; `experience_level` is beginner, intermediate, or advanced; `category` is gi, no_gi, or both.
Append the record by editing the JSON text in place, never by loading and re-dumping the whole file, which reformats every existing record.
Add the source to `data_pairs/sources.json` when it is not already there.
Log the pair at the end of `data_pairs/NEW_PAIRS.md` under a `## <id>-pair (<subject>, answer <A or B>, <level>, <category>)` heading: concept, changed feature, why the wrong side is worse, source, audit outcome with hand and foot counts, gate outcome, and residuals.

Done when the record, attribution, and log entry exist and the text alone gives nothing away.

## 6. Run the gates

```bash
uv run bjj-vqa validate --data-dir data_pairs
export HF_TOKEN="$(~/.local/bin/op read 'op://Muse/Hugging Face/credencial')"
BJJ_VQA_DATA_DIR=$PWD/data_pairs uv run inspect eval \
  src/bjj_vqa/task.py@bjj_vqa_pairs_no_images \
  --model 'hf-inference-providers/Qwen/Qwen4-35B-A3B:cheapest' \
  --max-tokens 2048 --reasoning-effort low
BJJ_VQA_DATA_DIR=$PWD/data_pairs uv run inspect eval \
  src/bjj_vqa/task.py@bjj_vqa_pairs \
  --model 'hf-inference-providers/Qwen/Qwen4-35B-A3B:cheapest' \
  --max-tokens 2048 --reasoning-effort low
```

OpenRouter credits ran out on 2026-12-28, so the gate model runs on
Hugging Face Inference Providers with the token read into the
environment only, never into a file.
Calibration on 34 pairs: with images accuracy 0.794, double_hit 0.735;
no images 0.529/0.265, at the guessing floor.
A repeat with-image run scored identically with 5 of 68 answers
flipping, so trust the aggregate and treat single-item gate outcomes
as noisy.

`validate` enforces the pair invariants: exactly two distinct image choices with ids a and b, equal dimensions, format, mode, and image metadata, sides differing in 0.1-15% of pixels (a re-encode of one render is not a pair, and a regenerated composition at 16.7% is not minimal), no image reused across pairs, no main image, non-blank context, record timestamp agreeing with a readable `t=` in the source URL, no unknown record fields, no side named in the text, the printed types, or the image metadata, and no verdict named in a filename, record id, or metadata, since any of those leaks the answer without looking, no animated or undecodable image, no bytes appended past the image container, no duplicate JSON key silently overriding a field, no pair text duplicated from another pair, no duplicated source entry leaving attribution ambiguous, and no blank type or source attribution.
Side-leak matching folds fullwidth letters and drops zero-width marks first, and punctuation between the noun and the side ("option: A", "image #1") still counts as naming a side.
Position phrasings ("the one on the left", "the left-hand image", "the A side"), a type that is just an order word ("first"), an order-naming filename ("first-image"), and separator or zero-width evasions in filenames, ids, and metadata all count as leaks too, and appended bytes hide behind no fake container end: the WebP, PNG, and JPEG containers are walked chunk by chunk and marker by marker, so an inflated RIFF size or a second end marker after the verdict still fails.
Verdict phrasings without a side noun leak the same way: "prefer the latter", "the winning configuration", "the second is correct", "B wins", "the A one", and winning/chosen/preferred/selected in a filename, type, or id all fail validate.
Lookalike Cyrillic or Greek letters, roman numerals ("option II"), bare order filenames or ids ("first.jpg", "render-1.jpg", "first-pair"), a bare order word in identical metadata, and mismatched file extensions between sides all fail validate too.
Top/bottom position ("the one at the top"), alpha/beta labels, penultimate and second-to-last, verdict adjectives before a side noun ("the superior configuration", "the optimal image", "the ideal one"), bare top/bottom/alpha/beta filenames and ids, and a verdict carried in a metadata key rather than its value all fail validate too.
Last, opening, closing, and compass position ("the last image", "the image on the west"), mentioned-order ("the first-mentioned image"), Portuguese side names ("a primeira imagem", "a imagem da esquerda", "a opcao A"), a bare verdict without a side noun ("the left is correct"), transparent pixels hiding part of a side, and image formats outside WebP, JPEG, and PNG, whose containers the appended-byte walk does not cover, all fail validate too.
A knee-alignment detail resists the wrong-side edit: collapsing a planted knee inward (e3b867a7, DDtR7gEI3hc t=124) twice moved the knee outward into a wide lunge instead, itself a taught base, so that pair was not published; pick a detail with somewhere unambiguous to go.
Order synonyms leak too: "the previous image", "shown earlier", "the 1st image", "go with A", "the latter is correct", "the better side is the left", "the first side", and a bare earlier/previous type or filename all fail, while ordinary technique text such as "take the first grip" stays allowed.
A frame whose leg drapes over the opponent's back with its root hidden behind both torsos can render with a duplicated shin segment and a leg chain no blind trace can connect to the hip; that frame (AybfgO8HO6o t=37) was rejected after two traces, so prefer frames where every leg root is visible or occluded by one named shape.
Run `uv run .agents/skills/create-minimal-pairs/scripts/tell_audit.py data_pairs` from time to time to measure aggregate visual tells: at 102 pairs file size predicted the correct side 88% of the time while contrast, saturation, and luminance each predicted 62% with sub-1% median differences, and identical blur, downscale, or noise on both sides did not move the contrast tell, so it is content, not encoding, and no post-processing fix is honest.
The no-image ablation is the acceptance gate: double-hit stays near the 25% guessing floor, otherwise the text leaks and the pair gets rewritten or dropped.
The with-image run shows the item is solvable by looking; a pair no model can solve while the anatomy audit passes is a finding about the model, and a pair a human cannot solve is a defect in the item.
Read how the new pair itself scored from the newest `.eval` log per task in `logs/`: `inspect_ai.log.read_eval_log` gives samples whose metadata carries `pair_id` and `variant` (original or swapped), with the model answer in the output completion.
Record both aggregates with the model name, date, pair count, and the new pair's own outcome in both runs, appended to `data_pairs/README.md` in the established gate-check paragraph format.

Done when validation passes, the no-image double-hit sits near chance, and the numbers are recorded.
