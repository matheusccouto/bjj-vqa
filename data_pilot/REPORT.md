# Mannequin Pilot Report (`mannequin-pilot-001`)

## Overview

This isolated pilot dataset (`data_pilot/`) evaluates domain canonicalization of BJJ-VQA frames into solid red (hero) and solid blue (opponent) featureless humanoid mannequins in a white cyclorama using native image generation/editing (`image_gen:generate_image`, zero paid external APIs).

- **Total records:** 10 (5 Group A conversions + 5 Group B binary image-choice pairs)
- **Total generated mannequin images:** 15 (5 Group A + 10 Group B)
- **Total verification overlays:** 10 (all 5 Group A renders + all 5 Group B source-derived correct renders)
- **Production dataset (`data/`):** Untouched (`data/samples.json` and `data/sources.json` unmodified)
- **Distinct CC-BY source videos:** 8 (`aL8RfesQL5k`, `DDtR7gEI3hc`, `fwDHb2y6Xqw`, `wU3qK1BlL_Y`, `zlKUG8Afb6A`, `cYXPvpmAmdk`, `jH06hsViwI4`, `b4Khpj4Hxg0`)

## Environment & Audit Notes

- `evals/semantic_quality.py` and `src/bjj_vqa/quality.py` were not present on `origin/main` when this branch was created from the remote repository.
- All 10 pilot records were validated against `bjj_vqa.schema.SampleRecord` and `bjj_vqa.schema.Source`, with every referenced image file, overlay file, and CC-BY video attribution verified programmatically.
- For Group B, each shadow record (`choices=["Image A", "Image B"]`) was audited manually for standalone context: every item specifies Red/Blue role perspective, position, and mechanical goal without leaking the visual cue.

## Group A: Existing-Question Mannequin Conversions (5 records)

All Group A records preserve `question`, `choices`, `answer`, and classification metadata verbatim from `data/samples.json`, updating only `id` (`<original-id>-mnq`) and `image`.

| Pilot ID | Original ID | Template | Video ID | Overlay Status | Residual Notes |
| --- | --- | --- | --- | --- | --- |
| `bb6f9f80-mnq` | `bb6f9f80` | gi | `aL8RfesQL5k` | Pass | None; tight pixel-level pose, collar grip, wrist grip, and knee-shield alignment. |
| `0479f936-mnq` | `0479f936` | gi | `DDtR7gEI3hc` | Pass | Minor residual: Blue's right hand exits slightly past Red's wrist grip (tucked inside sleeve in source); does not affect the stepped-up leg target. |
| `f9ea4e86-mnq` | `f9ea4e86` | gi | `aL8RfesQL5k` | Pass | None; upper leg wedge, collar grips, and passer base align closely. |
| `7e35504c-mnq` | `7e35504c` | no-gi | `fwDHb2y6Xqw` | Pass | Minor residual: Blue's trapped shin passes slightly in front of Red's clasped hands rather than tucked behind forearms; downward shoulder pressure into thigh is fully preserved. |
| `6dfe9013-mnq` | `6dfe9013` | gi | `wU3qK1BlL_Y` | Pass | None; seated collar grip, posted left hand, and squatting ankle grip align closely. |

### Candidate Replacement

- **Replaced `af300f3d` with `6dfe9013`**: The original `af300f3d` question stem explicitly refers to *"the white-gi player"*, which is unresolvable after red/blue mannequin canonicalization without editing the question text. Per Group A rules (preserve text verbatim; replace rather than repair), `6dfe9013` was selected from a distinct CC-BY video (`wU3qK1BlL_Y`) with clear, unoccluded limb geometry and role-based wording.

## Group B: Binary Image-Choice Questions (5 records)

Each Group B item pairs a source-verified correct mannequin pose with a single-feature biomechanical contrast edit generated directly from the correct render so camera angle, framing, and all non-target limbs remain identical.

| Pilot ID | Source Frame | Template | Answer | Single-Feature Mechanical Contrast |
| --- | --- | --- | --- | --- |
| `pilot-b01` | `data/images/7f6ea6ef.jpg` (`zlKUG8Afb6A`, t=391s) | gi | A | Red right hand framing on Blue near shoulder (A) vs. Red right arm resting flat palm-up on mat overhead beside head (B). *(Pass-2 color-ownership fix on A; anatomical right-hand fix on B.)* |
| `pilot-b02` | `data/images/72023c65.jpg` (`fwDHb2y6Xqw`, t=227s) | no-gi | B | Red wide squared standing base (B) vs. Red narrow feet-together stance (A). |
| `pilot-b03` | `data/images/f1a1a126.jpg` (`cYXPvpmAmdk`, t=55s) | no-gi | A | Red bent upper knee-shield wedge across Blue torso (A) vs. Red upper leg dropped flat onto mat (B). |
| `pilot-b04` | `data/images/0420c8d3.jpg` (`jH06hsViwI4`, t=65s) | gi | B | Red right hand gripping Blue near wrist/forearm (B) vs. Red right hand resting passively on mat to the left (A). |
| `pilot-b05` | `data/images/f50a3d85.jpg` (`b4Khpj4Hxg0`, t=90s) | gi | A | Red left hand gripping Blue raised left wrist (A) vs. Red left hand resting on Red belt/hip leaving Blue wrist free (B). |
