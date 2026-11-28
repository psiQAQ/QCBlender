# 科学输入与稳定材料入口

当前全套预览由本机 `.local/tutorial-video/artwork-previews.html` 查看；工程、图表和实际验证统一见该目录 `_shared/records/artwork-previews.json`。14 项预览于 2026-11-28 获用户整体认可。A01 完整教程已进入成片审阅，播放及材料见专题 `00-SOP/A01.md`。A04、A06 试片等待用户观看 A01 后反馈。

本页补充 [课程覆盖映射](curriculum-map.json)，按既有目录定位输入及历史素材。当前作品组织由映射中的 `production` 定义：8个主作品和6个补充作品，表内19个标识不再代表需要制作19部视频。原例保留为可操作练习；后续正文依照最终认可的作品和真实操作定稿，不把旧例数值迁到新体系。

2026-11-16：执行顺序以[当前规格](spec.md#阶段与验收)为准：必需科学数据全部通过后制作全套预览，整体认可后才正式录制、配音和剪辑，最后从无字幕成片抽帧。本表中的“已有输入”不等于教材/视频已交付；实际进度由[02数据](issues/02-science.md)、[04作品](issues/04-capture.md)和[05媒体](issues/05-media.md)维护。本机限定数据与公开旧例入口分开，公开打包前另核来源和许可。

| 稳定材料入口 | 作品中的图件与核对要点 | 所需输入及既有证据 |
| --- | --- | --- |
| 00-SOP | 对硝基苯胺 HOMO/LUMO 同尺度双相位图。另存同源封面，冷重开核对轨道和阈值 | A01 已实录 Alpha 36/37、0.15 Å 网格、3.0 Å 边距、512 MiB 和 ±0.035 bohr^-3/2 蓝正红负双相位。已核对新进程重开的工程，并将无字幕成片中的操作插图加入 SOP。 |
| 01-molecule-xyz | 两构型结构、原子标签、关键距离及叠合图。注明拟合原子对、RMSD 和显示变换 | 两个优化构型及一致原子身份。需要实际原子对应、测量对和 RMSD；多帧 XYZ 继续使用旧例核对播放和恢复 |
| 02-cube | 正负等值面、同源几何与独立着色场 | 现有公开 Cube 已足以执行。若改用本次案例，给出同源 Cube、网格与量纲；按实际捕获的阈值和色标更新 |
| 03-density-esp | 复用P03的有效材料，支持A02/A03及ALIE/RDG补充作品 | 既有源数据和原生场可复用；pNA主线同源密度/ESP网格与定量表面已通过，见下方可用输入。是否采用旧镜头按最终作品和教程决定 |
| 06-esp-aim | ESP 定量表面图、极值与面积分箱/区域结果 | 新构型对应的同源密度、ESP、极值点和分箱/整体/区域表。明确表面阈值、单位、色标、原子片段身份与占比分母 |
| 17-aim-bader | AIM 临界点与路径图，另附 Bader 盆积分 CSV | 同构型临界点、路径和属性文件，原生盆与原子对应、电子积分、未归属记录及网格对照。正文只承诺表格、CSV 与结构对应 |
| 04-spatial-tools | 等值线切片、带端点的剖面图和取样表 | 已有 P03 密度/ESP 可操作。换例时给出同源几何场、色场、实际平面、探针坐标、剖面端点及有效点数 |
| 05-igmh-iri | 苯酚二聚体两取向的成对场与贡献图 | 两组独立优化/正频结构及各自inter/intra/total、着色场、IRI、片段原子编号和原生贡献表均已通过。第二取向与氢键取向不同，不把它命名为理想堆叠结构。对比采用相同等值条件、色域和明确分母，保留空间积分与原子对积分的身份 |
| 14-atomic-results | 对硝基苯胺同源多方法原子结果与轨道组成 | 已有同源Mulliken/Hirshfeld/ADCH电荷、Mayer/Wiberg/fuzzy键级和Hirshfeld前线组成，原生运行及导入检查通过。权威清单为本机 `validation/shared/data/local/tutorial-rewrite/p-nitroaniline/analysis/manifest.json`；作品阶段选择有解释价值的原子/键对，不重算有效结果 |
| 15-fmo-reactivity | 冻结前线轨道的全局表与局部颜色图 | 已有对硝基苯胺canonical MO 36/37、配对SCF、同源Hirshfeld组成及收据，7项全局和16行局部结果通过检查，使用上行同一权威清单。不得按有限差分Fukui命名 |
| 08-ets-nocv | NOCV 正负变形密度和对应通道表；NBO 独立显示 | 苯酚二聚体复合物与冻结片段配对输入、重建 KS 近似记录、原生通道/变形密度场。NBO 使用所选体系同一计算段和块，保留 E(2) 定义；pNA 频率段有 NBO 块，可在确认本章案例后采用。二聚体导入/NBO实际采集前须用包含main现有修复且经受影响验证的候选；单取向可满足的部分不等待第二取向 |
| 12-gaussian-log | pNA优化初末结构与源收敛记录并排 | 使用本次pNA优化日志，核对具体计算段、真实源步和收敛阈值。保留优化步独立身份；该视频不依赖DA的IRC完成 |
| 07-irc-mayer | endo 路径的端点/过渡态、能量及 Mayer 曲线 | 已通过目标TS唯一虚频、双向原生IRC、两端优化/正频及逐步FCHK/Mayer检查；42个离散源点，TS为第23步，190对原子键级完整导入。权威清单为本机 `validation/shared/data/local/tutorial-rewrite/da-endo-irc/manifest.json`；源步不等于时间，图注区分分离反应物与优化预反应复合物参考能量 |
| 11-aicd | 萘全电子与 π 电流响应并排 | B3LYP/6-31G(d)稳定构型及全电子/π CSGT均通过；π轨道为本次波函数27、31、32、33、34。两组各355150个同身份源点，轨道对应与插件实际导入通过；以各source.json绑定构型、单位和分量，不沿用旧苯编号 |
| 18-vibration | 对硝基苯胺源模式 30 的位移图与单显示周期 | 已核对第 2 计算段、42 个正频、1413.6158 cm^-1、IR 强度 533.2506 km/mol。三联图、封面、主线真实GUI输出与冷读已有证据；保留实际 0.35 Å 振幅及 48 帧／24 fps。水迁移先确定球键与箭头可见性，再补正/负极值输出确认、周期、自包含与冷读。当前成片缺口按04/05核对，不重跑未变化的pNA主线 |
| 13-spectra | 同范围 IR 与相对 Stokes Raman SVG，联动同一三维模式 | 已核对原生模式和参考 SVG/CSV。论文图、深底封面和可分享 SVG 通过绘图验证。正文保留两次 QC 导出步骤，说明双面板独立排版、归一化及迁移；实际 QC 导出、联动与重开证据见后续采集 |
| 16-orca-results | 现有原生 OUT/HESS 的模式、谱图与源号对照 | 现有版本样例，重录时使用真实配对和原生列。不需新 ORCA 计算 |
| 09-nodes | 实际节点连线、分支切换与求值几何 | 已有 XYZ 练习可执行。需要拍到拖动、连接实际建立以及视口变化，保存重开后复核 |
| 10-surface-projection | 固定朝向、扫描方向和有效性的几何深度图 | 已有 SD02 数据可操作。若换新构型，须提供同朝向静态结构、扫描声明、日志、真实深度图及有效性依据 |

原始操作和未编号的物理边界均可从覆盖映射查回。成图和重录时，按实际画面替换参考截图并更新分镜。旧样例数值只用于对应旧源，不迁入新体系。为每个新交付收齐当前科学工程和同名配套数据，以及必要 PNG、CSV/SVG、字幕和证据。

## 本次作品的可用输入

2026-11-16必需计算与后处理通过；下表路径均相对本机 `validation/shared/data/local/tutorial-rewrite/`。各目录manifest保存数值验收和来源身份，具体阶段状态只在02数据任务维护。公开旧例继续沿用上表入口，不替换其历史身份。

| 作品 | 当前可用材料 |
| --- | --- |
| A01/A02/A07：pNA轨道、原子结果、FMO与振动光谱 | `p-nitroaniline/canonical/p-nitroaniline-sp.fchk`及配对单点日志；`p-nitroaniline/analysis/`中原生结果和manifest；`p-nitroaniline/`中的同名日志/FCHK及IR/Raman CSV/SVG |
| A03：pNA ESP、切片及剖面 | `p-nitroaniline/esp/grids/{density,totesp}.cub`为同一网格；`p-nitroaniline/esp/surface/`中原生定量表面PDB、日志和收据，同级manifest给出阈值、单位与网格核对 |
| A04：苯酚两取向 | `phenol-dimer-{hbond,stacked}/`各含优化XYZ、FCHK、原生日志及稳定性manifest；对应`phenol-dimer-{hbond,stacked}-analysis/`中IGMH、IRI、ESP、AIM原生结果，片段为1–13与14–26 |
| A05：苯酚成键分析 | `phenol-dimer-hbond/output.log`中的指定NBO块；`phenol-dimer-hbond-analysis/nocv/`原生通道表和正负轨道／变形密度Cube；同级`aim/`临界点与路径及`bader/`分网格积分与manifest，保留各自定义和近似条件 |
| A06：DA原生路径 | `da-endo-irc/steps.csv`、`mayer.csv`、42份FCHK/Mayer表、`path.xyz`及两端优化记录；`manifest.json`绑定源方向、步号、能量、TS及端点 |
| A08：萘磁响应 | `naphthalene-aicd/{all,pi}/`各含`source.json`、`naphthalene.fchk`、`AICD.txt`、原生输入与日志；顶层manifest保存π归属、轨道对应及样点核对 |

现有O₂、ALIE/RDG、XYZ、节点、投影及ORCA补充输入仍由课程映射对应的旧公开样例入口定位，沿用其有效验收。作品预览未获认可、正式新教程和独立科研验收均未因此完成。
