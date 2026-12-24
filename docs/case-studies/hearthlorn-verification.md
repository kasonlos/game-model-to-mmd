# Verification matrix / 验证矩阵

## Final recorded artifact

| Property | Value |
|---|---:|
| Final PMX bytes | 2,811,054 |
| Final PMX SHA-256 | `7263F95AA4779FCD07871E7FC5A7C7DE559FA2E260AFE26962340A6D159F78B8` |
| Vertices / triangles | 32,213 / 39,581 |
| Bones / IK solver bones | 336 / 4 |
| Materials / textures | 6 / 4 |
| Vertex morphs | 56 |
| Rigid bodies | 222 = 193 dynamic + 29 static |
| Joints | 193 |
| Dynamic masks after C01 | `496:81, 336:2, 48:34, 80:19, 0:57` |
| Final structural checks | 52/52 fields true |
| Re-import | RIGID_BODY=222, JOINT=193, armature bones=336, model shape keys=57 |
| PBR shape keys | Basis + 45 procedural + 11 original-derived = 57 total |
| PBR SHA-256 | `3D014A31DB3E74719C0B3117BEB8DE65DEA4FF63A6F1129C3840442F832219AA` |

The JSON report includes 51 named boolean checks plus `all_checks_passed`. These verify structure and declared invariants; they do **not** mathematically prove zero mesh intersections under arbitrary motion.

## Native MMD baseline

- Engine: MikuMikuDance 9.32 64-bit, native physics on; images exported by MMD itself at 1920×1080.
- One motion per fresh instance; one model loaded.
- Every native frame is stepped sequentially; a still frame is exported every five frames including endpoints.

| Motion | Last VMD frame | Native frames stepped | Exported samples | Sampling |
|---|---:|---:|---:|---|
| IRISOUT_M | 785 | 786 | 158 | every 5 frames |
| Hold on Tight | 436 | 437 | 89 | every 5 frames |
| Phut Hon | 1140 | 1141 | 229 | every 5 frames |
| Total |  | 2,364 | **476** |  |

The first Hold on Tight automation attempt hit a Unicode path issue. It was excluded and rerun from a byte-identical ASCII-path copy in a new native instance (same SHA-256). The `_failed_attempts` record clarifies why.

### Observations from the baseline

- No explosion, freezing, disappearance, or complete detachment was seen in sampled native frames.
- Suspicious contact regions in fast twists/knee raises involved lower hems against arms/thighs and top/sleeve parts against the opposite forearm.
- Pure FK capsule pre-screen is only a targeting heuristic, not native penetration measurement.

## Candidate C01

Change: only 41 `PHY_CoatHem_*` collision masks `400 → 496` (add both arm region bits). No geometry, skeleton, texture, morph, mass, attenuation, limit, radius, or VMD edits.

| Motion | Candidate samples | Result |
|---|---:|---|
| IRISOUT_M | 158 / 158 | rc=0, missing=0 |
| Hold on Tight | 89 / 89 | rc=0, missing=0 |
| Phut Hon | 229 / 229 | rc=0, missing=0 |
| Total | **476 / 476** | visual contact-sheet review; no explosion/freeze/disappearance; no obvious snap-back from the new hem–arm collision |

Promotion happened only after the native candidate pass. The final PMX hash equals the C01 candidate. Baseline backup and C02/C03 experiments remain separate.

## What the evidence does not say

- It is **not** proof of zero triangle intersections. Only approximate capsule collision is present.
- It is **not** cloth–cloth self-collision, accessory self-collision, or hair–body collision; hair remains isolated.
- It is **not** a 100% zoom manual review of all 2,364 frames. Native frames were stepped sequentially and 476 frames were reviewed in contact sheets; silhouette screening is only a crash/blank-frame guard.
- It does **not** guarantee the same quality on arbitrary incompatible motions. The tested motions are three named VMD files not redistributed here.
- C02/C03 are not validated and are not part of the final deliverable.
- The original emotion recovery maps 11 main clips; six auxiliary clips and original translation channels are not claimed complete. The PMX embeds original-derived peak morphs, not original Actions.

## Reproducing safely

1. Work from a backup; never overwrite the baseline while experimenting.
2. Set your own paths in scripts; keep third-party assets out of Git.
3. Run structural validation first.
4. Run native MMD on every motion for both baseline and candidate.
5. Only promote a candidate if export succeeds, structural checks pass, native playback is stable, and visual review finds no regression.
