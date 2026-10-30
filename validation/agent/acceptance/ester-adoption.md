# Ester 能力采用：本批验收（2026-10-31）

本记录汇总定向检查、原生运行、实际 GUI 与交付产物检查。验收对象为 Windows / Blender 5.1.1 的本地隔离候选 **10**，构建源码 `279939b27f44e3ff768fe05ff859e6ad33e8fe98`；ZIP 为 `qcblender-0.1.0.zip`，51,093,153 bytes，SHA-256 `2022c376dbdfbb28751a06897afa12125f0ea60eac401e9e85ff5a382e1d76b2`。这是未发布的本地候选，不代表日常配置已安装或正式版资格通过。

候选 10 的构建、隔离安装与实际冷重开为本次最终身份。科学结果/媒体的原生执行分别保留候选 6、4 身份；其后受影响的交互通过候选 7–10 GUI 复验，未将旧报告改写成候选 10 重新执行。各次源码、输入和环境身份以原收据为准，不累计重复运行的测试数。

## 产物与证据定位

- `P`：仓库相对路径 `outputs/projects/ester-adoption/`。当前主工程为 `P/gui-8/tutorial.blend` 与 `tutorial.qcdata/`，包括 P02、P03、P04、P06、ORCA06、ORCA04 六场景；最终候选 10 冷重开核对 27 个绑定对象。
- `E`：本批原始证据目录 `validation/agent/reports/2026-10-31/ester-adoption/evidence/`。原工作树 `.tmp/runs/<x>` 映射为 `E/<worktree>/runs/<x>`，原工作树 `validation/agent/reports/2026-10-31/<x>` 映射为 `E/<worktree>/reports/<x>`。下表沿用各工作树的原始证据标识；已存在于主仓库的同字节材料复用原位置，精确原路径与现存路径由同批 `preservation/copy-mapping.json` 查询。原始记录不改写。
- 最终 ZIP 的交付位置为 `outputs/candidates/ester-adoption/10/`。构建与安装身份见 `E/ester-adoption/runs/ester-candidate/10/{candidate,build,isolated-install}.json`。

## 功能与实际证据

| 功能 | 结论及实际检查 | 可核对证据（P/E 如上） |
| --- | --- | --- |
| 最终候选 | **Passed**：候选 10 完整构建、隔离安装；安装收据与上述 ZIP 摘要一致 | `E/ester-adoption/runs/ester-candidate/10/` |
| 自包含工程与来源恢复 | **Passed**：最终候选 10 新进程冷开，27 对象的数据数组和绑定与保存快照一致；P03 三个来源组检查通过 | `P/gui-8/{saved-snapshot,cold-candidate10}.json`；`P/gui-10/source-recovery.json`；`E/ester-adoption/runs/ester-gui/10/` |
| 公共结果表、证据与导出 | **Passed**：结构/工程定向 6 测；工作流定向 5 测；真实结果表及证据进入 `.qcdata` 并冷开。完整筛选快照、缺值/单位/源行身份的导出由定向测试覆盖 | `E/ester-adoption/runs/ester-contracts/3/checks-tests.json`；`E/ester-adoption/runs/ester-integration/4/integration-tests.json`；`P/results-6b/native-results-{create,cold}.json` |
| 原子属性、静态键级、MO 组成、IGMH、ESP 区域、Bader | **Passed**：真实 P03 FCHK 经本机 Multiwfn 生成原生输出；解析逐值/闭合检查 12 测；原生 Blender 工作流建立共 20 个结果表（含下列 FMO/分布表），实际 GUI 查看与表格截图 | `validation/shared/data/public/analysis-v1/{manifest.json,README.md}`；`E/ester-external/runs/ester-external/interop/checks-tests.json`；`P/results-6b/verified-tables.json`；`P/results-6b/native-results-create.json` |
| FMO 与引用核对清单 | **Passed**：同源 canonical/组成凭据核对、P03 全局和局部结果、P01 开壳层等拒绝路径；引用按真实使用证据分类，JSON/文本/BibTeX/RIS 由定向测试核对（14 测）。P03 FMO 表在真实 Blender/GUI 中可见 | `E/ester-reactivity/runs/ester-reactivity/check-source-identity/checks-tests.json`；`E/ester-adoption/runs/ester-integration/3/integration-tests.json`；`P/results-6b/native-results-create.json`；`P/gui-7/gui-captures.json` |
| ALIE/RDG 与零点配色 | **Passed**：完整成对网格、有效域、ALIE 正半边/RDG 负半边实际求值节点和图例核对；GUI 复核材质与可读色域。未以裁剪显示替代科学数组 | `P/results-6b/native-results-{create,cold}.json` 的 `color_nodes/color_sampling_diagnostics`；`P/gui-8/color-diagnostics.json`；正式 `P03-alie-fields/P03-rdg-fields/P03-zero-color-anchor` 截图 |
| 原子着色、vdW 壳、定位/固定与标签生命周期 | **Passed**：ADCH 六原子实际属性值；vdW 壳后继续标注；替换定位、固定、层复制/隐藏/删除清理；一次性 CAMERA 标签布局。VIEWPORT 一次布局经真实按钮/对话框操作 | `P/results-6b/native-results-create.json` 的 `atomic_operations`；`E/ester-adoption/runs/ester-gui/final8.py`；`validation/human/screenshots/P03-label-layout-once.png` |
| IR/Raman 与静态 SVG | **Passed**：光谱/原始 Raman/SVG 定向 21 测；P02 实际 GUI 参数输入并导出 peaks/curve CSV、metadata、SVG；SVG 经本地已有渲染工具预览检查 | 现存主仓库 `validation/agent/reports/2026-10-31/ester-adoption/spectra/{spectra-tests.json,summary.json}`；`P/gui-6/qc-results-653115b84184/`；`validation/human/renders/P02-raman-spectrum.svg` |
| ORCA OUT/HESS | **Passed（有证据范围）**：16 项解析测试、真实 ORCA06 模式/ORCA04 配对 GUI、最终主工程保存冷开；不是仅检查后缀或伪造表格 | 现存主仓库 `validation/agent/reports/2026-10-31/ester-adoption/orca/5/checks-tests.json`；正式 `ORCA06-native-modes/ORCA04-hess-pair` 截图；`P/gui-8/cold-candidate10.json` |
| 显示叠合、原始帧与动画/媒体 | **Passed**：候选 4 实际 XYZ 显示副本/叠合不改源数据、真实 IRC 1/27/53 步、PNG、8 帧振动 PNG 与 MP4、原设置恢复及新进程冷开；后续 GUI 另核对 XYZ 结束/循环/停止与导出对话框 | `P/animation-4/animation.json` 及实际媒体；`E/ester-adoption/runs/ester-animation-native/{4,4-cold}/`；`P/gui-6/xyz-end.json`；`P/gui-8/xyz-end.json`；正式 `P02-vibration-export/P06-xyz-playback/P04-display-keyframes` 截图 |
| 最终 GUI 与中文入口 | **Passed**：候选 9 FMO 路径对话框、候选 10 来源状态/完整文件名复验；相关 i18n 定向 19 测；17 张截图和 1 个 SVG 已逐文件映射并复核 | `E/ester-adoption/runs/ester-ui-final/4/checks-tests.json`；`E/ester-adoption/runs/ester-gui/{9,10}/`；`E/ester-adoption/runs/ester-gui/tutorial-images.json` |
| 法线/深度渐淡限定评估 | **Passed（实验执行与建议）**：候选 7 真实渲染、数值/图像复核。未证明场梯度法线有明确视觉收益；渐淡会改变定量颜色，不建议本轮采用为产品功能 | `P/effects-7/report.json` 与对照 PNG；`E/ester-appearance/runs/ester-effects/effects-review.md` |

图片路径以 `validation/human/screenshots/<上述名称>.png` 为准。`tutorial-images.json` 保留候选 6/7/8/9 的原始截图身份，后续候选的纯 UI 修复不自动把这些截图标为候选 10。

## 科学适用边界

- P03 来源为 RHF/6-31G(d)、六原子、20 电子，FCHK SHA-256 `7fbebe3926aad70d68b1c6f3c8bd4a718cd99e7c708191d6424d25485acbd527`。没有新运行 Gaussian/ORCA QM，没有新增/更新依赖。
- Bader 五档 0.20/0.15/0.10/0.075/0.05 Bohr 网格。末两档最大原子电子数变化 0.0009539283 e（门限 0.002 e），最终总数 20.00003892 e（闭合误差 0.00003892 e，门限 0.001 e）；**Passed** 只覆盖这些电子数条件。外盒盆体积未声称收敛；真实样例为六个核盆，NNA/未归属网格均为零，非零记录保留能力由解析测试覆盖。
- IGMH 原子对指标与 δg_inter 空间积分定义不同，不强行相等；各片段原子贡献与原子对分母按原始打印精度闭合。面积分布来自三角形面积 bin，完整顶点直方图不冒充面积分布。
- ALIE 默认密度有效域 ρ≥1e-8 electron/bohr³；RDG/NCI 默认 |sign(λ₂)ρ|<0.05 electron/bohr³ 且排除原生哨兵 100。角色由使用者声明，完整数组保留；不提供内置求解器。
- FMO 为有来源凭据的闭壳层 canonical 冻结前线轨道近似：I≈−εH、A≈−εL、η=I−A、S=1/η；局部 f−/f+ 来自同源 Hirshfeld HOMO/LUMO 组成。开壳层、分数占据或前线简并不给任取单轨道标量；缺同方法参考不提供 NNu。该模型不等同 ΔSCF。
- ORCA OUT 样例覆盖 4.0.1.2/5.0.0/6.0.1；配对 HESS 为 4.0.1.2，另有 3.0.2 原生 Raman 布局，现代 HESS **Not Run**。缺单位/响应身份不猜测，Raman 活性不能直接视作强度。
- 引用清单的 verified/candidate/unmapped 按真实来源/解析/求值证据区分；库已安装不等于已用于该 Dataset。候选引用和未映射项保留，不能将清单当作完整文献资格。

## 真实错误修复与历史失败

**Failed（历史，已修复并定向复验）**：受限注册上下文中的播放重置；媒体导出直接恢复非法 FFmpeg 枚举及 Blender 5.1 `media_type` 设置；ORCA 热化学能量缺 method；XYZ 使用不存在的 `Event.timer`、结束后界面未重绘；全局对象遍历触发跨 ViewLayer 结果标签 `hide_set` 异常；FMO 对话框按基础 Operator RNA 查询自有属性导致空对话框；来源恢复状态被长文件名挤出。相应后续证据见候选 4 原生媒体、ORCA 16 测、媒体 5 测、contour 红/绿 2 测、候选 9 FMO 和候选 10 来源 GUI。旧失败日志保留，不计为最终候选通过。

两项交互修复的定向收据：`E/ester-adoption/runs/ester-playback-redraw/1/checks-tests.json`；`E/ester-reactivity/runs/ester-contour-scope/{red,green}/checks-tests.json`。

**Failed（历史脚本/准备问题，不能称产品缺陷）**：results-6 未开启图例却要求图例采样，脚本明确开启后 6b create/cold 通过；effects-6 读取 Render Result 空像素，改读原生 PNG 后 effects-7 完成；GUI 早期错误显示辅助着色场、错用 operator 参数名、以短墙钟等待要求 XYZ 已结束、误写测试模块名。最终脚本、成功记录与原失败材料分别保留。ALIE 全网格色域使表面接近白色属于实际范围映射，不是科学数组损坏。Blender VFont→Node 依赖警告仍留在日志，最终可见图例与冷开未失败，不能写成“日志零警告”。

## 未运行与收尾状态

**Not Run**：独立人工科研验收、现代 ORCA HESS 资格、日常用户配置安装、远端 push/发布、新 QM、动态 GN 场梯度法线完整产品链路及效果的真实 GUI 视口一致性。MP4 已由 Blender 实际编码，并由已有 FFmpeg 完整解码；8 帧、320×240、H.264、1 秒，抽取第 0/3/7 帧复核模式位移。解码和预览记录见 `E/ester-adoption/runs/ester-delivery/media/`；独立人工全片播放未执行。Agent 的真实 GUI 操作与截图复核不替代独立人工科研签署。

## 教程与本地交付

**Passed**：网站路由、SVG 和来源说明定向 Node 7 项；教程工作区 Python 17 项；新增许可样例打包 Python 4 项。正式本地 prepare、Astro 构建及 built-site 校验实际通过：24 HTML 页、2,380 处内部链接/资源、112 个编号步骤、97 图、7 折叠块、92 附录小节，399 个许可允许的公开文件与摘要相符。网站使用已有依赖目录，`QCB_RELEASE_OFFLINE=1` 仅作本地检查；最初在线准备遭网络 EACCES，记录为环境限制，未据此改动发布逻辑。线上部署与搜索/视觉浏览器验收 Not Run。

**Passed**：完整本地教程包实际构建并逐成员读回核对，489 文件、67,125,490 字节，SHA-256 `2fae80d187330f79e7c15d3a9498bbcc08edbadebefa3aedf6fa1a2b4745b262`，源码 `8f31982d223c20a4f77887f06714ff7c955330f1`。包内包括原有 Gaussian/科学显示样例及 analysis-v1 66 文件、orca-v1 9 文件；许可、输入身份与原始输出摘要均通过。报告为 `E/ester-adoption/runs/ester-delivery/tutorial-bundle.json`。旧公开 ZIP 与下载入口不变。本地包不含扩展安装文件。

**Passed**：本批573份独有证据/交付文件已逐字节复制至主仓库，177份同字节材料复用现存位置；另保留盘点脚本与两份清单。当前候选10与完整教程ZIP均已保全。逐文件当前位置见 `validation/agent/reports/2026-10-31/ester-adoption/preservation/copy-mapping.json`；清理收据为同目录 `cleanup.json` / `removed.jsonl.gz`。已验证的教程打包暂存副本可由当前ZIP还原，不重复保留。

本地快进与归档收据集中在同批 `finish/`；八个任务分支对应 `archive/2026-10-31/{feat/ester-adoption,feat/ester-animation,feat/ester-appearance,feat/ester-external,feat/ester-orca,feat/ester-reactivity,docs/ester-sop,feat/ester-spectra}` 带注释标签。既有三份未提交研究文件按 `preservation/user-originals.json` 核对并保留。候选10的原始构建身份保持不变，后续仅文档/打包工具提交；137份产品Python文件与候选逐字节一致，`qcblender/` 与依赖锁相对构建源码无差异。源码对照记录见 `E/ester-adoption/runs/ester-delivery/candidate-source-match.json`。
