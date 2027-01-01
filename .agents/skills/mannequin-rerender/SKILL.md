---
name: mannequin-rerender
description: Re-render a BJJ photo as color-coded featureless mannequins in a white cyclorama, preserving pose, grips, and limb ownership, with overlay verification. Use when converting a dataset frame to the mannequin style, creating a synthetic counterpart of a BJJ image, or checking a mannequin render against its source photo.
---

# Mannequin re-render

Re-render a real BJJ photo as a simulation scene, keeping the pose.
Two color-coded featureless humanoid mannequins stand in a white cyclorama over a smooth infinite light-gray ground plane, hero entirely solid red and opponent entirely solid blue, skin and clothing included.
This is domain canonicalization: identity, background, and clothing color go away, while pose, grips, occlusion, and relative position stay.

## Steps

### 1. Read the source photo

Identify the hero, meaning the athlete the question or instruction is about, and the opponent.
Choose `assets/template-gi.webp` for gi and `assets/template-nogi.webp` for no-gi, going by the clothing in the photo.
Inventory every limb before generating: owner, position, grip, and occlusion, including where occluded limbs stay hidden.
Decide ambiguous ownership by the function of the grip in the technique, since a hand clasped to another hand is usually the same athlete locking their own hands together.
Keep hidden limbs hidden, and give every ambiguous shape an owner before generating.
Done when every limb segment, visible or occluded, has an owner and an occlusion order.

### 2. Generate

Pass the template image and the source photo to the image generation tool, template first.
Adapt this prompt, filling the bracketed parts from the inventory in step 1:

```text
Use the first image as the exact style and character reference, and the second image as the exact pose, camera angle, and composition reference.
Recreate the pose from the second image as two super realistic featureless humanoid mannequins with smooth bald heads, no face, no eyes, no nose, no mouth, no ears, and no hair, with smooth matte surfaces and a low level of detail.
The hero is [who and where in the photo] and becomes entirely solid red head to toe, including skin and [gi jacket, gi pants, and belt / rashguard and shorts].
The opponent is [who and where in the photo] and becomes entirely solid blue head to toe, including skin and [gi jacket, gi pants, and belt / rashguard and shorts].
Preserve the pose faithfully: [head positions, each arm and its grip, each leg and where it passes, occlusion order].
Set the scene in a white cyclorama with a completely smooth seamless light-gray infinite ground plane, soft shadows, and tight framing with both bodies large in frame.
Clean 3D physics simulation render, with only red and blue on the mannequins and no text or logos.
```

Done when a render exists that shows both mannequins in the source pose.

### 3. Inspect the render

View the render at full size, then zoom into heads, hands, and feet with ffmpeg crops, for example `ffmpeg -y -i render.webp -vf "crop=W:H:X:Y,scale=2*W:2*H" zoom.png`.
Check each inventory item against the render on the dimensions it was recorded: presence, owner and color, position and orientation, grip contact, and occlusion order.
Audit the anatomy as a skeleton chain, athlete by athlete, counting body parts and clothing segments alike.
Each athlete accounts for exactly one head, two arms, two hands, two legs, and two feet, and in a gi exactly two sleeves and two pant legs.
Trace every visible segment from its parent joint to its end: shoulder to elbow to wrist to hand, hip to knee to ankle to foot.
A segment passes when it connects to its parent joint, bends at each joint in the direction that joint bends, and ends in the hand or foot it leads to.
An occluded segment passes when the shape occluding it is named and the segment re-emerges on the side and in the direction the chain predicts.
Every visible segment, sleeve, pant leg, hand, and foot belongs to exactly one chain, so an unaccounted, duplicated, disconnected, or backward-bending part is a mismatch that sends the render back to step 5.
Where a limb crosses the opponent's body, check color continuity across the crossing: renders merge the chains there, and a shin can change color mid-segment or end in the opponent's foot.
Run pose detection as backpressure on the audit, from the repo root: `uv run .agents/skills/mannequin-rerender/scripts/pose_check.py <render>` draws the detected skeleton over the render and reports the person count and keypoint scores.
View the skeleton overlay beside the render and trace each detected chain against the visible segments.
A person count other than two, a skeleton line that leaves the segment it should follow, or a wrist or ankle keypoint landing away from its hand or foot sends the render back to step 5, unless the entanglement or occlusion hiding that athlete from the detector is named and the chain audit passes without the detector.
Entangled ground poses can hide an athlete from the detector, and a clean count can still hide a wrong limb, so the detector flags and the chain audit decides.
Trace the skeleton by hand as a second, independent audit: overlay the coordinate grid with `uv run .agents/skills/mannequin-rerender/scripts/trace_grid.py <render>` and have a fresh agent, blind to the expected pose, inventory the visible parts and report joint coordinates per athlete in 0-1000 grid units, naming the occluder for every null joint.
The trace JSON holds `joints_red` and `joints_blue` objects mapping `head_center`, `neck`, `shoulder_l`, `elbow_l`, `wrist_l`, `hip_l`, `knee_l`, `ankle_l` and the `_r` counterparts to `[x, y]` or null, with left and right from the athlete's own perspective; ask the blind agent for exactly that schema.
Render that trace back over the render with `uv run .agents/skills/mannequin-rerender/scripts/trace_render.py <render> <trace.json>`, magenta on the red athlete and cyan on the blue athlete, and view the overlay.
Audit scripts write their PNGs beside the render, so audit a copy under `/tmp` or delete the grid, pose, and trace PNGs after viewing; none of them belongs in a dataset images directory.
The trace passes when every line lies on the limb it claims, every dot lands on its joint, and every red or blue mass, sleeve, pant leg, hand, and foot is covered by exactly one chain.
A disconnected dot, a line crossing empty space or the wrong athlete, a head dot on a knee, or a colored mass no chain covers sends the render back to step 5.
The rendered overlay is the check, since a trace reported as text alone can rationalize an impossible part as occlusion; in a blind test on three rejected renders and three good ones, text traces caught one bad render, while the rendered trace exposed the rationalization in another.
Hosted pose endpoints add nothing here: the Sapiens2 Space merges both athletes into one instance on entangled renders, so its skeleton crosses between bodies.
Counting parts is not enough, since a render can close the count with impossible anatomy: two right feet, a mirrored hand, a dislocated shoulder, or a palm-to-palm hand hold between athletes.
Run an adversarial anatomy audit by a fresh agent that assumes a defect exists and passes the render only when every part is accounted for, inspecting full size plus zoomed crops of hands, feet, and shoulders.
The auditor labels every visible hand and foot left or right by thumb and big-toe side, then checks that label against the limb's identity from its shoulder or hip, since a left leg ending in a right foot is impossible however clean the count.
The auditor checks each shoulder connects to the torso socket with the upper arm leaving the deltoid, not the ribs, and each joint bends within human range.
The auditor checks grip ownership: a hand clasped to another hand is the same athlete locking their own hands, so a palm-to-palm hold on the opponent's hand, or a missing second hand where the lock should be, fails.
In a blind test on 2026-12-30's rejected renders plus three pairs a black belt flagged in the quiz, this audit caught every defect, including two right feet and a mirrored hand the count-and-trace audit had passed.
A decision-model noul battery on the same images discriminated poorly, scoring good renders low, so it flags at most and never gates.
One visual auditor does not calibrate alone either: in a full re-audit of 202 renders on 2027-01-01, a strict pass failed 73 and an evidence-standard pass failed 19, with only 6 failing both, and spot checks found real defects and false positives on both sides.
Gate on two independent adversarial audits with an evidence standard, where only a visible impossibility the auditor can point to fails, a limb occluded by a named body part passes, and ambiguous chirality is uncertain rather than failed.
Adjudicate every disagreement and uncertain by viewing the render and its zooms directly, since chirality calls are where auditors diverge most.
Check the style separately: featureless mannequins in solid red and blue, white cyclorama, smooth ground plane, tight framing.

Done when every inventory item is marked as matching or as a named mismatch, and every visible body part is accounted for in exactly one athlete's skeleton chain.

### 4. Overlay against the source

Measure the bounding box of the two figures in the render (`RW:RH:RX:RY`) and in the source photo (`OW:OH:OX:OY`).
Compare the aspect ratios first, since a large difference already signals a framing or proportion error.
Blend the render over the source with ffmpeg, which is installed in the environment:

```bash
ffmpeg -y -i "$ORIGINAL" -i "$RENDER" -filter_complex \
  "[1]crop=$RW:$RH:$RX:$RY,scale=$OW:$OH,format=rgba,colorchannelmixer=aa=0.55[fg];[0][fg]overlay=$OX:$OY" \
  overlay.png
```

Done when the overlay has been viewed and every divergence in silhouette, heads, grips, hands, and feet is named.

### 5. Fix and repeat

Regenerate with the overlay as an additional reference image and the named mismatches as explicit corrections, keeping everything that already matches.
Fix a single color-ownership error by recoloring only that region and preserving its shading, instead of regenerating the whole image.
Repeat steps 3 and 4 after every fix, since a fix can move a limb that previously matched.
Done when the acceptance criteria below all hold, or the remaining mismatches are reported as residual.

## Acceptance and delivery

- Every limb from the inventory is present with the correct owner and color, and hidden limbs stay hidden.
- Each athlete's skeleton chain accounts for every visible segment, sleeve, pant leg, hand, and foot exactly once, with each joint bending in its anatomical direction.
- Grips, occlusion order, and head positions match the source photo.
- Both mannequins are featureless and hairless, hero entirely red and opponent entirely blue, clothing included.
- The background is a white cyclorama over a smooth infinite light-gray ground plane, and framing is tight.

Deliver the final render and the overlay, reporting any residual mismatch the overlay still shows.
