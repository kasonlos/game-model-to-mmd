# 完整执行手册：从游戏绑定模型到可验收的 MMD 模型

> **使用前提与合规声明：** 本项目仅为学习交流与技术研究，不用于商业用途，非官方项目。仓库不提供任何游戏资源或第三方工具。使用者必须自行提供**对应游戏的合法资源目录**、**目标角色名字或内部角色 ID**、有权使用的工具与操作权限。请遵守适用法律、游戏服务条款、软件许可和知识产权；不得用于侵权、绕过访问控制或商业分发。因自行提供的资源与使用行为产生的后果由使用者承担。


本手册给出端到端操作顺序。`examples/hearthlorn` 是已实际跑通的**参考适配器**；换成其他游戏角色时，替换路径、骨骼映射、轮廓半径和证据门槛，不要替换验证原则。

## 0. 环境与输入

建议在 Windows 隔离工作目录操作，并确认有权处理源资产。

| 依赖 | 用途 | 备注 |
|---|---|---|
| Python ≥3.10 | 通用profile/报告CLI、图片接触表 | 通用CLI无第三方依赖；Contact sheet参考脚本用Pillow |
| Blender 3.0 | PBR烘焙与渲染 | 参考适配器用；其他版本需验证API兼容 |
| SekaiBlender + `mmd_tools` | MMD骨骼转换、PMX导出/重导入 | 检查具体安装版本 |
| Windows 原生 MikuMikuDance | 实际物理播放/原生帧导出 | 参考环境MMD 9.32 x64 |
| 源游戏原始绑定、贴图、表情动画、VMD | 适配输入 | **不随仓库提供**，放私有目录，不进Git |

PowerShell变量示例（换成自己的路径）：

```powershell
$REPO = (Resolve-Path "path\to\game-model-to-mmd").Path
$ROOT = "path\to\private-character-workspace"
$BLENDER = "path\to\blender.exe"
$SEKAI = "path\to\SekaiBlender.exe"
$MMD = "path\to\MikuMikuDance.exe"
$PYTHON = "python"
$ADAPTER = Join-Path $REPO "examples\hearthlorn\scripts\blender"
```

开始前建立独立工作目录/备份，保留原始文件只读。对每个输入和最终产物记录 SHA-256、大小、日期和来源。

## 1. 安装/检验通用配置与报告工具

```powershell
Set-Location $REPO
& $PYTHON -m pip install -e .
& $PYTHON -m unittest discover -s tests -v
Copy-Item configs\project.example.json configs\my_character.json
& $PYTHON -m mmd_pipeline.cli validate-config configs\my_character.json
& $PYTHON -m mmd_pipeline.cli doctor configs\my_character.json
& $PYTHON -m mmd_pipeline.cli plan configs\my_character.json
```

编辑你的profile：工具可执行路径、workspace、adapter名称、rig规则、物理策略、动作列表、晋级门槛。`doctor`对占位路径返回非0是预期行为，配置好后应通过。

## 2. 源资产盘点（acquire）

若源为FBX，可参考 `examples/hearthlorn/scripts/blender/inspect_fbx.py`。在自己的Blender后台脚本至少输出：

- 对象列表、armature根/父子关系、骨数量/变形骨、蒙皮modifier、vgroup；
- 每顶点影响数、权重和min/max、负权重、无效group；
- 所有有非零权重的非面部配件骨清单（不能只筛 `_JNT`）；
- 面部控制子树的根、helper、每根主要控制影响的顶点和权重；
- 材质、贴图尺寸/格式、UV、法线、透明层；
- 源文件哈希和授权备注，写入私有 `manifest`。

在profile登记 `project.id/display_name/source_format/adapter/stages`。未知授权或原模型不可编辑时停在这里并报告。

## 3. PBR重建与外观（normalize_pbr）

参考脚本 `build_clockmaker_blend.py`、`render_preview.py`、`verify_clockmaker.py` 是失乡客具体适配代码。新角色要保留流程而非照搬骨名：

1. 从原始绑定建立干净PBR副本，保留UV、法线、权重和拓扑。
2. 设置材质/眼部层/透射、亮度、法线和肤色；用实际目标灯光渲染正/侧/面部，而不是只看出厂贴图。
3. 区分多子网格边界，检查眉毛/睫毛/眼白高光与发丝透明排序。
4. 将可变形面部控制骨保留；烘焙后仅隐藏helper，不破坏权重。
5. 输出PBR候选、渲染图、检查报告；静止时所有需要手动驱动的表情键值应为0。

报告门禁：

```powershell
& $PYTHON -m mmd_pipeline.cli inspect-report path\to\pbr-report.json
```

通用 `inspect-report` 要求报告有 `checks` 对象、显式布尔项全为true、无失败/缺失计数。旧的 `verify_clockmaker.py` 是45键历史的参考校验器，不自动适配其他角色或57键新版本，须按你的目标调整断言。

## 4. 建立MMD兼容绑定与材质（convert_mmd）

在**隔离副本**运行参考阶段脚本；先确认旧版脚本里的路径/中文骨名常量，再对当前适配器设置。以下是真实执行的调用形态，不是跨角色无需修改的命令：

```powershell
$W = Join-Path $ROOT "_work\mmd_build"
New-Item -ItemType Directory -Force $W | Out-Null

& $SEKAI -b "$ROOT\钟表匠_失乡客_Hearthlorn.blend" `
  -P "$ADAPTER\mmd_01_prepare.py" -- "$W\01_prepared.blend" *> "$W\01.log"

& $SEKAI -b "$W\01_prepared.blend" `
  -P "$ADAPTER\mmd_02_convert_rig.py" -- "$W\02_rig.blend" all *> "$W\02.log"

& $SEKAI -b "$W\02_rig.blend" `
  -P "$ADAPTER\mmd_03_use_mmdtools.py" -- "$W\03_mmd.blend" *> "$W\03.log"

& $SEKAI -b "$W\03_mmd.blend" `
  -P "$ADAPTER\mmd_04_finalize_export.py" -- "$W\character.pmx" "$W\exported.blend" *> "$W\04.log"
```

逐阶段检查：

- `mmd_01_prepare.py`：只留角色，绑定/材质/helper按预期。
- `mmd_02_convert_rig.py`：Convert-to-MMD属性回调可能记录非致命告警；必须检查后续阶段真实结果，不能仅凭退出码或一条日志判断成功。
- `mmd_03_use_mmdtools.py`：必须产生真实`ROOT`、MMD armature、带armature modifier的mesh。
- `mmd_04_finalize_export.py`：必须打印`FINAL_EXPORT_RESULT`并生成PMX/重导入工程；核对骨、材质、贴图、Morph。

## 5. 表情系统（build_expressions）

### 5A. 程序峰值表情

参考 `build_expressions.py`：

- 仅从原面部控制骨和实际蒙皮权重姿态求值；
- 相对Basis位移烘焙为独立Shape Key，均值/最大值/改变顶点数非零；
- 重建已有程序表情时保留Basis和命名/类别计划，不能误删其他层的键；
- 导出后PMX各Morph要有实际offset、名字与类别。

### 5B. 原游戏动画恢复（可选，视授权与数据可得性）

参考 `add_original_emotion_animation.py`：

1. 用你有权限使用的工具读取源 `AnimationClip`；处理序列化格式差异并保留原始clips摘要。
2. 将clip路径/哈希映射到真实骨骼；记录未映射片段，不把不完整映射说成全部恢复。
3. 区分右手/左手坐标与镜像骨静止旋转；**仅数值解析成功不能算正确**，要渲染核对闭眼/抬眉/嘴角方向。
4. 在PBR副本添加原始动作（如60fps、按原时长）和/或从原片关键姿态派生新Shape Key；不要覆盖手动批准的旧表情，默认不激活。
5. 重新导出到PMX，并核对新增Morph数量、offset非空、重导入shape keys数量。
6. 明确：`.blend` Action不等于PMX内嵌动画；PMX内嵌的是派生顶点目标。原片若只应用旋转/漏掉平移，要写报告。

## 6. 物理与碰撞（build_physics）

### 6.1 生成基础物理

参考 `mmd_08_optimize_pmx.py`；它重建rigid/joints并保留已导出的morph metadata。执行：

```powershell
& $SEKAI -b -P "$ADAPTER\mmd_08_optimize_pmx.py" -- `
  "$W\character.pmx" "$W\character_phys_tmp.pmx" "$ROOT\05_verification\morph_report.json" *> "$W\08.log"
```

所需报告合并/命名按你的适配器调整。参考脚本的骨名/区域编号/半径/偏好硬编码为失乡客，新角色必须改写。

### 6.2 刚体归属穷尽审计

- 枚举全部有权重非面部配件骨；对每一根确认绑定到至少一个刚体。
- 区分动态链、刚性跟随部件、结构锚点。后缀`_JNT`不是唯一标准。
- 动态胶囊沿真实骨链轴放置；质量/阻尼/角度限位/半径要有参照或测量。
- 只给关节用的锚点应极小并排除碰撞。
- 输出`unique_rigid_owners`、`missing_parts`、各模式数量及绑定骨名列表。

### 6.3 碰撞覆盖和成对检查

- 身体静态碰撞胶囊分组：躯干/左右臂/左右腿；半径放在实际皮肤轮廓内，不能把整个动态链包死。
- 服装/配饰动态件与静态区域都设置掩码；程序互检`dyn bit static`与`static bit dyn`成对。
- 对不同衣片/袖子/长摆按区域白名单分配，不凭“名字左右”盲配；若发现名字与位置不符，单独隔离实验。
- 记录初始间隙/浅重叠/包围死锁分类；扩大碰撞半径后重新做间隙审计。
- 头发、布料自碰撞等未开启时明确写边界，不能用“启用碰撞136件”暗示全部开启。

### 6.4 结构验证与重导入

在目标PMX候选上运行适配后的验证器，例如参考 `verify_mmd_pmx.py`（其期望值专用于参考角色56 Morph/222刚体，其他角色需改）。必须生成包含布尔`checks`的JSON：

```powershell
& $PYTHON -m mmd_pipeline.cli inspect-report path\to\structure-report.json
& $SEKAI -b -P "$ADAPTER\mmd_05_reimport_probe.py" -- "$W\final_candidate.pmx" "$W\reimport.blend" *> "$W\reimport.log"
```

核对重导入：rigid/joint数、骨头数、mesh shape keys、morph非空、材质/贴图引用存在。

## 7. 原生多动作回归（validate_native）

必须用真实目标引擎，不能拿Blender近似渲染当原生证据。参考 `examples/hearthlorn/scripts/stage2/` 是方法示例，完整驱动/输入依赖未全部打包。

每个动作：

1. 从冻结基线做只读备份并记录hash。
2. 开启原生引擎新实例，只载入一个PMX。
3. 载入一个VMD；记录帧范围、fps、骨骼名兼容性；非ASCII路径若对话框失败，用逐字节相同副本放ASCII路径并从新实例重跑；失败证据单列。
4. 从首帧按原生`frame set`顺序前进到末帧；每隔N帧让引擎输出真实图像并记录帧号，包含末帧。不要只抽关键帧冒充逐帧步进。
5. 联系表人工逐格查看：飞散、冻结、消失、大面积穿插、袖/摆被吸在肢体上等。
6. 轮廓/像素守卫可辅助找空帧/碎裂，不当画质指标。
7. 至少多支动作覆盖抬臂、交叉、扭身、提膝、下蹲；记录哪些角度/背面未看。

## 8. 候选调优与晋级（promote_release）

1. 冻结baseline PMX、备份hash。
2. 新建候选目录，放独立PMX、贴图、spec、manifest。只做一类变量：
   - 例：参考C01的41个长摆动态体mask `400→496`，补左右臂。
   - 不改半径/质量/阻尼/网格等无关字段。
3. 结构验证 → 重导入 → 相同三动作全帧步进/抽帧。
4. 如果原生复验不通过：不晋级，保留日志/回滚，下一候选重新从baseline开始。
5. 只有全部通过才复制候选到正式路径；重新计算hash，确认**最终hash==被原生验证的候选hash**。
6. 更新结构报告、重导入工程、校验和、变更说明与限制。

## 9. 最终交付验收清单

- [ ] 来源/使用权明确，私有原始资产未进Git。
- [ ] PBR与PMX均为单独隔离构建；最终产物及重导入工程hash记录。
- [ ] PBR表情和PMX morph层数、类别、非空、静止值核对。
- [ ] 有权重配件骨全部有归属说明；不是只统计动态`_JNT`。
- [ ] 动态/静态碰撞成对、区域白名单按部位核对；未开启类别明确。
- [ ] 结构报告显式布尔检查全部true。
- [ ] 重导入成功，关键计数吻合。
- [ ] 原生多动作逐步进帧+抽帧复查通过；检查过的范围与没检查的明确写出。
- [ ] 最终文件字节等于通过验收的候选。
- [ ] README/变更记录/报告没有过度宣称“零穿模”“全碰撞”“任意动作兼容”。

## 10. 常见失败与排查

| 现象 | 优先排查 |
|---|---|
| MMD能开但不跟随/冻结 | 动态球被粗静态体包死；初始重叠；关节端点/权重骨缺失 |
| 衣物大幅穿入身体 | 动态mask全0或区域白名单漏侧；静态半径不足/位置偏；未开自碰撞而误以为已开 |
| 配件完全没物理 | 只筛`_JNT`漏掉非JNT有权重部件；实际骨名与预期不一致 |
| 原版表情方向反/半闭眼 | 左右手坐标转换错误；镜像骨静止旋转未从绝对旋转中去除；只验证了解析没验证渲染 |
| PMX导入少Morph | 导出前没有把新增Shape Keys写入或没有重建PMX；旧报告期望值没更新；名字编码问题 |
| 原生验证没动 | 可能只截了暂停帧；检查是否真正点击/调用播放或原生frame set |
| Unicode VMD路径失败 | 对话框/代码页不兼容；复制到ASCII路径并校验hash重跑，失败样本排除 |
| 导出脚本报回调异常但rc=0 | 检查后续真实中间产物/最终计数，不能只凭rc或单条日志 |

## 11. 可复用的交付模板

最终报告至少包含：

```text
source + authorization note
baseline path / bytes / SHA-256
candidate path / bytes / SHA-256 / exact diff
structural report: checks_passed / checks_total / all_checks_passed
roundtrip: imported counts / engine version
native: engine, motion files+hashes, frame ranges, step count, sample count, rc/missing
visual observations: reviewed regions, suspicious frames
limitations: unverified views, disabled collision categories, omitted animation channels
promotion proof: final SHA-256 == tested candidate SHA-256
```

参考实现的实际数值、产物哈希和限制见 `docs/case-studies/hearthlorn.md`。该案例是适配实现的证据，不是通用工具对任意游戏模型的质量保证。
