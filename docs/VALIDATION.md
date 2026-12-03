# 支持范围与验证入口

当前公开版本为 **0.1.5 Alpha Preview**，支持 Windows x64 上的 Blender 5.1.1。公开安装包来自候选运行 `46953197460`。从公开 ZIP 及官网 HTTPS 索引分别在全新配置中安装，两路都显示 0.1.5 已启用，七项诊断通过，171 个安装成员与 CI ZIP 一致。[公开发行](https://github.com/psiQAQ/QCBlender/releases/tag/v0.1.5) · [本版核验](../validation/agent/acceptance/releases/v0.1.5/gates.json) · [发布后复验](../validation/agent/acceptance/releases/v0.1.5/publication.json)

课程与跟做材料从 [validation](../validation/README.md) 进入。安装记录见 [current-install.json](../validation/agent/current-install.json)，保留的候选与工程见 [ARTIFACTS](ARTIFACTS.md)。

技术环境为 Windows x64、Blender 5.1.1、CPython 3.13.9、NumPy 2.3.4、OpenVDB 13。其他版本和平台没有由本页取得验证资格。技术流程见 [Agent 校验](../validation/agent/README.md)，独立使用者与科研接受另行记录。

## 本轮候选与已知限制

2026-11-07 的本地候选来自 `e262949`，加入振动/原子/IRC 双向联动、保持方向的相机排版及离散源步媒体导出。完整包、隔离安装、真实 GUI、定向测试、代表性渲染和新进程冷读 **Passed**；六部相关教程已更新，随后按用户要求以 ASR 与字幕核对替代人工试听，转写复核及两处旁白修订 **Passed**。身份及检查范围见[数据联动与相机验收](../validation/agent/acceptance/linked-analysis-camera.md)，候选与材料位置见 [ARTIFACTS](ARTIFACTS.md)。物理 Shift+点击、视频连续观看及独立科研验收仍 **Not Run**；实际试听没有执行且不再作为本轮门禁。未合入 main、替换日常安装或发布。

### 2026-11-01 审阅改进候选（历史）

2026-11-01 的本地候选 **5**：`outputs/candidates/review-improvements-20261101/5/qcblender-0.1.0.zip`，构建源码 `76e244d1f9df16a34c31fbd60f20b7dd8f39007e`，SHA-256 `4d5a1b407e56111153ccf472ed99445d64e7180a09e377e26c05132e4b2f1c15`。完整构建、隔离安装、实际 GUI 和自包含媒体工程冷读 Passed；科学数组、着色/恢复、标签回滚与相机隔离回归复用对应候选的有效记录。后续两次修正只涉及对话框宽度和面板即时重绘，未把旧科学检查改写为新包重跑。详细范围和原始证据见[本轮验收](../validation/agent/acceptance/review-improvements.md)。

实际 GUI 已覆盖源 MO4 参数交接、FMO 编辑路径反馈、ALIE `1e-08`、完整标签选项、窄栏 Bader 信息、振动极值越框提示、优化关键帧、光谱峰棒与降序轴，并复验 ZERO/FREE 切换立即刷新。10 张教程截图、本地教程包和离线网站构建 Passed；视频仍在更新，以其当前清单为准。

Blender 保存重开仍有 `VFont → Node` 警告（**Failed／上游限制**）；已撤去无效的字体替换，实际图例输出与冷读通过不等于日志零警告。网站在线附件读取超时，离线构建不代替在线核验。独立人工、科研接受、发布、日常安装及浏览器中文搜索与交互均为 **Not Run**。公开 Alpha 入口保持原身份。

## 输入和科学边界

| 能力 | 当前实现与证据边界 |
| --- | --- |
| FCHK | IOData 适配；坐标/原子顺序、SP、球谐/笛卡尔、Alpha/Beta、占据、轨道能量、可用 SCF 密度和性质保留。FCHK 本身不证明计算收敛 |
| Log | cclib 性质 + 自有能量事件适配；G03/G09/G16 样本、Link1 job、正常/异常/截断状态分别处理。多构型 job 不自动把电荷/偶极/模式绑到最后构型 |
| XYZ | 标准有限三坐标 Å；单帧或同元素顺序多帧离散查看，并可按显示帧率播放原始帧，不插值、不表示物理时间；extxyz、PBC、额外列、dummy中心及截断显式拒绝 |
| 表面距离投影 | Multiwfn 未缩放 Å 三列结果、扫描声明/日志、生成朝向静态构型；独立二维网格及有效/未命中/未知三态。真实 vdW 数值参照、GUI、最终包及冷读见[验收](../validation/agent/acceptance/surface-projection.md)；不计算新表面，不自动证明任意来源同源，不支持动态参考 |
| ORCA OUT / HESS | 真实 OUT 证据覆盖 4.0.1.2、5.0.0、6.0.1、6.1.0；OUT/HESS 配对已验 4.0.1.2 和 6.1.0，另有旧 3.0.2 Raman 布局。配对核对原子顺序、质量、内部几何、频率与模式，允许共同平移并记录原点差；无明确单位不猜测。见 [ORCA 专题](../validation/human/topics/16-orca-results.md)及[现代 HESS 验收](../validation/agent/acceptance/orca-modern-hess.md)，不外推其他版本或 6.1.0 Raman |
| Cube | 单/多 MO、交错、非立方斜轴、坐标单位、损坏数据检查；普通标量保持未知，可显式声明内置量或外部物理量名称/单位，不做猜测或隐式换算 |
| 内置场 | 实值、非周期、全电子 HF/DFT；RHF/UHF/ROHF、UB3LYP 实例。MO、总/Alpha/Beta/自旋密度、核与电子密度 ESP |
| 基组 | SP、球谐/笛卡尔 d/f 和实际 nMO<nAO 回归；g 的 Python 基组不变量另行检查。h 及以上、ECP、幽灵中心、广义/复轨道显式拒绝 |
| 理论层次 | 已确认 SCF 轨道和密度一致才求值。方法白名单见 `evaluate.prepare`；白名单是入口边界，不代表每个泛函/版本组合都有独立参考 |
| 能量 | HF/DFT、MP2、CCSD(T)、DSDPBEP86、明确标记选态的 TD，保留参考/目标/校正/热力学和源位置；多步或冲突不自动取最后值 |
| 统一结果表与定量分析 | 原生记录、原子电荷、静态键级、Hirshfeld MO 组成、IGMH 积分/贡献、ESP 全表面/分区/分布/顶点及 Bader 盆，保留量名、方法、单位、缺值与源行；筛选快照导出完整匹配行。Bader 区分核盆、NNA 与未归属部分，总电子闭合和相邻网格单原子变化分别检查，不能由闭合自动宣称收敛 |
| 外部 ALIE / RDG | 完整成对 Cube、使用者声明及有效域掩码；ALIE 默认 ρ≥1e-8 electron/bohr³，RDG 默认 \|sign(λ₂)ρ\|<0.05 electron/bohr³ 并排除原生哨兵 100。不内置求解，不把完整顶点直方图冒充面积分布 |
| 冻结前线轨道反应性 | 有同源 FCHK、SCF 日志及身份凭据的闭壳层 canonical 模型；I≈−εH、A≈−εL、η=I−A、S=1/η。可用同源 Hirshfeld 组成构造局部指标；开壳层、分数占据、前线简并不任取单轨道。不是 ΔSCF；缺同方法参考不提供 NNu |
| IR / Raman 与静态 SVG | 原始峰、展宽曲线、轨道能级、IRC/Mayer 和剖面保留 CSV/metadata，静态 SVG 采用同一快照。Raman 活性与非共振 Stokes 相对强度分开；换算用未缩放频率，排除非正频率和不低于激光波数的模式，静态响应依据未知时不假定可换算 |
| 二维与三维联动 | 按 Dataset、计算段和源编号关联模式、原子及 IRC 步；重叠峰列出候选，原子多记录保留明细，不以排序后的行号或空间邻近猜测来源。浮层和瞬时高亮不进入渲染 |
| 文献核对单 | 依据实际解析/求值证据区分 verified、candidate、unmapped；BibTeX/RIS 仅含已核对条目，不由库已安装推断使用，也不证明文献完整性 |
| 显示与媒体 | 零点锚定或自由中心配色、外观预设、独立 vdW 壳、定位/固定和标签整理；刚体叠合只改显示，关键帧副本只含几何，不建立静态科学关联。相机排版纳入完整运动与可渲染辅助对象；振动和 IRC 媒体保留源场景，IRC 只输出连续真实源步，不插值、不赋予物理时间 |
| 未支持及受限范围 | B2PLYP 目标规则仍为候选；CASSCF、复合方法等不宣称完整解析。相关方法密度实时求值、WFN/WFX、ORCA 二进制波函数 `.gbw`、ORCA NEB/Molden 轨道求值、`.mwfn` 及周期体系不属于当前支持范围；外部 IRC FCHK 路径已通过 C10 真实结果技术验收 |

GBasis 来源固定在 `science-sources.lock.json`，当前 wheel 为 `0.1.0+qcblender.071969c.pure1`，只打包 Python 数值路径。SciPy 等随包 wheels 固定 SHA-256，NumPy/OpenVDB 使用 Blender 自带版本；运行时不调用外部 Python/pip。

## 外部结果与轨迹

源码提供 IGMH/IRI 配对 Cube、ESP 极值/面积、NBO/E(2)、AIM、IRC FCHK/Mayer、ETS-NOCV 表、NOCV pair Cube、表面距离投影与 AICD 张量的读取和显示；统一科学结果入口另读定量表、ALIE/RDG 和 FMO 凭据，运行时不执行这些外部分析算法。三类入口见[导入与导出分流](USER_GUIDE.md#import-export-routing)。输入角色、单位及关联限制见 外部分析导入（仅本机：`docs/EXTERNAL_ANALYSIS_IMPORT.md`）。

真实结果的历史技术证据见 [SOP Agent 复跑](../validation/agent/v1-acceptance/AGENT-REPLAY.md)、[来源清单](../validation/agent/v1-acceptance/SOURCES.md) 和 [源码借鉴验收](../validation/agent/acceptance/source-adoption.md)。这些历史批次的解析/身份检查不等于本轮逐项重跑全部外部结果渲染与 GUI。Gaussian 优化日志仅支持已识别任务类型；扫描、重启、QST2/QST3 和复合路径不纳入逐步浏览。外部 IRC 使用显式有序 FCHK 清单，不代表任意 IRC 日志均可解析。

## 科学依据与复现

现有独立参考测试保留 CH4 UHF/cc-pVDZ 的 27 点 MO 与 18 点 Gaussian Cubegen 密度/ESP 对照；最大绝对误差约为 4.85e-9、8.44e-7 electron/bohr³、4.61e-6 hartree/e。AO 重叠与电子数测试覆盖开闭壳层、球谐/笛卡尔及矩形 MO；这些结果只证明所测样本。

网格收敛与远场专项历史证据：LiH+ 半宽 8 bohr、步长 0.1 bohr 得 2.99994998 个电子，200 bohr 的 rΦ=0.99993221；原报告 `outputs/scientific-convergence.json`。本次未单独重跑该完整实验。当前原子样式性能基准（仅本机：`docs/research/engineering/upstream-20261011-atom-performance.md`）覆盖 32/128/512 原子的工程重复构型，记录创建/求值/提取和工作集；没有旧版本对照、视口 FPS 或更大体系的结论。

当前构建、输入校验、安装和同批工程冷重开步骤见 [DEVELOPMENT](DEVELOPMENT.md)。`qualify_package.py` 只核对报告及文件身份，不代替实际运行。四组真实案例的计算参数与复建入口见 复杂案例（仅本机：`docs/COMPLEX_EXAMPLES.md`）。

独立复做使用 [人工 SOP](../validation/human/SOP.md)。候选身份、数值比较和技术结果由 Agent 流程维护；使用者的实际操作与科研接受不能由自动测试代替。

## 历史候选结果

以下记录保留原候选身份。专题全文和机器索引见[验收索引](../validation/agent/acceptance/README.md)，原产物可用性以[ARTIFACTS](ARTIFACTS.md)为准。

### 2026-10-31 Ester 与现代 ORCA HESS

[Ester 能力采用](../validation/agent/acceptance/ester-adoption.md)保留源码 `279939b27f44e3ff768fe05ff859e6ad33e8fe98`、候选 10 及更早原生结果的实际身份，覆盖结果表、外部定量分析、FMO、光谱、引用、外观、动画媒体与来源恢复。其“现代 HESS Not Run”是当时状态；后续[ORCA 6.1.0 配对验收](../validation/agent/acceptance/orca-modern-hess.md)在源码 `6b4d734d3543e873dee487dfb41e771ed8ac98f3` 完成真实数据、完整候选、原生 Blender 和冷读。两者均不代表独立人工科研验收通过。

### 2026-10-23 主干维护批次

源码 `7dc0d11` 的历史技术验收见[主干维护验证](../validation/agent/acceptance/upstream-20261011.md)：181 基础、130 科学、真实节点身份、三种色带的有效域/图例/CSV、多 Cube、默认画面、隔离及日常安装与实际 GUI **Passed**；独立人工与科研接受 **Not Run**。该批安装结论不自动适用于上述新候选。标准标量/电荷材质支持 QC Default、Viridis、Cividis，源构型检查保留科学身份并排除 UI 派生原子计数；参考子模块更新不增加运行依赖。

### 历史 0.0.1 可靠性候选与证据

该历史候选固定产品源码为`a3ed8264aad860f25c922dd7c91efce3f6f078d3`，详见[可靠性技术验证](../validation/agent/acceptance/reliability-validation.md)及[机器索引](../validation/agent/acceptance/reliability-validation.json)。105科学测试、40相关单测、15项原生体积检查、15项IGMH/静态参考检查、六视觉场景及保全冷读Passed；真实界面声明导入、Undo/Redo、动态参考禁用、运行中ESP取消、损坏VDB拒绝和工程保存/原地与中文移动冷读Passed。GUI CSV在按Esc前已完成，运行中GUI取消Not Run；真实worker取消另有原生脚本证据。天然权限拒绝目标与独立使用者/科研签署Not Run。

流式摘要实验的科学身份与摘要一致；256³冷/热峰值分别下降约15.2/16.0 MiB、端到端中位耗时改善约1.7%/1.5%，未达到扩大优化门槛。前后候选与本轮最终候选分开绑定，详见实验报告。

历史P1的97项科学测试、当前构型关联与共享mesh记录继续由[P1验证](../validation/agent/acceptance/audit-p1-validation.md)保留原候选身份。

### 历史展示、XYZ与CSV批次

以下表格保持2026-10-02批次范围。固定源码为`9d3ff61d2e32c47357fe624cf93052bfed6dd041`；产品树、文件/候选/输入摘要、实际命令、42份本批通过报告及GUI身份见[展示精度、XYZ与CSV验证索引](../validation/agent/acceptance/display-xyz-export-validation.json)。后续文档和收尾提交不改变该候选身份。产物位置和重建入口见[ARTIFACTS](ARTIFACTS.md)。历史[公共教程资格](../validation/agent/acceptance/tutorial-final-qualification.json)与[清理验证](../validation/agent/acceptance/cleanup-validation.json)保留原批次身份。

| 检查 | 状态 | 本批实际范围 |
| --- | --- | --- |
| 科学回归及相关单测 | Passed | 82科学测试，无失败/错误/跳过；21项复制/布局/输入/清理单测；集中输入摘要与新XYZ严格边界 |
| 展示精度与公共资产 | Passed | 新原子外层Quality3、新切片201/轴；源坐标/编号不变，九公共资产实现、签名/接口和资产默认值保留；已有工程显示参数保留 |
| 标准XYZ | Passed | 单帧/同元素顺序三帧Å；离散切帧、逐帧身份/推断连接/距离与二面角/复制独立性；多帧不能借用第一帧关联科学记录 |
| 数据导出与二维清理 | Passed | IR、优化/收敛、IRC、Mayer、剖面、paired、ESP面积；真实worker完整/筛选、逐值、单位/掩码/来源、取消无遗留、唯一目录；539448有效体素完整导出 |
| 实际GUI操作 | Passed | XYZ导入/切帧、0.2Å密度、201切片、采样记录、值列/面积筛选、Mayer读取；目录修复后重新点击profile/IR/ESP筛选导出并MCP核对。e317→9d3ff61仅SKIP_SAVE一行，未变操作通过差异审阅复用，旧截图保留原候选 |
| 同候选安装与专项 | Passed | ZIP/安装副本/源码一致、11个锁定wheels；生命周期、原地/中文移动冷重开、缓存、公共资产、轮廓与图例专项 |
| 工程保全与旧谱图 | Passed | 可见工程12Dataset/249数组/1VDB，两新进程原地/中文移动冷读，帧2/Quality3/40401切片顶点与标注保留；旧谱图对象不删除且可导出三模式原数据 |
| 公开v2样本 | Passed | P06增加两份自有XYZ，科学文件/来源/许可与摘要核对；P03/P05原Cube字节不改，P02继续独立取得 |
| 用户复做、独立科研签署、发布 | Not Run | Agent不代签，不从技术通过推导科研接受；没有push或发布 |

历史操作截图及候选图注保存在[SOP 历史证据](../validation/agent/v1-acceptance/HISTORY.md)，人工操作使用[教程](../validation/human/SOP.md)，按就地引用补充截图并反馈问题。0.2Å网格和显示细分是展示设置，不是收敛证明；原始Cube保留其固定源网格。旧二维视口图仅在历史工程与证据中保留；当前新建结果支持 CSV 与静态科学 SVG，入口为“科学结果 → 导出科学 CSV / SVG”。归档与权限/占用对象的状态见ARTIFACTS收尾路由。
