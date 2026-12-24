# Hearthlorn / 钟表匠 · MMD Physics & Expression Pipeline

[简体中文](#简体中文) · [English](#english)

> **Code and documentation only.** This repository records an engineering workflow. It does **not** redistribute the game, extracted meshes, textures, FFX/VMD files, raw AnimationClips, `.blend`/`.pmx` artifacts, or other third-party assets.

---

## 简体中文

### 项目是什么

这是一个把《崩坏：星穹铁道》角色 **Watchmaker_00 / 钟表匠·失乡客（Hearthlorn）** 的源绑定转换为可播放 MMD 模型的工程流程。重点不是“导出一次”，而是建立可复查、可回滚的转换、验证和调参方法：

1. 还原 PBR 外观、眼部材质和肤色。
2. 用原始72根面部控制骨烘焙表情。
3. 修复 MMD 转换后的部件物理：让配件真正跟随、摆动，而不是冻成硬片或飞散。
4. 找回游戏原始 `Emo_Watchmaker_00_*` 表情动画并写入 PBR Action / PMX Vertex Morph。
5. 用原生 MikuMikuDance 和多套 VMD 做基线、候选隔离和回归验收。

### 已交付版本（代码仓库记录的结果）

| 产物 | 结果 |
|---|---|
| PBR `.blend` | 32,349顶点 / 39,645三角面；327变形骨；**57个 Shape Keys = Basis + 45程序表情 + 11原版动画派生表情** |
| 最终 PMX | 32,213顶点 / 39,581三角面 / 336骨 / 6材质 / 4贴图；**56个 Vertex Morph**；222刚体 / 193关节 |
| 最终 PMX SHA-256 | `7263F95AA4779FCD07871E7FC5A7C7DE559FA2E260AFE26962340A6D159F78B8` |
| 重导入工程 | mmd_tools 实际导入：222 RIGID_BODY / 193 JOINT / 336骨 / 57 shape keys |
| 结构验证 | 52字段全部为 `true`（51项检查 + 汇总） |
| PBR SHA-256 | `3D014A31DB3E74719C0B3117BEB8DE65DEA4FF63A6F1129C3840442F832219AA` |

这些哈希是作者在本机交付版本的审计指纹；由于第三方游戏资产不随仓库分发，克隆后不能直接从仓库重建出逐字节相同的模型。

### 流程总览

```mermaid
flowchart LR
    A[源资源/原始FBX] --> B[PBR重建与材质校准]
    B --> C[72骨面部表情烘焙]
    B --> D[MMD骨骼/材质转换]
    D --> E[刚体、关节、动态胶囊]
    E --> F[身体与配件碰撞分组]
    G[原始Emo动画] --> H[AnimeStudio SR短索引修复]
    H --> I[动作与派生Morph]
    C --> I
    I --> J[最终PMX重导出]
    E --> J
    J --> K[mmd_tools重导入 + JSON验证]
    K --> L[native MMD: 3 VMD baseline/candidate]
    L --> M{通过回归门槛?}
    M -->|是| N[覆盖最终交付并更新SHA]
    M -->|否| O[保留隔离候选/回滚]
```

### 关键工程决策

#### 1. 不是把碰撞全关掉

早期版本为了让衣物能动，把动态 `collision_group_mask` 设0；结果会穿模。最终使用分层碰撞：

- **193个动态胶囊**：195个 `_JNT` 中193个有权重，全部有动态刚体；另2个无权JNT作为结构锚点。头发 mode1/57，衣料/配饰 mode2/136。
- **13个躯干/四肢内部碰撞胶囊**，分组4–8。
- **6个肩/肘/髋配件刚体**：`ShoulderPart1_R/L`、`ElbowPart1_R/L`、`HipPart1_R/L` 各自拥有 mode0 跟随骨胶囊。此前只覆盖 `_JNT` 漏掉了它们。
- **10个结构锚点** mask0，只连关节，不参与碰撞。
- 动态胶囊沿骨链轴线取段中点；质量根重尾轻、阻尼约0.98–0.99、只允许两轴有限角度。

#### 2. 第二阶段只改碰撞白名单，并先在隔离候选验证

以冻结基线做三动作原生抽检：

| VMD | 原生帧范围 | 全帧步进 | 抽检画面 |
|---|---:|---:|---:|
| `IRISOUT_M` | 0–785 | 786 | 158 |
| `Hold on Tight` | 0–436 | 437 | 89 |
| `Phut Hon` | 0–1140 | 1141 | 229 |
| 合计 |  | 2364 | 476 |

候选 **C01** 只改41个 `PHY_CoatHem_*` 长摆的碰撞 mask：`400 → 496`，补上左右臂碰撞位。其他半径、质量、阻尼、角度、网格、骨骼、Morph均未动。三套动作按每1帧原生步进、每5帧出图复验通过后才覆盖最终PMX。最终动态掩码直方图为：

`496:81, 336:2, 48:34, 80:19, 0:57`

#### 3. 原始表情恢复：先解析原始数据，再烘焙

本地 AnimeStudio 解析新版 SR `AnimationClip` 时，短索引与长索引判断失败。修复 `ClipMuscleConstant.HasShortIndexArray` 的短索引分支后，导出17条原始 `Emo_Watchmaker_00_*`。其中11条主动作有完整72根面部变换路径：

`Ani_Default`, `Ani_CloseEye`, `Ani_Blink`, `Ani_Idleshow`, `Ani_Battle_Hit`, `Ani_Battle_Stun`, `Ani_PhotoGraph_Angry/Gentle/Shy/Surprise/Trouble`.

- 原始曲线按FBX层级完整路径的CRC32匹配至最终327骨rig。
- 右侧镜像骨含有约180°的静止朝向；不能把原始四元数直接写到Blender pose basis。最终按原始 `Default` 帧作为朝向基准，并重新渲染核对了眉眼开合方向。
- PBR保存11个名为 `原版_Ani_*` 的Action（每条288条旋转曲线，60fps，保留原时长），默认不激活。
- 从每个原片峰值烘焙1个新形态，追加到原有45个程序形态之后；没有删除旧表情。
- 最终重新导出时 mmd_tools 将56个形态写入PMX，结构验证与重导入确认均通过。

**数据诚实性：** 原片表情偏克制，原版派生峰值形变幅度约0.46–3.58mm；没有人为放大。只应用了旋转通道，没有声称恢复了原片很小的平移通道。17条中其余6条独立默认/分层小片段没有完整映射到当前rig，不计作恢复主轨道。

### 本机原生验证

- 引擎：MikuMikuDance 9.32 64位（繁体汉化），直接使用原生物理演算与帧导出，不是 Blender 模拟冒充原生。
- 每个动作在独立新MMD实例、单一模型场景载入冻结基线或候选。`Hold on Tight` 的原始路径含 `†`，先失败后把VMD逐字节复制到ASCII路径重跑；失败样本不计入证据。
- C01三动作 **476/476** 抽检帧完成，`rc=0`、`missing=0`。联系表逐格查看未见飞散、冻结、消失或新碰撞造成的拉扯爆点。
- 轮廓守卫仅用于发现空画面/崩坏，不作为画质指标。
- 重新导入最终PMX后再次在原生MMD播放，保存了实际帧作为冒烟证据。

### 当前边界与未完成

- C01修的是长摆对双臂的**碰撞白名单覆盖**，不是布料有限元、也不保证逐三角零穿插。
- **没有开启**布料互撞、配饰互撞或头发撞身体；57个头发动态件仍碰撞隔离。
- C02/C03（上装补对侧臂等更激进实验）仅隔离构建，**未晋级、不属于最终交付**。
- 原生外观复验是顺序步进后每5帧抽检（共476张联系表逐格查看），不是人工放大审阅全部2364帧；单前视不能证明所有内侧、背面、薄褶边绝无穿插。
- `Hold on Tight` 等快速扭身/提膝帧仍有贴身布边/袖片的潜在浅穿插风险。

更详细的技术记录见 [docs/architecture.md](docs/architecture.md) 与 [docs/verification.md](docs/verification.md)。

### 仓库结构

```text
README.md                    Bilingual overview
docs/architecture.md         Pipeline design, invariants and data contracts
docs/verification.md         Validation gates, final metrics and limitations
scripts/blender/             Blender / SekaiBlender / mmd_tools workflow scripts
scripts/stage2/              Native scan and collision-candidate experiment scripts
verification/summary.json    Asset-free machine-readable summary
```

### 如何复用

1. 按 [scripts/README.md](scripts/README.md) 准备 Blender、SekaiBlender+mmd_tools、AnimeStudio及原生MMD。工具本身不随仓库分发。
2. 在项目根放置你有权使用的源资源；这是私有工作目录，不要将第三方游戏资产提交到 Git。
3. 脚本保留了作者本机路径常量（如 `E:\try-ai\Clockmaker_Blender`、Blender可执行文件路径）。使用前请改为你的路径或环境配置。
4. 先跑结构验证，再跑原生测试。未经原生复验的候选不要覆盖最终文件。

### 版权与免责声明

本项目只分享工程方法、脚本和自编摘要。角色、游戏资源、第三方工具与动作VMD归各自权利人/作者所有；仓库不含它们。请只对你有合法访问和使用权的资源运行这些脚本，并遵守原软件许可。

---

## English

### What this is

An engineering pipeline that turns the source **Watchmaker_00 / Hearthlorn** rig from *Honkai: Star Rail* into a playable MMD model. The goal is not a one-shot export, but a repeatable, auditable, rollback-friendly workflow:

1. Restore PBR appearance, eye materials, and skin tone.
2. Bake expressions from the original 72-bone facial rig.
3. Rebuild MMD secondary motion so accessories follow and swing instead of freezing or exploding.
4. Recover original `Emo_Watchmaker_00_*` emotion animation and bring it into PBR Actions and PMX Vertex Morphs.
5. Validate in **native MikuMikuDance**, using three VMD motions and isolated candidate files.

### Verified deliverable recorded by this repository

| Artifact | Result |
|---|---|
| PBR `.blend` | 32,349 verts / 39,645 tris; 327 deform bones; **57 shape keys = Basis + 45 procedural + 11 original-animation-derived** |
| Final PMX | 32,213 verts / 39,581 tris / 336 bones / 6 materials / 4 textures; **56 Vertex Morphs**; 222 rigid bodies / 193 joints |
| Final PMX SHA-256 | `7263F95AA4779FCD07871E7FC5A7C7DE559FA2E260AFE26962340A6D159F78B8` |
| Re-imported project | mmd_tools: 222 `RIGID_BODY`, 193 `JOINT`, 336 armature bones, 57 mesh shape keys |
| Structural report | all 52 fields `true` (51 checks + summary) |
| PBR SHA-256 | `3D014A31DB3E74719C0B3117BEB8DE65DEA4FF63A6F1129C3840442F832219AA` |

These hashes identify the author's local deliverable. Third-party game assets are not redistributed, so a fresh clone cannot byte-reproduce the models.

### Physics design

Disabling collision masks made cloth follow early on, but it penetrated the body. The final design instead uses:

- **193 dynamic capsules**: 193 of 195 `_JNT` bones carry skin weights and all have dynamic bodies; the other two are anchor-only. Hair: mode1/57; cloth and accessories: mode2/136.
- **13 inner-body collision capsules** for torso and limbs, groups 4–8.
- **6 attached accessory-part rigid bodies**: `ShoulderPart1_R/L`, `ElbowPart1_R/L`, `HipPart1_R/L`; each now owns a mode0 follow-bone capsule. They were missing when only `_JNT` bones were counted.
- **10 structural anchors** with mask 0: joint endpoints only, no collision.
- Dynamic capsules lie on bone-chain midpoints, with tip-lighter masses, damping about 0.98–0.99, and limited rotation on two axes.

### Stage 2: collision whitelist tuning

Native baseline coverage:

| VMD | Native frame range | Frame-by-frame stepping | Sampled renders |
|---|---:|---:|---:|
| `IRISOUT_M` | 0–785 | 786 | 158 |
| `Hold on Tight` | 0–436 | 437 | 89 |
| `Phut Hon` | 0–1140 | 1141 | 229 |
| Total |  | 2364 | **476** |

Candidate **C01** changes only the collision masks of 41 `PHY_CoatHem_*` coat-tail bodies: `400 → 496`, adding both arm groups. Radii, masses, damping, limits, mesh, skeleton, and morphs were untouched. It was promoted only after native revalidation on all three motions. Final dynamic mask histogram:

`496:81, 336:2, 48:34, 80:19, 0:57`

### Original emotion recovery

The local AnimeStudio build failed on newer SR clips because `ClipMuscleConstant.HasShortIndexArray` selected the wrong index-array width. Patching the SR short-index branch allowed export of 17 original `Emo_Watchmaker_00_*` clips. Eleven main clips have complete paths for all 72 facial transform bones:

`Ani_Default`, `Ani_CloseEye`, `Ani_Blink`, `Ani_Idleshow`, `Ani_Battle_Hit`, `Ani_Battle_Stun`, `Ani_PhotoGraph_Angry/Gentle/Shy/Surprise/Trouble`.

- Transform paths were matched by CRC32 against the complete original FBX hierarchy.
- Right-side mirrored bones carry roughly 180° rest orientations. Raw absolute quaternions therefore **cannot** be written directly into Blender pose basis. The working implementation derives the pose relative to the original `Default` orientation and was checked with rendered eye direction.
- PBR stores 11 Actions named `原版_Ani_*`: 288 rotation curves each, 60fps, original duration, no action active by default.
- Each clip's original peak was baked into one appended morph. Existing 45 procedural morphs were retained.
- Final PMX now embeds **56 Vertex Morphs**; mmd_tools re-import and structural checks passed, and the regenerated PMX was loaded and played in native MMD.

**Honest scope:** original micro-expressions are subtle, with peak vertex displacement around 0.46–3.58mm; values were not amplified. Only rotation channels were applied; tiny original translation channels are not claimed restored. Six auxiliary default/layered fragments did not map completely and are not counted as recovered main clips.

### Validation boundaries

- Native MMD 9.32 x64 actually ran physics and exported frames; no Blender render substitutes are counted as native evidence.
- Each motion ran in a fresh single-model instance. The `†` characters in the original `Hold on Tight` path broke an automation dialog; an identical ASCII-path mirror was used and the failed run was excluded.
- C01: **476/476** sampled frames exported, `rc=0`, `missing=0`. Contact sheets were inspected for explosion, freezing, disappearance, and collision-induced snap-back; silhouette guards only detect empty/corrupt frames, not visual quality.
- **Not delivered:** cloth–cloth self collision, accessory–accessory collision, or hair–body collision. The 57 hair dynamic bodies remain collision-isolated.
- C02/C03 (more aggressive opposite-arm tops/hair experiments) remain isolated and unverified.
- Sampling is one frame every five while stepping every native frame; it is not a manual 100% zoom review of all 2,364 frames. Front-view renders cannot prove zero intersection for inner surfaces, backs, or thin trims. Fast twists/knee raises may still have shallow contact or clipping.

See [docs/verification.md](docs/verification.md) for the full evidence matrix.

### Reuse

Tool binaries and game data are not bundled. Scripts retain original local path constants as a transparent record of the working setup; edit them for your environment. Never commit extracted game assets or third-party motion files. A short guide is in [scripts/README.md](scripts/README.md).

### License / rights

No license is granted for third-party characters, game assets, tools, or motion data—they are not included here. The documentation and author-written scripts are provided as a technical record; consult the original authors/rights holders before redistributing related assets.
