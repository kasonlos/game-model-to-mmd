# Validation playbook / 通用验证手册

Validation answers separate questions. Do not collapse them into one green checkmark.

| Gate | Question | Typical evidence |
|---|---|---|
| Export | Did conversion write a structurally readable artifact? | exporter rc=0, artifact hash, sizes |
| Data/structure | Are counts, indices, weights, modes, masks internally consistent? | JSON boolean report |
| Round-trip | Does the target importer/scene build accept it? | imported counts, images/poses |
| Native playback | Does the actual target engine animate without breaking? | engine version, motion id, frames, stability observations |
| Visual review | Are there visible failures/regressions in reviewed views? | native frames/contact sheets with frame numbers and limitations |
| Promotion | Is the tested candidate byte-identical to the release? | SHA-256 comparison |

## Structural checks to adapt

Not every character has the same counts; the property names should express your actual invariants.

**Geometry/rig**

- declared vertex/triangle/material/texture/bone counts match exporter output;
- hierarchy has expected root/parent relations and required standard/rig bones;
- IK chains/solver counts valid if used;
- weights normalized, influence cap, bone indices in range, no negative influence.

**Expressions**

- expected names/count/categories exist;
- every declared target has offsets and non-empty change;
- static shipped value is zero;
- imported target count agrees with structural count;
- original translation/material channels and unmapped clips are reported if not restored.

**Physics**

- each rigid bone index valid; shape sizes finite/positive; joint endpoints valid;
- every intended weighted accessory has an ownership path;
- dynamic/static counts explain each body class, not just a total;
- masks are reciprocal between enabled dynamic and static parties;
- anchors do not collide; intentionally isolated hair/parts are listed;
- rest clearance audit distinguishes positive clearance from shallow overlaps and enclosed lock-in.

The generic inspector `mmd-pipeline inspect-report FILE` enforces literal true values and optional rc/missing counters. Add roles/count assertions in your adapter report.

## Native multiaction validation

1. Freeze and back up the baseline. Never use the release path as scratch space.
2. Run each motion in a fresh engine instance with exactly one model loaded.
3. Load motion from an ASCII-safe path if the automation/dialog layer cannot handle Unicode. Verify mirrored file hashes are identical; exclude failed attempts from evidence.
4. Use real engine physics and actual engine-exported frames. Do not count offline approximate renders as native validation.
5. Step native frames sequentially across the motion. Sampling every N frames is a **sampled review**, not frame-by-frame visual review; state N.
6. Include start/end and cover distinct stresses: raised arms, crossed arms/chest, twists, knee lifts, crouch, high/low poses.
7. Inspect contact sheets for explosion, disappearance, freezing, detached parts, cloth snapping onto arms, and regression relative to baseline.
8. Use image/outline guards only as blank/crash heuristics, never as proof of quality.
9. If changing a collision mask/radius, compare baseline and candidate on the **same motions and sampling grid**.

## Controlled candidate protocol

- Each candidate starts from the frozen baseline.
- Change one meaningful category and record exact field diff.
- Keep its own artifact and evidence directory; do not overwrite other candidates.
- Promote only after export, structural validation, re-import and full native matrix pass.
- After copying, hash candidate and release to prove they are identical.
- Keep unvalidated ideas isolated; do not call them delivered.

## Avoiding overclaims

**What discrete capsule/physics validation can support:**

- “All declared accessory ownership and mask invariants hold in this artifact.”
- “The reviewed native frames did not show explosion/freezing.”
- “This controlled mask change passed these three tested motions.”

**What it cannot support without separate stronger evidence:**

- “The cloth can never intersect the mesh.” Capsules are approximations; triangle-level clearance is unproven.
- “All collisions are enabled.” If cloth–cloth, accessory–accessory or hair–body are off, say so.
- “Every frame was visually inspected.” Sampling ± sequential stepping are different claims.
- “Back views and inner layers are clean.” Single front-view sampling does not establish that.
- “Arbitrary motion compatibility.” Named tested VMDs do not cover every dance or rig mismatch.

## Rest-artifact checklist

- [ ] Provenance/rights checked; third-party raw assets excluded from Git.
- [ ] Backup hash and candidate hash recorded.
- [ ] Structural report passes with explicit boolean checks.
- [ ] Re-import counts match and project opens.
- [ ] Native playback stable for each required motion.
- [ ] Contact sheets reviewed; suspicious frames recorded, not hidden.
- [ ] Unresolved limits and disabled collision categories documented.
- [ ] Release manifest/SHA updated only after promotion.
