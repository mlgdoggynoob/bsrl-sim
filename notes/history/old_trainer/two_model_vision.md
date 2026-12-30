> History: about the trainer removed on Dec 29 (last commit with it: ce4ec20).

# Two-model vision noise (v5.12, 2026-12-06)

BSRL is getting a second live vision chain (`brain/vision2.py`, setting `brain_two_model`, off by default):
Model A = full frame + the previous decision's frame (6 channels, 640 x 384), no projectile / bar classes;
Model B = 640 crops of the full-res grab (+ the same window of the previous grab), projectiles + bars only.
Both output a box + one keypoint = the object's centre one decision ago, so every row has its motion.

What changes for the policy, and what `NOISE_2M` (`train_fast --noise 2`) models:
- A projectile outside every crop is not seen at all. Crops (BSRL `brain/crops.py`, sim `obs_v5.crop_seen`): a box
  around me, around 3 enemies ranked threats first (attack / super range + margin reaches me), and lanes from me to
  each threat. Inside the crops the miss chance is `DROP_CLS` (to be replaced by Model B's measured in-crop rate).
- Velocity comes from the learned motion: given on first sight (was 0), error sigma `vel` per episode (GUESS 0-0.06
  tiles / tick until measured by `out/v5/two_model/eval_two.py`), smoothed over a matched track as before.
- Matching back-shifts every row by its measured velocity (not the game's true one) and is one-to-one: a previous
  track is kept by its nearest claimant only (`one_to_one`; BSRL `adapter.match` is the same rule).

Not changed: shapes, slots, cond, intents. `--noise 1` (NOISE) gives the same observations as before (test_fast).
Open: measured numbers for `vel` and the in-crop projectile miss chance; teammates' shots and our own use the same
crop rule (live adds dead reckoning for our own shots, not modelled).
