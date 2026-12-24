# Script notes / 脚本说明

These scripts are the working implementations retained for reproducibility and audit. They were developed on Windows with local tools, and contain original local absolute path constants. They are **not** a one-click installer for third parties.

## Requirements (not bundled)

- Microsoft Windows
- Blender 3.0 for PBR baking/rendering in the original environment
- SekaiBlender with bundled `mmd_tools` for MMD conversion/import
- Native MikuMikuDance for physics playback validation
- Python 3 with Pillow for contact sheets/analysis
- Original source assets/motions that you are authorized to use

## Blender scripts

| Script | Role |
|---|---|
| `mmd_01_prepare.py` | Create clean PBR copy for MMD conversion |
| `mmd_02_convert_rig.py` | Rename/map rig, completion and IK setup |
| `mmd_03_use_mmdtools.py` | Convert-to-MMD and mmd_tools conversion |
| `mmd_04_finalize_export.py` | Finalize MMD materials/metadata and export PMX |
| `mmd_05_reimport_probe.py` | Import final PMX into a new mmd_tools project |
| `mmd_06_roundtrip_render.py`, `mmd_07_roundtrip_portrait.py` | Round-trip preview renders |
| `mmd_08_optimize_pmx.py` | Rebuild rigid bodies/joints, original layered expression metadata |
| `add_original_emotion_animation.py` | Add recovered Actions and original-derived peak shape keys to PBR |
| `build_expressions.py` | Manual/procedural 45-expression bake from original facial weights |
| `verify_mmd_pmx.py` | Numeric structure/invariant verification report |
| `verify_clockmaker.py` | Earlier PBR verifier (historical for old 45-key version) |
| `build_clockmaker_blend.py`, `render_*.py`, `make_contact_sheet.py` | PBR assembly/preview utilities |

## Stage-2 scripts

`examples/hearthlorn/scripts/stage2/run_native_scan.py` drives native MMD scanning; `build_candidate.py` edits a copy of the baseline's collision fields; `kinematic_overlap_scan.py` is an FK proxy pre-screen (not native simulation); other scripts inspect/extract/summarize/contact-sheet.

Those tools were run from a separate experiment workspace with more driver files/configuration than are copied here. Treat `examples/hearthlorn/scripts/stage2` as method and analysis source, not a guaranteed standalone test harness.

## Reproduction guidance

- Search for the original machine root (`E:\try-ai\Clockmaker_Blender`) and tool paths and replace with your environment.
- The scripts assume exact original input filenames and a fixed working layout.
- Copy final candidates to a new test path; never edit the baseline in place.
- Do not commit game-derived binaries, textures, clips, or motion VMDs. `.gitignore` includes common asset extensions as a backstop, not as a substitute for deliberate review.
