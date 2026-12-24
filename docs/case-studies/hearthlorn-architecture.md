# Architecture / 流程架构

The repository documents a local, asset-dependent pipeline. Code is kept close to the working implementation; model files and source data are intentionally absent.

## Data flow

1. **Source rig inspection** — original FBX contains a 327-bone body/deform armature and a 72-bone original facial control rig under `joint_face`. The character body and facial parts are not redistributable.
2. **PBR assembly** — restore materials, eye layers, warm skin tone, geometry, and bone display. Manual expression presets are authored from the original facial bone weights.
3. **MMD conversion** — `mmd_01_prepare.py` → `mmd_02_convert_rig.py` → `mmd_03_use_mmdtools.py` → `mmd_04_finalize_export.py`. The Convert-to-MMD preset callback can log nonfatal `symmetric_bone` warnings; check the stage outputs and final artifact rather than a single noisy log line.
4. **Physics postprocess** — `mmd_08_optimize_pmx.py` rebuilds rigid bodies and joints from scratch. It preserves the tested dynamic capsule model and body/accessory collision regions.
5. **Original emotion recovery** — capture original `Emo_Watchmaker_00_*` clips, repair short-index parsing, map transform paths by CRC32, then add Actions and peak-derived shape keys to the PBR blend.
6. **Round-trip** — rebuild PMX, verify PMX structure using `verify_mmd_pmx.py`, re-import with mmd_tools, and run native MMD checks.

## Physics invariants

| Class | Count | Mode | Collision behavior |
|---|---:|---|---|
| Dynamic `_JNT` accessories | 193 | hair mode1 57; cloth/accessory mode2 136 | Regional whitelist groups 2/3 against static groups 4–8 |
| Inner body `HIT_*` capsules | 13 | static | Group 4 torso, 5 right arm, 6 left arm, 7 right leg, 8 left leg |
| Attached `PART_*` shoulder/elbow/hip capsules | 6 | static follow-bone | Collide with cloth/accessories through the same allowed groups |
| Structural anchors | 10 | static | Mask 0; joints only |

Totals: **222 rigid bodies** (193 dynamic + 29 static entries) and **193 joints**. Dynamic groups are not self-colliding with each other.

Dynamic bodies are capsules aligned to accessory bone chains. Tip masses are lighter than roots; attenuation is high to suppress jitter; rotation is limited on two axes. Do not globally lower collision masks or enlarge static spheres to “fix” penetration without checking for locked cloth and explosion.

## Accessory completeness audit

An earlier claim “all accessories have rigid bodies” was incomplete: it counted only the 195 `_JNT` bones. The audit then found six additional weighted non-JNT part bones without bodies:

| Bone | Weighted vertices | Rigid-body attachment |
|---|---:|---|
| `ShoulderPart1_R/L` | 326 / 355 | Follow-bone capsules, arm groups |
| `ElbowPart1_R/L` | 524 / 864 | Follow-bone capsules, arm groups |
| `HipPart1_R/L` | 155 / 382 | Follow-bone capsules, leg groups |

After adding them: all195 JNT references have bodies, all six accessory-part bones have bodies, and validation asserts `MISSING_PARTS=[]`. `joint_face` and facial helpers are expression controls, not physics accessories.

## Original emotion recovery notes

- Raw source clips contain absolute local rotations. Right-side mirror bones have ~180° rest orientation; direct application visibly mis-closes eyes.
- `add_original_emotion_animation.py` maps absolute rotations through the reflected coordinate convention and rest-relative pose basis, then stores Actions and peak-derived shape keys.
- Actions are animation in Blender/PBR. PMX only embeds vertex morph targets; the original Actions are not embedded as PMX animation. The regenerated PMX carries the 11 peak-derived morphs plus the original 45.
- Mapping statistics, not raw game curves, are published in `verification/summary.json`.

## Stage-2 candidate discipline

- Baseline is backed up first.
- Each candidate has its own directory, PMX, textures, spec, and manifest.
- C01 is the only promoted candidate: 41 coat-tail masks changed `400 → 496`.
- C02/C03 remain experimental and unverified; never treat candidate presence as delivery approval.
- A candidate replaces the final file only after native replay across IRISOUT_M, Hold on Tight, and Phut Hon.

## Known limitations

The delivered collision system is a small set of rigid proxy capsules, not soft-body mesh collision or a differentiable cloth solver. Hair is isolated from the body. Cloth–cloth and accessory–accessory collisions are disabled. These are explicit future-work items, not hidden assumptions.
