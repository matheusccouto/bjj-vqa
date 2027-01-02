# Minimal pairs

Seed dataset for the minimal-pair strategy decided 2026-12-27. Each record is
two near-identical mannequin images differing in one mechanically meaningful
detail, same question, resolvable only by looking. Scoring is double-hit:
the pair runs twice with image sides swapped and counts only when both orders
are answered correctly, so guessing scores 25% and side bias scores zero.

Run:

```bash
BJJ_VQA_DATA_DIR=$PWD/data_pairs uv run inspect eval \
  src/bjj_vqa/task.py@bjj_vqa_pairs --model <model>
BJJ_VQA_DATA_DIR=$PWD/data_pairs uv run inspect eval \
  src/bjj_vqa/task.py@bjj_vqa_pairs_no_images --model <model>
```

Every new pair must pass the no-image ablation near chance before it counts
as a benchmark item. The five seed pairs come from the mannequin pilot Group B; provenance and
residuals live in `data_pilot/manifest.json`. Five more pairs were authored
2026-12-27; see `NEW_PAIRS.md`.

Gate check 2026-12-27, DeepSeek V4.1 Flash 1214, 10 pairs: with images
accuracy 0.85, double_hit 0.80; no images accuracy 0.55, double_hit 0.30,
near the 25% guessing floor.

Gate check 2026-12-28, Gemini 3.5 Flash Lite via OpenRouter, 11 pairs
(first submissions pair added): with images accuracy 0.818, double_hit
0.636; no images accuracy 0.500, double_hit 0.000, at the guessing floor
with total side bias. Second model on the gate; DeepSeek scored 0.80
double_hit on the earlier 10 pairs.

Re-check 2026-12-28 after regenerating the 94a8e5d7 wrong side by edit
(16.7% to 5.0% of pixels changed, composition tell removed), same model,
11 pairs, with images only (text unchanged): accuracy 0.864, double_hit
0.727. The regenerated pair itself split: right in the normal order,
side-biased wrong when swapped.

Gate check 2026-12-28, Gemini 3.5 Flash Lite via OpenRouter, 12 pairs
(first advanced pair added, forehead tripod post in controls): with
images accuracy 0.833, double_hit 0.667; no images accuracy 0.458,
double_hit 0.000, at the guessing floor.

Gate check 2026-12-28, Gemini 3.5 Flash Lite via OpenRouter, 13 pairs
(second passing pair added, hand pinning the raised knee): with images
accuracy 0.808, double_hit 0.692; no images accuracy 0.423, double_hit
0.000, at the guessing floor. The new pair itself double-hit with
images and split without.

Gate check 2026-12-28, Gemini 3.5 Flash Lite via OpenRouter, 14 pairs
(second escapes and second advanced pair added, pant-leg grip holding the
free leg): with images accuracy 0.786, double_hit 0.571; no images
accuracy 0.464, double_hit 0.000, at the guessing floor. The new pair
itself double-hit with images and was side-biased without.

Gate check 2026-12-28, Gemini 3.5 Flash Lite via OpenRouter, 15 pairs
(second submissions pair added, sleeve-cuff grip on the turtled athlete):
with images accuracy 0.833, double_hit 0.667; no images accuracy 0.533,
double_hit 0.133, below the 25% guessing floor. The new pair itself
double-hit with images and split without.

Gate check 2026-12-28, Gemini 3.5 Flash Lite via OpenRouter, 16 pairs
(third takedowns pair added, hand pressing down on the attacker's head):
with images accuracy 0.875, double_hit 0.750; no images accuracy 0.562,
double_hit 0.125, below the 25% guessing floor. The new pair itself
double-hit with images and was side-biased without.

Gate check 2026-12-28, Gemini 3.5 Flash Lite via OpenRouter, 17 pairs
(third controls pair added, extended rear base leg over the turtle):
with images accuracy 0.912, double_hit 0.824; no images accuracy 0.500,
double_hit 0.059, below the 25% guessing floor. The new pair itself
double-hit with images and was side-biased without.

Gate check 2026-12-28, Gemini 3.5 Flash Lite via OpenRouter, 18 pairs
(third submissions and third advanced pair added, sleeve-cuff grip
isolating the raised arm): with images accuracy 0.806, double_hit 0.667;
no images accuracy 0.472, double_hit 0.000, at the guessing floor. The new
pair itself double-hit with images and was side-biased without. The
with-image aggregate fell from the previous run's 0.912/0.824 on other
pairs flipping, so single-run aggregates carry large model variance.

Gate check 2026-12-28, Gemini 3.5 Flash Lite via OpenRouter, 19 pairs
(third escapes pair added, hand frame on the top athlete's upper arm):
with images accuracy 0.789, double_hit 0.684; no images accuracy 0.526,
double_hit 0.053, below the 25% guessing floor. The new pair itself was
side-biased A in both orders with images and without.

Gate check 2026-12-28, Gemini 3.5 Flash Lite via OpenRouter, 20 pairs
(third passing pair added, sleeve-cuff grip pulling the raised arm up
while passing): with images accuracy 0.850, double_hit 0.700; no images
accuracy 0.425, double_hit 0.000, at the guessing floor. The new pair
itself double-hit with images and was side-biased without.

Gate check 2026-12-28, Gemini 3.5 Flash Lite via OpenRouter, 21 pairs
(fourth takedowns and fourth advanced pair added, hand cupped against the
jaw pushing the head up while the leg is captured): with images accuracy
0.833, double_hit 0.714; no images 0.476/0.000, at the guessing floor.
The new pair itself was side-biased in both runs.

Gate check 2026-12-28, Gemini 3.5 Flash Lite via OpenRouter, 22 pairs
(fourth escapes and fifth advanced pair added, hand gripping the raised
leg while escaping a standing squeeze): with images accuracy 0.795,
double_hit 0.636; no images 0.523/0.045, below the 25% guessing floor.
The new pair itself double-hit with images and split without.

Gate check 2026-12-28, Gemini 3.5 Flash Lite via OpenRouter, 23 pairs
(fourth submissions pair added, free hand posted wide on the ground
while sprawled on top): with images accuracy 0.783, double_hit 0.609;
no images 0.457/0.000, at the guessing floor. The new pair itself
double-hit with images and split without.

Gate check 2026-12-28, Gemini 3.5 Flash Lite via OpenRouter, 24 pairs
(fourth controls and sixth advanced pair added, outside leg blocking the
rotation from behind): with images accuracy 0.833, double_hit 0.667; no
images 0.542/0.125, below the 25% guessing floor. The new pair itself was
side-biased A in both orders with images and without.

Gate check 2026-12-28, Gemini 3.5 Flash Lite via OpenRouter, 25 pairs
(fourth passing pair added, lower hand anchoring the hips flat while
passing): with images accuracy 0.760, double_hit 0.640; no images
0.460/0.080, below the 25% guessing floor. The new pair itself
double-hit with images and was side-biased A without.

Gate check 2026-12-28, Gemini 3.5 Flash Lite via OpenRouter, 26 pairs
(fifth controls and seventh advanced pair added, uncrossed hooks in back
control): with images accuracy 0.712, double_hit 0.500; no images
0.500/0.038, below the 25% guessing floor. The new pair itself was
side-biased A in both orders with images and without.

Gate check 2026-12-28, Gemini 3.5 Flash Lite via OpenRouter, 27 pairs
(fifth takedowns pair added, free hand low shielding the lead leg while
standing with head control): with images accuracy 0.759, double_hit
0.593; no images 0.519/0.148, below the 25% guessing floor. The new
pair itself was a consistent double miss with images (wrong
configuration picked in both orders) and double-hit without.

Gate check 2026-12-28, Gemini 3.5 Flash Lite via OpenRouter, 28 pairs
(fifth submissions and eighth advanced pair added, near knee planted
tight beside the partner while finishing from on top): with images
accuracy 0.732, double_hit 0.571; no images 0.482/0.071, below the 25%
guessing floor. The new pair itself was side-biased A in both orders
with images and without.

Gate check 2026-12-28, Gemini 3.5 Flash Lite via OpenRouter, 29 pairs
(fifth escapes pair added, pant-cuff grip loading the partner overhead):
with images accuracy 0.707, double_hit 0.586; no images 0.534/0.138,
below the 25% guessing floor. The new pair itself double-hit with images
and was side-biased A without.

Gate check 2026-12-28, Gemini 3.5 Flash Lite via OpenRouter, 30 pairs
(fifth passing pair added, extended base leg posted wide while passing,
five pairs in every subject): with images accuracy 0.767, double_hit
0.600; no images 0.533/0.133, below the 25% guessing floor. The new pair
itself was side-biased A in both orders with images and without.

Gate check 2026-12-28, Gemini 3.5 Flash Lite via OpenRouter, 31 pairs
(sixth guard pair added, lower hand pinning the passer's posted wrist
from bottom guard): with images accuracy 0.823, double_hit 0.710; no
images 0.516/0.097, below the 25% guessing floor. The new pair itself was
side-biased B with images and split without.

Gate check 2026-12-28, Gemini 3.5 Flash Lite via OpenRouter, 32 pairs
(sixth submissions and ninth advanced pair added, ankle locked behind
the opposite knee closing the leg choke from the bottom): with images
accuracy 0.719, double_hit 0.562; no images 0.516/0.125, below the 25%
guessing floor. The new pair itself was side-biased A in both orders
with images and without.

Gate check 2026-12-28, Gemini 3.5 Flash Lite via OpenRouter, 33 pairs
(sixth controls pair added, near hand pressed on the turtled athlete's
hip anchoring it): with images accuracy 0.773, double_hit 0.606; no
images 0.500/0.061, below the 25% guessing floor. The new pair itself was
side-biased A in both orders with images and without. Runs needed
--max-tokens 512 and retries after 402 in-flight/credit errors.

Gate check 2026-12-28, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 34 pairs (sixth takedowns pair added, far hand
cupped on the back of the opponent's head controlling posture standing):
with images accuracy 0.794, double_hit 0.735; no images 0.529/0.265, at
the 25% guessing floor. The new pair double-hit with images and was a
consistent double miss without, so it is validated. OpenRouter credits
are exhausted, so gates moved to Hugging Face Inference Providers; this
first full run calibrates against Gemini 3.5 Flash Lite double_hit 0.606
on 33 pairs, and Qwen separates above it. A repeat with-image run scored
identically (0.794/0.735) with 5 of 68 sample answers flipping, so the
aggregate is stable while single items stay noisy. The log records no
serving provider or cost. Run with `--max-tokens 2048
--reasoning-effort low` and `HF_TOKEN` in the environment.

Gate check 2026-12-28, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 35 pairs (sixth passing pair added, hands clasped
locking the head-and-arm control while passing): with images accuracy
0.800, double_hit 0.743; no images 0.471/0.200, below the 25% guessing
floor. The new pair itself double-hit with images and was a consistent
double miss without.

Gate check 2026-12-28, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 36 pairs (sixth escapes pair added, hand gripping the
attacking wrist at the jawline while escaping a neck squeeze from
underneath, six pairs in every subject): with images accuracy 0.819,
double_hit 0.806; no images 0.458/0.222, below the 25% guessing floor.
The new pair itself double-hit with images and split without.

Gate check 2026-12-28, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 37 pairs (seventh guard and tenth advanced pair
added, shin shield wedged across the passer while retaining guard):
with images accuracy 0.811, double_hit 0.730; no images 0.554/0.270, at
the 25% guessing floor. The new pair itself was side-biased B with
images and side-biased A without.

Gate check 2026-12-28, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 38 pairs (seventh controls and eleventh advanced
pair added, collar grip controlling the turtled athlete's posture from
above): with images accuracy 0.829, double_hit 0.763; no images
0.553/0.263, at the 25% guessing floor. The new pair itself double-hit
with images and was side-biased A without.

Gate check 2026-12-28, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 39 pairs (seventh submissions and twelfth
advanced pair added, deep collar grip from in front of the turtled
athlete): with images accuracy 0.808, double_hit 0.744; no images
0.436/0.179, below the 25% guessing floor. The new pair itself
double-hit with images and was a consistent double miss without.

Gate check 2026-12-28, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 40 pairs (seventh takedowns pair added, wide
staggered base while finishing with the leg trapped): with images
accuracy 0.850 double_hit 0.775; no images 0.412/0.175, below the 25%
guessing floor. The new pair itself was side-biased B with images and a
consistent double miss without.

Gate check 2026-12-28, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 41 pairs (seventh passing and thirteenth advanced
pair added, posted foot blocking the hook while passing): with images
accuracy 0.878 double_hit 0.805; no images 0.524/0.293, near the 25%
guessing floor. The new pair itself double-hit with images and was
side-biased A without.

Gate check 2026-12-28, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 42 pairs (seventh escapes and fourteenth advanced
pair added, foot planted on the passer's leg stretching his base while
escaping underneath, seven pairs in every subject): with images
accuracy 0.798 double_hit 0.738; no images 0.464/0.190, below the 25%
guessing floor. The new pair itself double-hit with images and was
side-biased A without.

Gate check 2026-12-28, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 43 pairs (eighth guard pair added, foot planted on
the standing passer's hip from seated guard): with images accuracy
0.826, double_hit 0.744; no images 0.512/0.256, at the 25% guessing
floor. The new pair itself double-hit with images and without, on
identical no-image prompts, so the flip is model noise.

Gate check 2026-12-28, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 44 pairs (eighth controls pair added, near knee
raised tight beside the partner's hip while holding from behind):
with images accuracy 0.841, double_hit 0.773; no images 0.455/0.182,
below the 25% guessing floor. The new pair itself double-hit with
images and was side-biased A without.

Gate check 2026-12-28, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 45 pairs (eighth submissions pair added, near leg
stepped over the head pinning it while finishing from on top): with
images accuracy 0.811, double_hit 0.756; no images 0.556/0.289, near
the 25% guessing floor. The new pair itself double-hit with images and
was a consistent double miss without.

Gate check 2026-12-28, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 46 pairs (eighth takedowns pair added, head held
high and clear while holding the captured leg, a less-contact correct
side): with images accuracy 0.826, double_hit 0.739; no images
0.609/0.348, above the 25% guessing floor, but an immediate repeat of
the no-image run scored 0.478/0.196, so the no-image aggregate carries
large run-to-run variance. The new pair itself double-hit with images
and also without, on identical no-image prompts, so the flip is model
noise.

Gate check 2026-12-28, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 47 pairs (eighth passing pair added, upright
posture kneeling inside the closed guard, a less-contact correct
side): with images accuracy 0.830, double_hit 0.766; no images
0.553/0.362, above the 25% guessing floor, but an immediate repeat of
the no-image run scored 0.564/0.277, near the floor, so the no-image
aggregate carries large run-to-run variance. The new pair itself was
side-biased B with images and double-hit without in the first no-image
run, then side-biased B in the repeat, on identical no-image prompts,
so the flip is model noise.

Gate check 2026-12-28, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 48 pairs (eighth escapes pair added, near leg
crossed over the attacker's leg sealing the hip space in back defense):
with images accuracy 0.812, double_hit 0.771; no images 0.469/0.167,
below the 25% guessing floor. The new pair itself was a consistent
double miss with images and double-hit without on identical no-image
prompts, so the no-image result is model noise.

Gate check 2026-12-28, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 49 pairs (ninth guard pair added, ankles crossed
and locked behind the standing partner's back while hanging in guard):
with images accuracy 0.786, double_hit 0.714; no images 0.439/0.204,
below the 25% guessing floor. The new pair itself double-hit with
images and was a consistent double miss without.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 50 pairs (ninth controls pair added, outside leg
extended wide as a base post while holding from behind the kneeling
partner, fiftieth pair overall): with images accuracy 0.830,
double_hit 0.740; no images 0.440/0.200, below the 25% guessing floor.
The new pair itself was a consistent double miss with images and
side-biased A without.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 51 pairs (ninth submissions pair added, hips low
with legs extended behind while finishing across the seated partner's
neck): with images accuracy 0.784, double_hit 0.686; no images
0.539/0.294, near the 25% guessing floor. The new pair itself was a
consistent double miss with images and without.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 52 pairs (ninth takedowns pair added, sleeve grip
pinning the posted arm while covering the bent-over partner): with images
accuracy 0.788, double_hit 0.673; no images 0.442/0.115, below the 25%
guessing floor. The new pair itself double-hit with images and was
side-biased A without.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 53 pairs (ninth passing pair added, pant-cuff grip
holding the raised leg down while passing standing): with images
accuracy 0.811, double_hit 0.755; no images 0.528/0.283, near the 25%
guessing floor. The new pair itself was side-biased B with images and
side-biased A without.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 54 pairs (ninth escapes pair added, near knee
raised and wedged between the bodies while escaping underneath, every
subject now at nine pairs): with images accuracy 0.778, double_hit
0.722; no images 0.463/0.185, below the 25% guessing floor. The new
pair itself double-hit with images and was side-biased A without.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 55 pairs (tenth guard pair added, lower leg loaded
with its foot planted on the ground in front of the kneeling partner's
knees): with images accuracy 0.827, double_hit 0.727; no images
0.500/0.255, at the 25% guessing floor. The new pair itself was
side-biased A with images and a consistent double miss without.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 56 pairs (tenth controls pair added, foot pressed
against the curled partner's shin stretching him out from behind):
with images accuracy 0.804, double_hit 0.768; no images 0.491/0.214,
below the 25% guessing floor. The new pair itself was side-biased A
with images and without.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 57 pairs (tenth submissions pair added, opponent's
free hand kept off the ground while his arm is trapped by the raised
legs): with images accuracy 0.833, double_hit 0.754; no images
0.491/0.175, below the 25% guessing floor. The new pair itself
double-hit with images and was side-biased A without.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 58 pairs (tenth takedowns pair added, stance level
with hips dropped and knees bent standing in front of the partner):
with images accuracy 0.819, double_hit 0.776; no images 0.526/0.172,
below the 25% guessing floor. The new pair itself double-hit with
images and was side-biased A without.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 59 pairs (tenth passing pair added, near knee
wedged tight against the partner's near hip while passing, completing
ten pairs in every subject except escapes): with images accuracy
0.814, double_hit 0.729; no images 0.449/0.153, below the 25% guessing
floor. The new pair itself was side-biased B with images and without.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 60 pairs (tenth escapes pair added, feet planted
close to the hips with knees bent while pinned underneath, completing
ten pairs in every subject): with images accuracy 0.800, double_hit
0.700; no images 0.542/0.267, at the 25% guessing floor. The new pair
itself double-hit with images and double-missed without.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 61 pairs (eleventh guard pair added, knees stacked
together while lying on the side facing the kneeling passer, opening the
eleventh round): with images accuracy 0.803, double_hit 0.721; no
images 0.533/0.230, at the 25% guessing floor. The new pair itself
double-hit with images and was side-biased A without.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 62 pairs (eleventh controls pair added, raised
knee and shin wedged against the partner's near shoulder while
kneeling over him holding his raised arm): with images accuracy
0.839, double_hit 0.790, with one no-response at max_tokens on the
new pair's swapped sample; an immediate repeat scored 0.815/0.742 and
the new pair double-hit. No images 0.540/0.242, at the 25% guessing
floor. The new pair itself also double-hit without images, on
identical no-image prompts, so the flip is model noise.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 63 pairs (eleventh submissions pair added, near
shin pressed across the top athlete's neck and shoulder from
underneath): with images accuracy 0.770, double_hit 0.683; no images
0.476/0.190, below the 25% guessing floor. The new pair itself
double-hit with images and also without, on identical no-image
prompts, so the flip is model noise.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 64 pairs (eleventh takedowns pair added, free leg
extended wide as a base post while the partner clasps the other leg):
with images accuracy 0.828, double_hit 0.781; no images 0.484/0.203,
below the 25% guessing floor. The new pair itself double-hit with
images and was side-biased A without.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 65 pairs (eleventh passing pair added, active
toes tucked under while kneeling and driving forward past the legs):
with images accuracy 0.831, double_hit 0.769; no images 0.562/0.292,
near the 25% guessing floor. The new pair itself was a consistent
double miss with images and side-biased A without.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 66 pairs (eleventh escapes pair added, wide base
leg planted far out to the side while standing bent over defending):
with images accuracy 0.841, double_hit 0.773; no images 0.508/0.197,
below the 25% guessing floor. The new pair itself was side-biased B
with images and a consistent double miss without.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 67 pairs (twelfth guard pair added, foot hooked
behind the standing passer's thigh from underneath): with images
accuracy 0.813, double_hit 0.761; no images 0.530/0.254, at the 25%
guessing floor. The new pair itself double-hit with images and was
side-biased B without.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 68 pairs (twelfth controls pair added, far leg
lifted as a counterweight while draped over the turtled athlete, a
less-contact correct side): with images accuracy 0.809, double_hit
0.721; no images 0.507/0.206, below the 25% guessing floor. The new
pair itself was a consistent double miss with images and without,
the planted-base configuration picked in both orders.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 69 pairs (twelfth submissions pair added, far
leg draped over the bent-over partner's back while squeezing the
head and neck from underneath): with images accuracy 0.804,
double_hit 0.725; no images 0.457/0.145, below the 25% guessing
floor. The new pair itself double-hit with images and also without,
with identical no-image prompts, model noise.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 70 pairs (twelfth takedowns pair added, staggered
front-to-back base while holding the captured leg): with images
accuracy 0.807, double_hit 0.743; no images 0.443/0.157, below the 25%
guessing floor. The new pair itself was a consistent double miss with
images and without, the parallel-feet configuration picked in both
orders.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 71 pairs (twelfth passing pair added, hand
gripping the seated partner's near ankle while squatting in front of
his guard, every subject now at twelve pairs except escapes at eleven): with
images accuracy 0.803, double_hit 0.746; no images 0.563/0.296, near
the 25% guessing floor. The new pair itself double-hit with images
and was side-biased B without.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 72 pairs (twelfth escapes pair added, both hands
flat in front of the head with elbows tucked while defending
underneath on the knees, every subject now at twelve pairs): with
images accuracy 0.771, double_hit 0.694; no images 0.507/0.208, below
the 25% guessing floor. The new pair itself was side-biased B with
images and a consistent double miss without.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 73 pairs (thirteenth guard pair added, foot
hooked behind the standing partner's near ankle while seated in
front of him, opening the thirteenth round): with images accuracy
0.781, double_hit 0.699; no images 0.534/0.205, below the 25%
guessing floor. The new pair itself was side-biased A in both runs.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 74 pairs (thirteenth controls pair added, seatbelt
grip with hands clasped in front of the chest while holding the partner
from behind): with images accuracy 0.791, double_hit 0.689; no images
0.493/0.243, at the 25% guessing floor. The new pair itself double-hit
with images and was a consistent double miss without.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 75 pairs (thirteenth submissions pair added, hand
gripping behind the trapped partner's head while the legs are raised
around his head and arm from underneath): with images accuracy 0.800,
double_hit 0.733; no images 0.560/0.307, above the 25% guessing floor,
but an immediate repeat of the no-image run scored 0.493/0.200, below
the floor, so the no-image aggregate carries large run-to-run
variance. The new pair itself double-hit with images and was
side-biased A without in both no-image runs.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 76 pairs (thirteenth takedowns pair added,
forehead-to-forehead head position in the standing tie-up): with
images accuracy 0.783, double_hit 0.711; no images 0.493/0.224,
below the 25% guessing floor. The new pair itself was side-biased B
in both runs.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 77 pairs (thirteenth passing pair added, hips
settled back with chest upright and clear of the raised shin while
kneeling to pass): with images accuracy 0.825, double_hit 0.740; no
images 0.526/0.234, below the 25% guessing floor. The new pair itself
was side-biased B with images and A without.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 78 pairs (thirteenth escapes pair added, chin
tucked tight toward the chest while held from behind on the side):
with images accuracy 0.801, double_hit 0.718; no images 0.436/0.167,
below the 25% guessing floor. The new pair itself was a consistent
double miss in both runs.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 79 pairs (fourteenth guard pair added, deep collar
grip breaking posture from underneath with both legs raised, opening the
fourteenth round): with images accuracy 0.835, double_hit 0.747; no
images 0.487/0.215, below the 25% guessing floor. The new pair itself
double-hit with images and was a consistent double miss without.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 80 pairs (fourteenth controls pair added, far hand
gripping cloth behind the pinned partner's back while lying chest-down
across him): with images accuracy 0.806, double_hit 0.738; no images
0.550/0.275, at the 25% guessing floor. The new pair itself was
side-biased in both runs, B in both orders with images and A in both
orders without.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 81 pairs (fourteenth submissions pair added, legs
extended long and straight behind while lying across the partner):
with images accuracy 0.802, double_hit 0.716; no images 0.475/0.173,
below the 25% guessing floor. The new pair itself double-hit with
images and was a consistent double miss without.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 82 pairs (fourteenth takedowns pair added, captured
leg kept lifted high while finishing standing): with images accuracy
0.780, double_hit 0.683; no images 0.421/0.183, below the 25% guessing
floor. The new pair itself was side-biased B with images and double-hit
without, with identical no-image prompts, model noise.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 83 pairs (fourteenth passing pair added, far leg
extended wide as a base post while passing standing): with images
accuracy 0.825, double_hit 0.783; no images 0.458/0.169, below the 25%
guessing floor. The new pair itself double-hit with images and was a
consistent double miss without.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 84 pairs (fourteenth escapes pair added, near
hand posted flat on the ground while escaping the neck squeeze from
on top, closing the fourteenth round): with images accuracy 0.744,
double_hit 0.643; no images 0.470/0.262, at the 25% guessing floor.
The new pair itself double-hit with images and was a consistent
double miss without.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 85 pairs (fifteenth guard pair added, raised leg
hooked behind the standing partner's leg from bottom guard, opening
the fifteenth round): with images accuracy 0.800, double_hit 0.718;
no images 0.494/0.200, below the 25% guessing floor. The new pair
itself double-hit with images and was a consistent double miss
without.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 86 pairs (fifteenth controls pair added, near
hand gripping the pant leg at the hip while pinning across the
chest): with images accuracy 0.791, double_hit 0.698; no images
0.523/0.256, at the 25% guessing floor. The new pair itself
double-hit with images and also without, on identical no-image
prompts, model noise.

Gate check 2026-12-29, Qwen/Qwen4-35B-A3B:cheapest via Hugging Face
Inference Providers, 87 pairs (fifteenth submissions pair added,
raised leg pressed across the bent-over partner's back while
squeezing his head and arm from underneath): no images accuracy
0.471, double_hit 0.172, below the 25% guessing floor, and the new
pair itself was a consistent double miss without images. The
with-image run hit HTTP 402 at 160 of 174 samples (partial accuracy
0.813, double_hit 0.779 over 77 complete pairs) before reaching the
new pair, and a retry hit 402 again, so its with-image gate is
pending until Hugging Face credit is restored.

Gate check 2026-12-29, 88 pairs (fifteenth takedowns pair added,
forehead pressed to the partner's forehead holding head position
standing): both gate runs pending. Hugging Face Inference Providers
returned HTTP 402 immediately on the no-image run, no samples
completed, credit still exhausted, so this pair and the 914f0aa3
with-image gate both wait for credit to be restored.

Gate check 2026-12-29, 89 pairs (fifteenth passing pair added, hips
settled low and heavy while kneeling to pass): both gate runs
pending. Hugging Face Inference Providers returned HTTP 402
immediately on the no-image run, no samples completed, credit still
exhausted, so this pair, both 5ef41f13 gates, and the 914f0aa3
with-image gate all wait for credit to be restored.

Gate check 2026-12-29, 90 pairs (fifteenth escapes pair added, wide
staggered base while bent over underneath a sprawl): both gate runs
pending. Hugging Face Inference Providers returned HTTP 402
immediately on the no-image run, no samples completed, credit still
exhausted, so this pair, both 5ef41f13 and 4327ee69 gates, and the
914f0aa3 with-image gate all wait for credit to be restored.

Gate check 2026-12-29, 91 pairs (sixteenth guard pair added, hips
turned on the side facing the kneeling partner from bottom guard,
opening the sixteenth round): both gate runs pending. Hugging Face
Inference Providers returned HTTP 402 immediately on a limited
no-image run, no samples completed, credit still exhausted, so this
pair, both 5ef41f13, 4327ee69, and 4c332d26 gates, and the 914f0aa3
with-image gate all wait for credit to be restored.

Gate check 2026-12-29, 92 pairs (sixteenth controls pair added, top
hook inside the partner's thigh holding back control): both gate
runs pending. Hugging Face Inference Providers returned HTTP 402
immediately on a limited no-image run, no samples completed, credit
still exhausted, so this pair, both 5ef41f13, 4327ee69, 4c332d26,
and 928a290a gates, and the 914f0aa3 with-image gate all wait for
credit to be restored.

Gate check 2026-12-30, 93 pairs (sixteenth submissions pair added,
feet apart and uncrossed while sprawled on top finishing): both gate
runs pending. Hugging Face Inference Providers returned HTTP 402
immediately on a limited no-image run, no samples completed, credit
still exhausted, so this pair, both 5ef41f13, 4327ee69, 4c332d26,
928a290a, and 03d980c1 gates, and the 914f0aa3 with-image gate all
wait for credit to be restored.

Gate check 2026-12-30, 94 pairs (sixteenth takedowns pair added,
opponent's free foot kept off the standing athlete while finishing
with the other leg trapped): both gate runs pending. Hugging Face
Inference Providers returned HTTP 402 immediately on a limited
no-image run, no samples completed, credit still exhausted, so this
pair, both 5ef41f13, 4327ee69, 4c332d26, 928a290a, 03d980c1, and
6880a45e gates, and the 914f0aa3 with-image gate all wait for credit
to be restored.

Gate check 2026-12-30, 95 pairs (sixteenth passing pair added, near
hand posted flat on the ground bracing the base while stepping
over): both gate runs pending. Hugging Face Inference Providers
returned HTTP 402 immediately on a limited no-image run, no samples
completed, credit still exhausted, so this pair, both 5ef41f13,
4327ee69, 4c332d26, 928a290a, 03d980c1, 6880a45e, and 391b7dc9
gates, and the 914f0aa3 with-image gate all wait for credit to be
restored.

Gate check 2026-12-30, 96 pairs (sixteenth escapes pair added, near
arm kept bent in front of the chest while pinned underneath): both
gate runs pending. Hugging Face Inference Providers returned HTTP 402
immediately on a limited no-image run, no samples completed, credit
still exhausted, so this pair, both 5ef41f13, 4327ee69, 4c332d26,
928a290a, 03d980c1, 6880a45e, 391b7dc9, and 16ba0d52 gates, and the
914f0aa3 with-image gate all wait for credit to be restored.

Gate check 2026-12-30, 97 pairs (seventeenth guard pair added,
torso upright and tall while seated facing the standing partner):
both gate runs pending. Hugging Face Inference Providers returned
HTTP 402 immediately on a limited no-image run, no samples
completed, credit still exhausted, so this pair, both 5ef41f13,
4327ee69, 4c332d26, 928a290a, 03d980c1, 6880a45e, 391b7dc9, and
16ba0d52 gates, and the 914f0aa3 with-image gate all wait for
credit to be restored.

Gate check 2026-12-30, 98 pairs (seventeenth controls pair added,
wide posted base leg while pinning across the chest): both gate
runs pending. Hugging Face Inference Providers returned HTTP 402
immediately on a limited no-image run, no samples completed,
credit still exhausted, so this pair, both 5ef41f13, 4327ee69,
4c332d26, 928a290a, 03d980c1, 6880a45e, 391b7dc9, 16ba0d52,
37078772, and 7c251861 gates, and the 914f0aa3 with-image gate
all wait for credit to be restored.

Gate check 2026-12-30, 99 pairs (seventeenth submissions pair
added, hand gripping the trapped arm across the center while the
legs are raised around the bent-over partner): both gate runs
pending. Hugging Face Inference Providers returned HTTP 402
immediately on a limited no-image run, no samples completed,
credit still exhausted, so this pair, both 5ef41f13, 4327ee69,
4c332d26, 928a290a, 03d980c1, 6880a45e, 391b7dc9, 16ba0d52,
37078772, 7c251861, and d4542700 gates, and the 914f0aa3
with-image gate all wait for credit to be restored.

Gate check 2026-12-30, 100 pairs (seventeenth takedowns pair
added, near hand posted flat on the ground supporting the
bent-over athlete under the sprawl, hundredth pair overall): both
gate runs pending. Hugging Face Inference Providers returned HTTP
402 immediately on a limited no-image run, no samples completed,
credit still exhausted, so this pair, both 5ef41f13, 4327ee69,
4c332d26, 928a290a, 03d980c1, 6880a45e, 391b7dc9, 16ba0d52,
37078772, 7c251861, d4542700, and 089899b6 gates, and the
914f0aa3 with-image gate all wait for credit to be restored.

Gate check 2026-12-30, 101 pairs (seventeenth passing pair added,
both arms kept inside the partner's legs while kneeling to pass):
both gate runs pending. Hugging Face Inference Providers returned
HTTP 402 immediately on a limited no-image run, no samples
completed, credit still exhausted, so this pair, both 5ef41f13,
4327ee69, 4c332d26, 928a290a, 03d980c1, 6880a45e, 391b7dc9,
16ba0d52, 37078772, 7c251861, d4542700, and 089899b6 gates, and the
914f0aa3 with-image gate all wait for credit to be restored.

Gate check 2026-12-30, 102 pairs (seventeenth escapes pair added,
far arm wrapped around the top athlete's back while pinned
underneath, closing the seventeenth round with every subject at
17): both gate runs pending. Hugging Face Inference Providers
returned HTTP 402 immediately on a limited no-image run, no samples
completed, credit still exhausted, so this pair, both 5ef41f13,
4327ee69, 4c332d26, 928a290a, 03d980c1, 6880a45e, 391b7dc9,
16ba0d52, 37078772, 7c251861, d4542700, 089899b6, and e31943bb
gates, and the 914f0aa3 with-image gate all wait for credit to be
restored.
