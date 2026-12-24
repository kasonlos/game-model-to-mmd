# game-model-to-mmd
### 通用游戏模型 → MMD 模型转换、表情与物理验证工具箱

[简体中文](#简体中文) · [English](#english)

> **Code and documentation only. No game assets are redistributed.**


## 使用前必须自行提供 / Required inputs supplied by the user

**本项目不附带任何游戏客户端、资源目录、角色模型、贴图、动作数据或第三方工具。** 使用者必须自行准备：

1. **对应游戏的资源目录**——你有权访问和使用的已安装游戏或其合法导出的资源目录；脚本/profile 中的路径需自行填写。
2. **目标角色名字（或内部角色 ID）**——用于定位该角色对应的骨架、网格、材质、贴图、表情与动作。不同游戏规则不同，不能保证自动识别，你需要编写或调整适配器。
3. 有权使用的 Blender、mmd_tools/SekaiBlender、原生 MikuMikuDance、Python 等运行环境。
4. 源资源的合法使用许可及相应合规授权。

> ### 合规声明 / Compliance notice
> **本项目仅为学习交流与技术研究，不用于商业用途；不代表任何游戏厂商、角色或工具权利人的官方立场。** 本项目与米哈游/HoYoverse 及其他权利人无关联，未获其赞助或背书。仓库不包含、也不提供任何游戏原始资产、破解程序、密钥、账号或第三方工具。使用者应自行取得并遵守所在地区法律、游戏服务条款、软件许可和知识产权规定；不得用本项目侵权、绕过访问控制、规避收费、商业分发或从事其他违法用途。因使用本项目或自行提供的资源产生的后果由使用者自行承担。


---

## 简体中文

### 定位

这是一个面向**任意有合法使用权的绑定角色**的工程框架：把源模型（例如 FBX/`.blend`）整理为可交付的 MMD 模型（PMX）和保留完整编辑能力的 Blender 工程，同时用可复查的证据决定某个改动能否进入最终版。

它不绑定某个角色、游戏或文件名。仓库中的 [Hearthlorn 参考适配器](docs/case-studies/hearthlorn.md) 是一套已实际跑通并被验证的实现；其他角色使用自己的骨骼命名、材质、表情与碰撞规则作为新的 adapter/profile。

**通用的是流程、配置、审计规则和验证门槛；不是声称同一份骨骼映射会自动适配所有游戏。**

### 适用对象

- 有原绑定、蒙皮权重、材质贴图的可编辑人形/拟人角色；
- 希望转换成 PMX 并在原生 MikuMikuDance 里稳定播放；
- 关注衣物/配饰次级运动、碰撞与表情质量；
- 需要让改动可回滚、可量化、能说明局限，而不是“看起来导出了”。

当前参考实现面向 **Blender / SekaiBlender + mmd_tools / Windows 原生 MMD**。仓库的配置校验、报告门槛和阶段模型是纯 Python 标准库，可在其他平台使用；实际 Blender/MMD适配器按其工具平台运行。

### 通用流水线

```mermaid
flowchart LR
    A[源资产 Source assets] --> B[项目档案 Profile]
    B --> C[标准化 PBR 工程]
    B --> D[MMD 兼容绑定/材质]
    C --> E[表情系统 Expression system]
    D --> F[刚体+关节+碰撞区域 Physics]
    E --> G[重新导出 PMX]
    F --> G
    G --> H[结构验证]
    H --> I[重导入]
    I --> J[原生引擎多动作验证]
    J --> K{晋级门槛?}
    K -->|通过| L[发布版本+SHA清单]
    K -->|失败| M[隔离候选/回滚]
```

| 阶段 | 通用目标 | 进入下一阶段的条件 |
|---|---|---|
| `acquire` | 建立来源、许可与资产清单 | 有权使用，文件哈希固定 |
| `normalize_pbr` | 几何、法线/UV、PBR材质、色彩校准 | 渲染检查通过，源绑定未破坏 |
| `convert_mmd` | 骨骼映射、IK、材质/贴图/显示元数据 | 可重导入，基础播放正常 |
| `build_expressions` | 程序形态、原动画恢复、命名/分类 | 每个morph非空，静止值为0，重导入数量一致 |
| `build_physics` | 动态胶囊、关节、静态碰撞区、按部位掩码 | 每个有权附件都有归属；掩码双向；无遗漏审计 |
| `validate_structure` | 顶点/权重/骨/形态/物理数学校验 | 报告全部布尔检查为true |
| `validate_native` | 原生引擎真实物理播放、多VMD、抽帧复查 | 无飞散/冻结/丢失/明显回归 |
| `promote_release` | 复制已验候选、更新报告与清单 | 只有通过全部门槛才可覆盖最终文件 |

 详细设计见 [通用架构](docs/architecture.md)；验收门槛见 [验证手册](docs/validation.md)；从盘点、转换、表情/物理后处理到原生复验与晋级的完整命令见 **[完整执行手册（简体中文）](docs/runbook.zh-CN.md)**。给AI编码代理使用的入口是根目录 [SKILL.md](SKILL.md)。

### 配置驱动入口

仓库包含一个无第三方依赖的 Python 工具 `mmd-pipeline`（要求 Python ≥3.10）。

```bash
python -m pip install -e .
mmd-pipeline validate-config configs/project.example.json
mmd-pipeline plan configs/project.example.json
mmd-pipeline doctor configs/project.example.json
mmd-pipeline inspect-report path/to/verification.json
```

- `validate-config`：检查 profile 的模式、适配器、阶段与必填工具。
- `plan`：按标准顺序输出将要执行的阶段。
- `doctor`：检查本机工具路径；占位路径会明确报缺失。
- `inspect-report`：只放行全部显式布尔检查为true、且无失败/缺失计数的报告。

[通用示例 profile](configs/project.example.json) 展示如何声明你的工具、骨架与验证策略。实际角色适配脚本仍需按源资产调整路径和命名；本工具不会自动反编译或提供受版权保护的源资产。

### 如何适配一个新角色

1. 建立自己的 `configs/<character>.json`，或复制 [通用示例](configs/project.example.json)。
2. **绑定层**：建立骨骼名字映射、权重上限、面部控制骨范围、隐藏 helper 策略。
3. **外观层**：登记原材质/贴图/眼睛层与肤色校准；贴图放 Git 之外。
4. **表情层**：可以选择从面部控制骨烘焙程序表情，也可以恢复原始 clip；二者都应作为独立层并保留旧层。
5. **物理层**：先做“所有配件骨→刚体”的完整归属审计，再分配动态/跟随型/锚点胶囊和区域掩码。
6. **验证层**：结构验证只证明数据和约束；必须再用实际原生引擎播放多个动作并人工复查抽帧。
7. 把角色专属路径、数值、报告放在 `examples/<character>/` 或独立仓库；通用核心不依赖它。

### 通用工程不变量

这些规则来自真实故障，适用于所有适配器：

1. **全关碰撞不是修复物理。** 能让衣服动不代表能拦住它进入身体。
2. **只统计 `_JNT` 会漏配件。** 必须反向枚举所有有权重且非面部的配件骨，检查它是否真的有刚体归属；命名后缀只是线索，不是证明。
3. **动态与静态碰撞必须成对开放。** 只改一边相当于没有碰撞。
4. **先阻止冻结，再谈增加碰撞。** 初始静置胶囊不能整段被静态球包住；扩大半径必须重新审计间隙。
5. **不拿一种运动当全部。** 至少包含抬臂、扭身、交叉手、提膝/下蹲的不同动作；原生逐步进帧并抽样复查。
6. **结构通过不等于零穿插。** 胶囊近似、单视角抽帧都有边界；未开启的碰撞类型（头发、布料互撞等）必须写明。
7. **候选隔离、门禁晋级。** 最终文件只接受经完整原生验证的候选；失败实验不混入交付。

### 参考适配器与已验证基线

[Hearthlorn / 钟表匠参考适配器](docs/case-studies/hearthlorn.md) 用本框架完成了：

- PBR外观、眼睛与暖肤色校准；
- 45个面部权重烘焙的程序表情，另有11个从原始游戏表情动画派生的形态；
- 327/336骨、PMX 56 Morph的结构验证与重导入；
- 物理从冻结胶囊→身体碰撞→补齐6个漏掉的非JNT配件骨；
- 三套VMD的原生MMD基线抽检共476帧，并用隔离候选C01补全长摆对双臂的白名单；
- 明确未开启头发/布料互撞、配饰互撞等边界。

参考数值、哈希与完整验证矩阵见 [案例研究](docs/case-studies/hearthlorn.md) 和 [机器可读证据](examples/hearthlorn/verification/summary.json)。它们是**参考实现的证据，不是通用框架对所有角色的性能承诺**。

### 仓库结构

```text
mmd_pipeline/                     通用、无依赖的配置/报告/CLI包
SKILL.md                         Agent Skill入口、任务边界与必须执行的流程
configs/                        通用profile模板 + 一个参考角色profile
docs/architecture.md            通用架构与数据契约
docs/validation.md              通用证据门槛与调参手册
docs/runbook.zh-CN.md           从输入到发布的分步命令与验收清单
docs/case-studies/hearthlorn*.md 参考实现的详细案例，不是核心依赖
examples/hearthlorn/             参考适配器脚本与脱敏验证摘要
tests/                           标准库单元测试
```

### 明确边界（通用工具不会替你解决的事）

- 不提供游戏资产、模型、贴图、动作VMD或第三方工具二进制。
- 不会自动识别任意游戏的全部骨骼/表情/材质；每条流程都需要一个明确适配器。
- 外形与穿插是三维问题；结构报告不能证明逐三角零相交，单前视抽帧也不能。
- 原生验证耗时长且依赖操作系统 GUI/原生引擎；自动化门禁只能复核记录，不能替代实际测试。
- 没有许可证授权第三方角色或工具。请只处理你有合法访问、修改和使用权的资产，并遵守上游许可。

### 版权与免责声明

本项目仅分享工程方法、脚本和自编摘要。角色、游戏资源、第三方工具与动作 VMD 归各自权利人/作者所有；仓库不含它们。**本项目仅为学习交流，不用于商业用途。** 使用者须自行提供对应游戏的合法资源目录与目标角色名字；项目作者不提供游戏资源，也不保证任意角色无需适配即可转换。使用本项目即表示你理解并自行承担合规与使用风险。

---

## English

### What this project is

> ### Required prerequisites supplied by the user / Disclaimer
> **This project is for learning, exchange, and technical study only; it is not for commercial use.** It is unofficial and not affiliated with, sponsored by, or endorsed by any game publisher, character rights holder, or tool vendor. No game client, resource directory, models, textures, animation clips, motion data, keys, or third-party tools are supplied. **You must provide your own lawfully accessible game resource directory and the target character's name or internal ID**, plus authorized Blender, mmd_tools/SekaiBlender, native MikuMikuDance, and Python environments. Laws, terms of service, licenses, and copyright apply; do not use this project for infringement, access-control circumvention, paywall evasion, commercial redistribution, or other unlawful activity. You are responsible for your inputs and use.


A workflow toolkit for turning **any authorized, rigged character** (for example FBX or `.blend`) into a deliverable MikuMikuDance model, while preserving an editable Blender source project and evidence-based release gates.

It is not tied to one game, character, or filename. The [Hearthlorn reference adapter](docs/case-studies/hearthlorn.md) is one complete, tested implementation; another character supplies its own bone naming, materials, expression definitions, and collision profile.

**The workflow, profiles, audits and validation gates are generic. This is not a claim that one hard-coded skeleton mapping works automatically for every game.**

### Pipeline stages

| Stage | Purpose | Exit condition |
|---|---|---|
| `acquire` | Record provenance, usage rights and immutable inputs | Hashes fixed; authorized use |
| `normalize_pbr` | Geometry, normals/UVs, PBR materials and color | Visual review passes; source rig intact |
| `convert_mmd` | Bone mapping, IK, materials, display metadata | Re-import succeeds; basic playback works |
| `build_expressions` | Procedural and/or original clip recovery | Non-empty targets, rest values zero, counts reconcile |
| `build_physics` | Dynamic capsules, joints, static regions, masks | Every weighted accessory owned; mutual masks; coverage audit |
| `validate_structure` | Numeric geometry/rig/morph/physics checks | Every required boolean is true |
| `validate_native` | Real engine playback on multiple motions | No explosion, freeze, loss or reviewed regression |
| `promote_release` | Promote only the approved candidate and refresh manifests | All gates passed |

See [architecture](docs/architecture.md) and the [validation playbook](docs/validation.md). The complete command-by-command runbook (Simplified Chinese) is [docs/runbook.zh-CN.md](docs/runbook.zh-CN.md). Coding agents can start with [SKILL.md](SKILL.md).

### Config-driven entry point

A dependency-free Python≥3.10 package is included:

```bash
python -m pip install -e .
mmd-pipeline validate-config configs/project.example.json
mmd-pipeline plan configs/project.example.json
mmd-pipeline doctor configs/project.example.json
mmd-pipeline inspect-report path/to/verification.json
```

`validate-config` checks schema, adapter, stages and required tools. `doctor` resolves configured executables/paths. `plan` prints the ordered workflow. `inspect-report` passes only when every explicit boolean check is true and no failure/missing counters are present.

Start from the [generic profile](configs/project.example.json), then write an adapter for your character's rig and naming. The helper does not extract copyrighted assets for you.

### Adapting another character

1. Create a profile (copy the generic example).
2. **Rig:** map bones, enforce influence limits, identify facial controls and helper visibility.
3. **Look:** assign original materials/eye layers and calibrate color while keeping textures out of Git.
4. **Face:** optionally bake procedural expressions from facial controls and/or recover source clips; treat layers independently and preserve earlier keys.
5. **Physics:** audit all weighted accessory bones against rigid-body ownership before assigning dynamic, follow-bone, or anchor-only capsules and regional masks.
6. **Evidence:** structural checks prove data invariants only. Run the real target engine on multiple motions and review sampled frames.
7. Keep character-specific values under `examples/<character>/` or a separate repo; the core stays character-neutral.

### General invariants learned from failures

- Disabling collision is not a physics fix. Motion without response is not cloth collision.
- Counting only suffix-style `_JNT` bones misses weighted accessory parts. Audit weighted, non-facial bones against actual rigid ownership.
- Collision masks must be reciprocal; one-sided masks do nothing.
- Prevent locked cloth before increasing coverage. Audit rest clearance whenever radii change.
- One motion is not validation. Cover raised arms, twists, crossed arms, knee lifts and crouches in native playback.
- Structural success is not zero triangle intersection. Capsule approximations and sampled single views have explicit limits.
- Isolate candidates; promote only after full native gates pass.

### Reference adapter

The [Hearthlorn adapter](docs/case-studies/hearthlorn.md) demonstrates PBR restoration, 45 procedural plus 11 original-animation-derived morphs, a 327/336-bone rig, complete accessory-rigid audit including six non-`_JNT` parts, and native MMD regression across three motions (476 sampled frames) with an isolated C01 whitelist candidate.

These are reference measurements only, not promises for arbitrary characters. See the [case study](docs/case-studies/hearthlorn.md) and [machine-readable evidence](examples/hearthlorn/verification/summary.json).

### Repository layout

```text
mmd_pipeline/                     Generic dependency-free profile/report/CLI package
SKILL.md                         Agent Skill entry point, rules, stop conditions
configs/                         Generic profile template + one reference-character profile
docs/architecture.md             Generic architecture and data contracts
docs/validation.md               Generic evidence gates and tuning playbook
docs/runbook.zh-CN.md           End-to-end Chinese execution runbook
docs/case-studies/hearthlorn*.md Detailed reference case (not a core dependency)
examples/hearthlorn/             Reference-adapter scripts and sanitized evidence summary
tests/                           Standard-library unit tests
```

### Boundaries

- No game assets, models, textures, motion VMDs, or third-party tool binaries are bundled.
- Arbitrary games are not auto-detected; each source rig needs an explicit adapter.
- Structural reports do not prove triangle-level nonintersection; native sampling cannot prove every unseen angle.
- Native validation is slow and depends on a real engine/runtime. Gates summarize evidence; they do not replace real playback.
- No rights are granted to third-party characters, tools or motion data. Use only assets you are authorized to process.
- **Learning/exchange only, non-commercial, unofficial disclaimer:** This repository is a technical study record. You must source your own licensed game resource directory and specify the target character; the authors provide no game assets and make no guarantee that an arbitrary character works without a dedicated adapter.

### License / rights

No third-party character, game asset, tool, or motion data is included. Author-written code and documentation are provided as a technical workflow record; consult the relevant rights holders and upstream licenses before redistributing derivative assets.
