# Generic architecture / 通用架构

`mmd_pipeline` is the character-neutral core. Tool-driving Blender/Windows scripts are **adapters** because every source rig needs explicit bone, material, expression and attachment rules. A working adapter for one character is evidence, not a universal driver.

## Responsibilities

| Layer | Generic responsibility | Character-specific input |
|---|---|---|
| Profile | Declare tools, paths, stages, validation policy | Rig/tool names and local paths |
| Normalize | Produce clean PBR and identity-preserving edits | Materials, color calibration, helper bones |
| Convert | Map source armature to MMD-compatible rig/materials | Bone-name mapping, IK, material overrides |
| Face | Preserve or add morph targets / Actions | Facial controls, original clip mapping |
| Physics | Audit ownership, assign modes/groups/masks/joints | Bone-based locations, extents, chain dynamics |
| Evidence | Typed reports, isolated candidates, promotion | Motion list, review scope and limitations |

## What is implemented in this repository

- A working reference adapter for one rig: PBR generation, mmd_tools conversion, physics postprocessing, original-emotion baking and round-trip checks. See [Hearthlorn case study](case-studies/hearthlorn.md).
- A standard-library `mmd_pipeline` package: profile validation, tool presence checks, ordered stages, report gating.
- A documented manual protocol for native validation and candidate promotion.

Not implemented as a universal auto-adapter: arbitrary game decompilation, automatic semantic mapping of unknown bone rigs, generated soft-body meshes, or one-command execution for every character.

## Project profile

`configs/project.example.json` is the generic template. Its important contracts:

- `schema_version` is `"1.0"`.
- `project.id`, `project.display_name`, `project.source_format` are required non-empty strings.
- `paths.tools` requires `blender`, `mmd`, and `python`; optional tools are allowed.
- `adapter` names the implementation that knows a particular character/toolchain.
- `stages` is a non-empty ordered subset of:

  `acquire`, `normalize_pbr`, `convert_mmd`, `build_expressions`, `build_physics`, `validate_structure`, `validate_native`, `promote_release`.

`mmd-pipeline validate-config` checks these rules. `doctor` treats folder-style placeholders (e.g. `<path to ...>`) as missing, so a copied example deliberately fails until configured. `plan` preserves the canonical order.

## Evidence contract

The generic report inspector accepts a JSON object containing a `checks` mapping of descriptive names to booleans. Every declared boolean must be `true`. Optional top-level gates are also honored:

- `all_checks_passed` must be `true` if present;
- `failed` / `failures` must be empty lists if present;
- `rc` / `returncode` must be 0 if present;
- `missing` / `missing_frames` must be 0 if present.

A report with zero boolean checks is rejected. Domain-specific adapters can add numeric metrics and nested evidence, but numeric success counters never replace the explicit booleans. Example:

```json
{
  "checks": {
    "single_root": true,
    "weights_normalized": true,
    "all_attachment_bones_have_rigid": true
  },
  "all_checks_passed": true,
  "rc": 0,
  "missing": 0
}
```

This is a **data contract**, not a claim that those assertions are sufficient for visual quality.

## Candidate lifecycle

```text
immutable baseline ──copy──> candidate A
                    └─────> candidate B
native gate on A: pass ──> promote A (final hash == candidate hash)
native gate on B: not run/failed ──> never promoted
```

Keep candidate specs/profiles, validation reports, sample images and manifests together. Never regenerate candidates incrementally on top of each other; restart from the frozen baseline for each controlled experiment.

## Physics adapter guidance

1. **Inventory:** enumerate every deform bone. Separate core body/face controls from weighted accessories. Do not rely on one suffix or one prefix list.
2. **Ownership audit:** make every weighted non-facial accessory bone point to a rigid entry. Some parts should be rigidly attached (follow-bone), not loose dynamic pendulums.
3. **Geometry:** align capsules on actual binding/joint segments and measure radii from weighted vertices or verified collision envelopes.
4. **Response:** choose hair/cloth modes and stable mass/damping/rotation limits from a known-working reference, then test your character.
5. **Regions:** assign explicit collision group numbers to torso/limbs/other. Mask bits must be reciprocal.
6. **Clearance:** detect rest-pose overlap before playback. An approach can work on one character's proportions and fail on another's; clearance analysis is not optional.
7. **Isolation:** hair may be deliberately collision-isolated to avoid root lock. Document such choices. Do not report isolated systems as “all collisions enabled”.
8. **Candidate changes:** adjust one category of masks/radii at a time. Re-run clearance and native regression.

`examples/hearthlorn/scripts/` gives concrete implementations of the geometry/rigid/mask logic. Adapt path/name lists to a new rig; do not assume its constants transfer.

## Expression adapter guidance

- Procedural path: derive facial shapes by posing original facial bones, evaluate weighted mesh displacement, bake relative shape keys. Keep rest values zero and preserve previously approved shapes as independent layers.
- Source-animation path: recover clips only from assets you may process, map transform paths to bones, verify coordinate handedness and mirrored rest orientations by rendered direction, not just numeric export success.
- Record source clip count, mapped clip count, unmapped fragments, channels actually used, duration, sample rate, peak displacement and whether original translations/material curves were applied.
- Surface facial animation differs from vertex morph storage: an Actions library in a `.blend` is not embedded in PMX; PMX carries vertex target data. State which artifact stores which.

## Tool/runtime boundaries

Script path constants and Windows native automation are adapter concerns. The profile/report CLI is cross-platform; Blender/mmd_tools/MMD execution is not. Native screenshots and GUI stepping can be affected by OS code pages, fonts, window layout and installed engine version; record the tested environment.
