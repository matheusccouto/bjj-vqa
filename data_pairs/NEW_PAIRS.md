# New minimal pairs (2026-12-27)

Five pairs authored from existing attributed frames, five distinct videos,
four gi and one no-gi. Correct answers A/B/A/B/A. Audit: skeleton-chain
inventory per render plus pose_check.py; entangled ground poses merge or
split in the detector (persons 1-3), chain audit decided. Blind trace done
2026-12-27, five fresh agents, overlays rendered and viewed: no extra
hand anywhere. Two doubtful masses found and fixed by single-detail edits
applied identically to both sides (changed 0.2-1.1% per image): 9fbb4473
blue pant cuff had no foot emerging, foot added; 8f1c7fb5 empty blue
sleeve cuff ring below the red hand, ring removed. Changed-pixel share
between sides (pair_diff.py): 3bd9b6f4 2.8%, 8f1c7fb5 3.9%, 9fbb4473
6.5%, e13bce46 9.6%, 94a8e5d7 16.7% (composition moved, known residual,
weakest pair; regenerate by edit when a submission pair frees the slot).

## 3bd9b6f4-pair (gi, wU3qK1BlL_Y t=50, correct A)

Concept: base hand posted. Changed feature: red seated athlete's rear hand
flat on the mat behind him (A) vs lifted, arm bent at his side (B). Without
the post there is nothing bracing against backward pressure, so B is
unambiguously worse. Residual: framing looser than source; pose_check
persons=2 both.

## 9fbb4473-pair (gi, zlKUG8Afb6A t=179, correct B)

Concept: forearm frame from bottom. Changed feature: red near arm raised
pressing into the blue torso (B) vs flat on the mat beside his body (A).
A flat arm creates no space against chest pressure. Residual: in B the hand
presses the blue side rather than framing across the neck with a collar grip
as in the source; small ambiguous red mass under the blue head in both
renders; a blue arm is visible in A but occluded in B. pose_check persons=1
both (merged).

## 8f1c7fb5-pair (gi, -oE5O-a6hMI t=378, correct A)

Concept: head low for pressure. Changed feature: red top athlete's head
pressed low against the blue chest (A) vs raised up and back with clear
space (B). Raised head unloads the upper body. Residual: occluded second
legs/arms named in audit; pose_check persons=1 both.

## e13bce46-pair (gi, 66avj78ctR8 t=65, correct B)

Concept: hips low and heavy in side control. Changed feature: red hips
sunk with no gap (B) vs raised in a plank with background visible under the
hips (A). Raised hips take weight off the pin. Residual: in B the butt sits
somewhat raised though hips are sunk; pose_check persons=3 in B, 1 in A
(detector splits/merges entangled bodies).

## 94a8e5d7-pair (no-gi, cYXPvpmAmdk t=46, correct A)

Concept: elbow tucked to ribs. Changed feature: red near elbow tight
against his ribs, forearm up gripping blue arm (A) vs elbow flared out on
the ground away from the torso (B). A flared elbow disconnects the arm from
the body and is far weaker. Residual: B was generated from template plus
source with the flare as primary pose after three edit attempts failed to
move the elbow, so composition differs slightly from A; pose_check
persons=2 in A, 1 in B.

## 0d82e33c-pair (gi, SzL_uObk8fk t=182, correct B, added 2026-12-28)

Concept: foot on the hip in the triangle setup. Changed feature: red
bottom athlete's free foot planted flat pressing the blue hip (B) vs the
same foot lowered flat on the ground beside the blue knee, touching
nothing (A). Without the foot on the hip there is no push to angle off
and stop the blue athlete driving forward and stacking. Changed-pixel
share between sides 3.5%. Audit: chain inventory plus two blind traces;
no extra hand, foot, head, sleeve, or pant leg in either trace. First
trace flagged the blue sleeve ending with no hand, fixed by a
single-detail edit completing that arm (hand gripping his own leg)
before deriving the wrong side from the fixed render. Residuals: far
blue arm occluded by torso and red leg, far blue knee only a tip behind
the visible sleeve with shin occluded by the near leg; a further edit to
expose that leg removed the far foot and was discarded. pose_check
persons=1 correct, 2 wrong (merged entangled pose). Gate 2026-12-28,
Gemini 3.5 Flash Lite, 11 pairs: with images accuracy 0.818, double_hit
0.636; no images accuracy 0.500, double_hit 0.000. This pair: answered B
in both orders with images (side bias, no double hit), A in both orders
without images.
