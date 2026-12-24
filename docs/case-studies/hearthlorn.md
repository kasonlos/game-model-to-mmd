# Reference adapter case study · Hearthlorn / 钟表匠·失乡客

Hearthlorn is the **reference adapter** used to develop and test the generic framework. It is not a requirement of the core package. The details below are recorded from that implementation and are not a guarantee for other rigs.

## Verified final reference artifact

| Property | Recorded result |
|---|---:|
| PBR deltas / bones / keys | 32,349 verts, 39,645 tris, 327 deform bones; 57 mesh keys = Basis + 45 procedural + 11 original-animation-derived |
| Final PMX | 32,213 verts / 39,581 tris / 336 bones / 6 materials / 4 textures |
| PMX morphs / rigid / joints | **56 / 222 / 193** |
| PMX SHA-256 | `7263F95AA4779FCD07871E7FC5A7C7DE559FA2E260AFE26962340A6D159F78B8` |
| PBR SHA-256 | `3D014A31DB3E74719C0B3117BEB8DE65DEA4FF63A6F1129C3840442F832219AA` |
| Structural report | 52/52 fields true |

## What was learned / generalized

- Preserve eyes as separate material layers and calibrate skin/eye color against real output rather than assuming base textures are final.
- Multiple high-quality-looking renders can hide intersubmesh clipping; mesh boundaries, transparency order and physical response need separate checks.
- Disabling all collision masks makes accessories move but penetrates. Re-enable layered regions with small anchors excluded.
- Counting only `_JNT` dynamic bones missed six weighted accessory-part bones (`ShoulderPart1_R/L`, `ElbowPart1_R/L`, `HipPart1_R/L`). The generic rule is to audit all weighted non-facial bones against rigid ownership.
- Raw original emotion animations need coordinate/rest-basis validation. Exporting clips successfully is not the same as applying them correctly.
- Three different motions revealed that a rest-pose-only sample is insufficient. Isolate mask experiments and keep only the native-validated candidate.

## Detailed records

- [Reference architecture and audited implementation](hearthlorn-architecture.md)
- [Reference verification matrix and limits](hearthlorn-verification.md)
- [Machine-readable summary](../../examples/hearthlorn/verification/summary.json)
- [Reference Blender/mmd_tools scripts](../../examples/hearthlorn/scripts/README.md)

## Reference-stage limitations

Final reference physics uses rigid proxy capsules. Hair remains collision-isolated; cloth–cloth and accessory–accessory collisions are disabled. C01 is the only promoted stage-2 candidate and changes only the coat-tail arm-group whitelist; more aggressive isolated experiments are not promoted. See the verification file for exact sampling counts and omissions.
