# Mannequin pilot 001 — report

Draft pilot only. Nothing here is a production record: `data/samples.json` and the
existing 88 questions are untouched. The pilot lives in `data_pilot/` with
`samples.json` (10 records), `sources.json` (5 attributed CC source videos),
`images/` (15 mannequin renders), `overlays/` (10 render-over-source blends), and
`manifest.json` (per-record provenance, inventories, and residual mismatches).

## What was built

### Group A — five existing-question mannequin conversions

Each record copies the original with id `<original-id>-mnq`, changing only `id` and
`image`; question, choices, answer, and metadata are preserved exactly (verified
programmatically) for an original-versus-mannequin comparison. Hero is red, opponent
is blue; gi template for gi frames, no-gi template for the no-gi frame.

| Pilot id | Source frame | Template | Hero (red) |
| --- | --- | --- | --- |
| `af300f3d-mnq` | `af300f3d` (takedowns) | gi | White-gi player pushing up under the attacker's chin |
| `bb6f9f80-mnq` | `bb6f9f80` (guard) | gi | Blue-gi bottom player pinning the passer's wrist |
| `0479f936-mnq` | `0479f936` (guard) | gi | Standing player in closed guard |
| `f9ea4e86-mnq` | `f9ea4e86` (guard) | gi | Blue-gi bottom player, upper leg wedged on torso |
| `c9a180c7-mnq` | `c9a180c7` (takedowns) | no-gi | Right athlete with collar tie and wrist control |

Candidate selection: the four named candidates were all kept after checking each
record against its frame; the marked answer matches the visible contact in each
case (rationale per record in `manifest.json`). No candidate was replaced. The
fifth, no-gi record `c9a180c7` was selected from the 15 `no_gi` records after
inspecting frames: it is standing, every limb is visible and unoccluded, and its
source video differs from the other four. One ownership correction came from the
render worker on `f9ea4e86`: by sleeve evidence the low gripping hand belongs to
the top player and the collar fist to the bottom player; the render follows that.

Known weak point: in `0479f936` the stepped-up leg the question asks about is
largely occluded in the source frame and essentially hidden behind the bottom
player's legs in the render. It was kept because it was a named candidate and the
occlusion exists in the original too, but a reviewer may reasonably drop or
replace this record before any production use.

### Group B — five new binary image-choice questions

Each record has a standalone `context` (perspective plus mechanical goal, correct
pose not revealed), a question asking which visible configuration provides a named
current mechanical outcome, and two structured image choices with exactly one
correct. The incorrect image was edited from the correct render changing exactly
one mechanically meaningful feature. Correct answers are balanced A/B/A/B/A.
Five distinct source frames across five source videos; each concept targets a
different mechanical feature than that frame's original question.

| Pilot id | Concept | Correct | Single changed feature in the incorrect image |
| --- | --- | --- | --- |
| `c2304c11-choice` | Staggered stance base | A | Feet squared side by side at the same depth |
| `7e35504c-choice` | Hands clasped around captured leg | B | Hands unclasped; one hand hangs at the hero's side |
| `ad65d097-choice` | Collar grip holding posture down | A | Gripping hand released, palm-down on the mat beside the hip |
| `858c7bc9-choice` | Shin across abdomen as distance frame | B | Top leg lowered flat on the mat |
| `e3b867a7-choice` | Both legs hooked over the back | A | One raised leg lowered flat on the mat |

Why each incorrect pose is worse, source URL/timestamp, inventories, and residual
mismatches are in `manifest.json`.

## Method and substitutions

- Renders use the native image generation tool only (template first, source frame
  second, per `.agents/skills/mannequin-rerender/SKILL.md`). No paid image API was
  used. Each render was inspected at full size and blended over its source frame
  with ffmpeg (`overlays/`); residual mismatches are named per record in
  `manifest.json` rather than iterated away when mechanically unimportant.
- `evals/semantic_quality.py` and `src/bjj_vqa/quality.py` do not exist in this
  checkout, and there is no `semantic_issues()` function, so no calibrated
  semantic check was run or is claimed. Substitute: a fresh text-only worker ran
  the standalone-context shadow review for Group B (shadow choices
  `["Image A", "Image B"]`, criterion `missing_standalone_context`, curated
  context, no images shown). All five contexts passed without revision.
- The existing text-only quality eval (`evals/test_questions.py`, JevEval) needs
  Hugging Face or OpenRouter auth; neither credential was present in this
  environment, so it was not run. It also only loads `data/samples.json`, not the
  pilot.
- `yt-dlp` is not installed, so no new frames were extracted. Group B concepts
  reuse existing extracted frames from `data/images/` (already attributed CC
  videos in `data/sources.json`) as source frames for new concepts. Original
  frames were not copied into `data_pilot/`; only mannequin renders are included.
- Schema: `SampleRecord` gained an optional `context` field, rendered by
  `format_question` when present, with a focused test. Records without `context`
  render exactly as before.

## Verification

All green on this branch:

```bash
uv run ruff format --check                     # 17 files already formatted
uv run ruff check                              # all checks passed
uv run ty check                                # all checks passed
uv run pytest                                  # 22 passed
uv run bjj-vqa validate                        # OK: 88 records, 17 sources
uv run bjj-vqa validate --data-dir data_pilot  # OK: 10 records, 5 sources
```

`pytest` was run with the VM proxy environment variables (`http_proxy`,
`https_proxy`, `all_proxy`, `no_proxy`, and uppercase forms) unset; with them set,
collection of `tests/test_app.py` fails inside httpx proxy parsing, unrelated to
this change.

## Residual risks

- Render fidelity varies: heads run large, framing is often looser than the
  source, and some secondary grips read weakly (per-record list in
  `manifest.json`). The mechanically tested feature is visible in every kept
  image, but `0479f936-mnq` (occluded stepped-up leg) and the side-of-head palm
  in `af300f3d-mnq` deserve a human look before production use.
- Group B incorrect variants are single-feature edits, but two carry minor
  unintended tells: a more visible blue far arm in `ad65d097-choice` B, and the
  lowered leg occluding part of the blue knee in `858c7bc9-choice` A. An anatomy
  audit of all five incorrect variants (2026-12-26) rejected three successive
  `ad65d097-choice` B renders: three red hands, a leftover sleeve mass reading
  as a third red arm, and a palm-down hand emerging behind the red head. The
  mannequin-rerender skill now carries a skeleton-chain anatomy audit (count
  heads, arms, hands, legs, feet, sleeves, and pant legs per athlete; trace
  every visible segment from parent joint to hand or foot) plus pose-detection
  backpressure (`scripts/pose_check.py`, skeleton overlay and person count).
  Pose models benchmarked on the 15 pilot renders by exact two-person count:
  YOLO11m-pose ONNX on CPU 12/15 (13/15 at conf 0.10), RTMPose Body
  performance 10/15, RTMPose balanced and Wholebody/DWPose 9/15, MediaPipe
  PoseLandmarker heavy 7/15; no free hosted endpoint was callable without an
  account token, and Sapiens needs a person detector plus GPU-class compute.
  The script therefore runs YOLO11m-pose (AGPL-3.0 weights, fine for this
  non-commercial project), which finds both athletes in the current
  `ad65d097-choice` pair and misses the bottom athlete only in `0479f936-mnq`,
  `e3b867a7-choice` A, and `f9ea4e86-mnq`. Its count flags entanglement for a
  named explanation rather than deciding alone, since skeleton lines still
  cross between athletes in entangled ground poses. The current B render
  passes the chain audit at full size and zoom. The other four incorrect poses
  are anatomically possible as rendered.
- No calibrated semantic or anti-gaming eval has judged these records; the
  shadow review only checked that the text stands alone. Binary image choice is
  also guessable at 50%, so pilot scores need that baseline in mind.
- Pilot records have not been through the create-questions backpressure gates
  (`evals/`), which currently target the production format only.

## How to review

1. Open each pair in `data_pilot/images/` next to its source frame in
   `data/images/` and its blend in `data_pilot/overlays/`; check limb ownership,
   grips, and the named residual mismatches in `manifest.json`.
2. For Group B, answer from `context` + question + the two images before reading
   `correct_choice` in `manifest.json`; flag any pair where the incorrect pose is
   not unambiguously worse for the stated goal.
3. Decide on `0479f936-mnq`: keep, replace with another gi candidate, or drop.
