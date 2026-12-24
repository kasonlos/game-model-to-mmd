---
name: game-model-to-mmd
description: Converts authorized rigged game character models into MMD/PMX deliverables using a gated Blender, mmd_tools, expression, capsule-physics, and native MikuMikuDance validation workflow. Use when planning or performing game-model to MMD conversion, repairing MMD secondary motion or clipping, recovering facial expressions, or auditing a character-pipeline release.
disable-model-invocation: true
---

# game-model-to-mmd

Operate the general workflow in this repository. Character-specific scripts under
`examples/` are reference implementations, not universal automagic.

## User-supplied prerequisites and compliance

This project is **for learning, exchange, and technical study only; non-commercial use only**. It is unofficial and not affiliated with or endorsed by any game publisher, character rights holder, or tool vendor. No game resources, models, textures, clips, VMDs, keys, accounts, or third-party tools are supplied. Before running the workflow, ask the user to identify and provide:

1. their **own lawfully accessible resource directory for the specific game**;
2. the **target character name (or internal character ID)**;
3. authorized installations of the required tools and any applicable permissions.

If rights or inputs are missing, stop. Do not bypass access controls, licenses, or game terms. Do not use this project for infringement or commercial redistribution.

## Non-negotiable rules

1. Process only assets you are authorized to use. Never commit game meshes,
   textures, clips, VMDs, `.blend`/`.pmx` binaries, or third-party tools.
2. Freeze a baseline before any edit. Build every experiment in a separate
   candidate directory. Promote only a candidate that passes every gate.
3. Structural checks, visual checks, and native playback answer different
   questions. Never turn one into a claim about the others.
4. State limits explicitly: capsule proxies are not mesh-exact collision; sampled
   review is not all-frame review; isolated hair/cloth groups are not self-collision.
5. Do not hide failed attempts or relabel them as passes. Keep their logs.

## Inputs to obtain

- An editable rig: meshes, weights, armature, normals/UVs.
- Authorized textures/materials and target appearance references.
- The intended target runtime (normally Windows MikuMikuDance 9.32 x64).
- Installed Blender, SekaiBlender with `mmd_tools`, native MMD, Python 3.10+.
- For original emotion recovery: authorized original clips and the matching
  skeleton; otherwise use the procedural-expression path only.

If any input is missing, report it; do not fabricate an asset or a passing result.

## Workflow

### 1. Profile the job

Copy `configs/project.example.json` and fill tools, paths, rig, and gate policy.
Then run:

```bash
python -m pip install -e .
mmd-pipeline validate-config configs/project.example.json
mmd-pipeline doctor configs/project.example.json
mmd-pipeline plan configs/project.example.json
```

The example's angle-bracket paths intentionally fail `doctor` until configured.
For a new character, write its adapter rules; never assume Hearthlorn bone names,
counts, radii or original clip prefixes transfer to it.

### 2. Audit provenance and bindings

- Record source file hashes and authorization boundary.
- Inspect armature: root, hierarchy, deform bones, facial control subtree, weight
  influence cap, normalization, negative/out-of-range weights, unused helpers.
- Enumerate all weighted non-facial bones. Mark each as a rigid/follow part,
  dynamic accessory, core body, or explicit non-physics exception.
- Save counts and names as adapter evidence; do not rely on a suffix alone.

### 3. Normalize appearance and expressions

- Preserve original geometry/rig while correcting materials, eye layers,
  transparency, normals/UVs and skin/eye color under actual target lighting.
- Procedural expressions: pose weighted facial controls, evaluate the weighted
  mesh, subtract the neutral basis, bake each target as one relative shape key.
- Original animations: map clips to actual bones, handle handedness/mirrored rest
  frames, and validate motion direction by render. Record mapped/unmapped clips and
  channels omitted. Original animation peaks can be appended as new morphs; do not
  silently delete approved existing targets.
- Keep PBR Actions in the editable project. PMX embeds vertex targets; do not claim
  Actions themselves were embedded in PMX.

### 4. Convert to MMD and rebuild physics

Adapt and run the scripts in `examples/hearthlorn/scripts/blender/`:

`mmd_01_prepare.py` → `mmd_02_convert_rig.py` → `mmd_03_use_mmdtools.py` →
`mmd_04_finalize_export.py` → `mmd_08_optimize_pmx.py`.

Use each command from `docs/runbook.zh-CN.md`. Read stage outputs, not just exit
codes. Preserve tested expressions during physics regeneration.

Physics checklist:

- Every weighted accessory bone has a rigid-body owner path.
- Dynamic bodies: purpose, mode, shape, bone chain axis, mass gradient, damping,
  rotation limits and clearance checked.
- Static follow parts: own-bone capsule; do not simulate rigid armor as a loose
  pendulum unless the reference behavior actually calls for that.
- Anchors: tiny/noncolliding, joints only.
- Masks: reciprocal, region-specific; list intentional isolation.

### 5. Validate structure and round-trip

Run the character adapter's Blender verifier to write JSON. Gate it with:

```bash
mmd-pipeline inspect-report path/to/structure-report.json
```

All explicit boolean checks must be true; no missing/failure counters. Then export
to a new isolated test project with mmd_tools and compare imported bone, rigid,
joint, morph and shape-key counts. Renders do not replace count checks.

### 6. Native regression and candidate promotion

For each motion: fresh native engine instance → one model → load VMD → sequentially
step all native frames → export actual engine frames every N frames including
endpoints. Include varied stresses: raised/crossed arms, twist, knee lift, crouch.
Inspect contact sheets for explosion, freezing, missing parts, cloth locked on
limbs and new clipping. Use an ASCII path mirror for Unicode dialog failures and
keep failed attempts excluded.

For a collision experiment:

1. copy frozen baseline to a new candidate directory;
2. diff only the intended field category;
3. run clearance and the same native motion grid;
4. record observations and quantitative guards;
5. if all pass, promote and prove promoted bytes equal tested candidate hash.

Never call the candidate final while its native matrix is incomplete. See
`docs/validation.md` for the gate matrix and overclaim checklist.

### 7. Release record

Write/refresh a JSON report with an `all_checks_passed` boolean, counts, hashes,
engine/version, motion ranges/sampling and limitations. Update checksums only for
final artifacts. If a result is not validated, say so beside the artifact.

## Stop and report when

- an input's license/provenance is unknown;
- required tools or character-specific mappings do not exist;
- structural/re-import/native checks fail or cannot be run;
- final file would be overwritten by an unvalidated candidate.

Those are work boundaries, not reasons to invent success metrics.

## Supporting references

- Detailed command sequence: `docs/runbook.zh-CN.md`
- Generic architecture and evidence contract: `docs/architecture.md`
- Generic validation/tuning gates: `docs/validation.md`
- Reference adapter only: `examples/hearthlorn/scripts/README.md` and
  `docs/case-studies/hearthlorn.md`
