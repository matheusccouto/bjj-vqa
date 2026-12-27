# New minimal pairs (2026-12-27)

Five pairs authored from existing attributed frames, five distinct videos,
four gi and one no-gi. Correct answers A/B/A/B/A. Audit: skeleton-chain
inventory per render plus pose_check.py; entangled ground poses merge or
split in the detector (persons 1-3), chain audit decided. Blind trace still
pending.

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
