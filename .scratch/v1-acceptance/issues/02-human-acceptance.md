# 02 独立人工验收

Triage: ready-for-human
Status: pending
Type: task
Blocked by: 01

## 工作

排期：在 [优化轨迹浏览](../../optimization-trajectory/spec.md)及技术验证完成后，与外部视觉对照一起执行。当前仍为 **Not Run**；Agent 维护实际交付的候选身份，不将旧候选证据自动转移给新候选。

使用者按 `validation/human/SOP.md` 在 Blender 5.1.1 中从安装开始，检查输入、显示、导出和工程保存重开，再执行本次要求的专题；截图就地按指定名称保存，问题直接反馈。当前公开 P02 案例与历史本机限定输入分别按来源清单定位，不再把所有 P02 输入视为本机限定。Agent 按 `validation/agent/COVERAGE.md` 维护数值、节点、错误边界与恢复检查；修复后重做受影响范围。

## 验收

所需公开和本机案例具备真实输入，并由使用者反馈实际操作完成范围及发现的问题；教程中无需填写结果表或签署文件。节点与数值完整覆盖由 Agent 技术报告维护，独立用户操作和科研接受仍须实际确认，不由自动化报告或 Agent 画面推导。

## 本次正式版验收清单（2026-10-27）

范围：Windows x64 / Blender 5.1.1，按 [v1 规格](../spec.md)准备 `v1.0.0`。本清单整理现有证据和待办，不表示本轮已执行人工验收，也不扩大到其他平台。独立人工操作、科研接受和最终正式包验收仍为 **Not Run**。

### 推荐候选与操作材料

推荐使用现有 [qcblender-0.1.0.zip](../../../validation/shared/install/qcblender-0.1.0.zip)作为本轮独立功能验收基线；这是已发布的 **Alpha**，尚不是正式版 RC。包身份的权威入口仍是 [current-install.json](../../../validation/agent/current-install.json)。

| 身份 | 本轮固定值 |
| --- | --- |
| 源码 | `bec0877d025d95a291e99efdbc09fdad9c423be6` |
| 文件大小 | 50,999,095 字节 |
| SHA-256 | `020efb1652c7f1ed9309d032bfd454898db95a61ec099c5109f43ad037006642` |
| Windows CI | run `40341330234` / artifact `12659470998` |
| 外部下载 | [已发布的确切 Alpha ZIP](https://github.com/psiQAQ/QCBlender/releases/download/v0.1.0/qcblender-0.1.0.zip) |
| 适用环境 | Windows x64 / Blender 5.1.1 |

选择依据：本轮实际核对了本地包大小和 SHA-256；该包已有隔离安装、真实 GUI、七个运行时模块及冷重开证据。最新主干 `ff7e32499fe3073d0d7ff1ab35078dc9ab01e164` 与上述发布源码的 `qcblender/` Git tree 相同，依赖锁和构建 requirements 无差异。最新 CI run `40443226100` / artifact `12707690398` 虽已成功，但没有它自身的最终 GUI 安装证据；仅因文档和 CI 变化更换验收包没有实际收益。此比较不表示两个构建 ZIP 字节相同。

操作时采用当前仓库的 [人工 SOP](../../../validation/human/SOP.md)及其 12 个专题（本清单对应主干 `ff7e324`），输入由 [共享数据入口](../../../validation/shared/data/README.md)定位，包括公开 Gaussian v2、表面投影与 AICD 样本。已发布的教程 ZIP 保留发布时内容，不包含发布后所有文字修订。

当前记录的日常 Blender 安装仍是源码 `43125d44`、包 SHA-256 `0c72a26488417b6969ea3f8645339fc9218be17aa8d381d5e1f4b77fb7782e1b`，不能直接当作上述 Alpha。开始验收前确认实际安装；优先使用独立测试配置，并保存已有工程。本清单没有执行安装或修改日常环境。

### 可以复用的证据

下列 Passed 属于原记录的版本和输入。复用前由 Agent 对照有关源码、输入、参数及环境；身份改变或受影响的部分才补验。历史通过不能直接变成最终正式 RC 或独立使用者通过。

| 项目 | 已有证据与结论 | 复用边界 |
| --- | --- | --- |
| 推荐 Alpha 包安装与运行 | [发布记录](../../../validation/agent/acceptance/releases/v0.1.0/publication.json)、[安装身份](../../../validation/agent/current-install.json)：确切 ZIP、隔离 GUI 安装、远端仓库安装、七模块、工程冷重开 Passed | 可用于本轮技术基线；你的实际安装操作仍需确认；最终正式 ZIP 另验 |
| 当前产品自动检查 | [最新候选 CI](https://github.com/psiQAQ/QCBlender/actions/runs/40443226100)：科学检查、单元检查、节点资产、原生安装和公开复现 Passed | 产品源码及依赖未变时复用；不代替真实 GUI、科研判断或最终包资格 |
| Gaussian 与工程闭环 | [2026-10-24 Gaussian SOP](../../../validation/agent/reports/2026-10-24/gaussian-sop/acceptance.md)：原批次实际运行和工程保存重开 Passed | 原批次源码 `43125d44`；至 Alpha 产品变化限于 worker 仓库命名空间，已由发布安装补验。输入、相关功能和工程身份仍须对照 |
| 原生 IRC 与 Mayer | [2026-10-24 IRC](../../../validation/agent/reports/2026-10-24/native-irc-current/acceptance.md)：53 帧、TS 27、Mayer 与代表帧显示、冷重开 Passed | 保留原输入和候选身份；不推导其他 IRC 文件或科研结论正确 |
| 公开投影与 AICD 案例、许可 | [公开专题记录](../../../validation/agent/acceptance/tutorial-public-extras.json)、本批许可复核（仅本机：`docs/research/engineering/windows-preview-license-review-20261026.md`）、上述发布记录 | 同一数据和实现可复用技术、来源及许可检查；模型近似与结果适用性需要科研确认 |
| 早期 C01–C13 / N01–N18 | [任务 04](04-agent-replay.md)、[技术覆盖](../../../validation/agent/COVERAGE.md) | 保留历史覆盖定位；只复用未受变更影响且输入可追溯的部分，不将整张旧矩阵改签为新候选 |
| 网站与教程构建 | [当前 Pages CI](https://github.com/psiQAQ/QCBlender/actions/runs/40443226057)：构建和静态链接等检查 Passed | 可复用当前教程构建结果；不等于读者按教程操作通过，也不等于未来正式版网站已部署 |

### 需要 Agent 补验或完成的工作

2026-10-27 已按后续授权完成证据适用性核对及代表性轨道外部对照，见[本轮记录](../../../validation/agent/reports/2026-10-27/stable-evidence/README.md)。复用有效结果；补做同一 Cube 的 VESTA 3.90.9a 与隔离安装确切 Alpha 包的两个正交方向对照，没有改变日常安装。

| 编号 | 工作与完成条件 | 当前状态 / 时机 |
| --- | --- | --- |
| A1 | 将本轮所用输入与现有源码、工程和操作记录对应；列出真正缺证据的行为并做最小补验。历史本机案例与当前公开案例分别核对 | Passed（身份与证据核对）：当前输入和工程资源摘要一致；12 个已退役旧日志不复用，采用保留截图及较新批次记录；详见本轮记录 |
| A2 | 用相同输入、单位、等值面、相位/色标及观察方向，准备 VMD/VESTA 外部视觉对照，记录偏差和方法限制，交使用者判断 | Passed：CH4 Alpha MO8，±0.05，VESTA 与确切 Alpha 包在 +Z/+Y 两方向的实际显示及 Agent 观察已记录；未见主要瓣缺失、镜像或相位交换。仅覆盖该代表性轨道，U10 独立科研接受仍 Not Run |
| A3 | 对最新教程中缺乏有效操作证据的关键步骤做定向 GUI 补验：筛选边界、探针状态、属性固定、标注复用、节点 Make Local，以及 CSV 字段含义 | Passed（复用判定）：六类行为已有对应证据，当前相关实现和输入未变，无需重复 GUI；保留各记录原有范围限制 |
| A4 | 按[正式版流程](../../../docs/agents/stable-release.md)实现正式通道、版本和发布字段，同步网站与安装入口，保留默认 dry-run、候选门禁及审批保护 | Not Run；依 [任务 03](03-release-mechanism.md)在本任务全部通过后领取，本轮不实施 |
| A5 | 生成确切正式 RC 后完成所需 Windows 资格检查、ZIP 摘要、成员和许可复核；真实安装、重启及关键工程闭环，源码变化部分定向回归 | Not Run；最终 RC 尚未生成，不能用 Alpha 包报告替代 |
| A6 | 获得正式公开授权后发布确切资产，核对远端下载摘要、安装索引、网站入口和实际安装 | Not Run；原 Alpha 公开授权不等于正式版授权 |

### 必须由使用者实际操作或确认的工作

推荐按表顺序执行：先主线，再专题。表中是完成范围，不要求填写结果表、摘要或技术审计。反馈“所用包、已完成哪些部分、看到的问题”即可；有问题时附对应截图，Agent 负责记录状态、复现和修复。下列条目当前均为 **Not Run**。

| 编号 | 实际操作 / 判断 | 可观察的完成条件 |
| --- | --- | --- |
| U1 | 按 [SOP](../../../validation/human/SOP.md)安装推荐包并检查运行时 | 在实际使用环境中启用成功、七个模块状态正常；确认没有继续使用旧日常候选 |
| U2 | 完成 P01 入门主线：导入、轨道正负相位、参数调整、出图/摘要、保存退出重开 | 能找到操作入口，图像和摘要可用，重开后数据与显示仍可操作，原输入保留 |
| U3 | [分子与 XYZ](../../../validation/human/topics/01-molecule-xyz.md)、[公开节点](../../../validation/human/topics/09-nodes.md) | 选择、标注、多层/多帧操作符合预期；按教程将需要编辑的节点本地化，修改和保存重开有效 |
| U4 | [Cube](../../../validation/human/topics/02-cube.md)、[密度与 ESP](../../../validation/human/topics/03-density-esp.md)、[空间工具](../../../validation/human/topics/04-spatial-tools.md) | 等值面、着色、取样和导出能完成；能区分探针状态与场景标注，并理解导出字段与单位 |
| U5 | [IGMH/IRI](../../../validation/human/topics/05-igmh-iri.md)、[ESP/AIM](../../../validation/human/topics/06-esp-aim.md) | 外部结果导入、范围筛选、选择高亮和 CSV 导出符合教程；显示对象与所选数据一致 |
| U6 | [IRC/Mayer](../../../validation/human/topics/07-irc-mayer.md) | 在原生 53 帧案例中切换代表帧 1/27/53、定位 TS 27，逐键 Mayer 显示随构型变化，保存重开可继续浏览 |
| U7 | [ETS-NOCV](../../../validation/human/topics/08-ets-nocv.md) | 能切换配对和读取对应结果；理解所用方法与近似能量的限制，不将不同方法输出等同 |
| U8 | [Gaussian log](../../../validation/human/topics/12-gaussian-log.md)及适用的本机限定案例 | 任务选择、优化轨迹、振动和 NBO 等所需数据能操作；公开输入与本机输入分别确认完成范围，私有材料不公开 |
| U9 | [表面投影](../../../validation/human/topics/10-surface-projection.md)、[AICD](../../../validation/human/topics/11-aicd.md) | 投影范围、有效点、坐标/单位和电流显示可解释；能辨认样本与模型限制，而非仅确认画面出现 |
| U10 | 审看 A2 的外部同参数对照，并判断这些结果是否满足预定科研用途 | 对相位、色标、几何位置、趋势及方法限制给出实际反馈；发现差异后先解释或修复，再确认接受 |
| U11 | 最终正式 RC 生成后，再确认确切包的安装及关键主线 | Agent 根据与本轮基线的差异提出受影响范围；不能仅改版本号就把本轮人工结论移给新包 |
| U12 | 在全部必需项通过后明确批准正式公开；若继续原规格的 Blender Extensions 上架，处理账户、首次上传及平台要求 | 正式公开授权与科研接受分别确认；Extensions 审核是否通过以平台实际结果为准 |

### 完成判定

本任务 02 的功能操作和科研接受全部完成、相关缺陷修复复验后，才可标记 resolved 并启动任务 03。随后完成正式通道与 RC 的包级检查、U11 和正式公开批准；最终必需项不能遗留 Failed / Not Run。U11/U12 是后续发布检查，不要求在尚无正式 RC 时先完成，从而避免与任务 03 的依赖形成循环。

若本轮使用 Alpha 通过了人工操作，保留该包身份及反馈；最终 RC 只继承经差异核对可复用的结论。新增平台或未纳入本次支持范围的方法另行定范围，不临时扩大首个 Windows 正式版门槛。

## Comments

2026-10-27 VESTA 补验：使用者提供现有软件路径后完成 A2 的代表性轨道对照；最终后台运行 PID 48432，参数、两侧图片、失败尝试和方法限制均保留。U1–U10 仍需使用者实际操作及反馈；U11–U12 待最终正式 RC 和发布审批。任务继续 pending。

2026-10-27 后续执行：A1/A3 已完成身份与适用性核对，复用有效结果；A2 实际生成固定 Cube 并验证数值回读，外部软件渲染待路径或安装授权。没有改变日常安装，没有新增 GUI 通过或独立人工结论；详见本轮记录。任务继续 pending，人工操作尚未开始。

2026-10-27：按使用者要求整理正式版验收清单，推荐已验证 Alpha ZIP 作为独立功能验收基线，分开证据复用、Agent 补验和使用者实际确认。核对当前包身份及产品源码差异；本轮未执行安装、外部视觉对照或独立人工验收，任务保持 pending。

2026-10-06：按使用者要求采用统一校验目录和简化人工教程，移除人工摘要核对、重复闭环及结果模板要求。旧 C/N 编号由 Agent 覆盖表定位，任务仍 pending；独立人工完成状态不变。

2026-09-26：使用者在简体中文 Blender 5.1.1 导入时遇到材质节点查找失败；已修复并生成新候选 ZIP。当前打开的 Blender 工程有未保存修改，未在该会话中覆盖已安装扩展；使用者保存工程并重启后应安装 SOP 中的新 ZIP，重做受影响案例。Agent 未代签。

2026-09-23：尚未开始独立人工操作；所有结果均为 `Not Run`，签署栏为空。

2026-09-27：任务 01 来源整理与任务 04 Agent 技术复跑完成，固定候选见 SOP。UI-01/UI-02/PORT-01/ESP-01 修复与复验 Passed。独立人工检查仍为 Not Run，签名留空。
