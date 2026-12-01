# QCBlender

[English](README.md) | 简体中文

QCBlender 让你能在 Blender 中直接加载并可视化量子化学计算结果。它支持由 HF/DFT 波函数即时生成分子轨道、电子密度和静电势空间网格；分子结构、等值面、材质以及分子振动均可通过 Blender 原生几何节点（Geometry Nodes）交互调节，完整保留物理量单位与数据溯源。

**QCBlender 0.1.4 Alpha Preview** 支持 Windows x64 与 Blender 5.1.1。发布包与校验状态详见 [GitHub Releases](https://github.com/psiQAQ/QCBlender/releases/tag/v0.1.4)。下表描述当前仓库及本地验证候选；后续新增功能不保证已包含在公开 Alpha ZIP 或教程包中，具体见[候选身份与验证范围](docs/VALIDATION.md)。

---

## 目录结构

```text
QCBlender/
├── qcblender/              # 插件源码核心包
│   ├── *.py                # 科学求值、文件解析与数据模型模块
│   └── blender/            # 操作符、界面、材质与几何节点集成
├── docs/                   # 用户与开发者文档
│   ├── agents/             # Agent 流程和项目规则
│   ├── adr/                # 关键架构决策记录
│   └── releases/           # 版本说明
├── validation/             # 用户教程、验证脚本与样例数据
│   ├── human/              # 人工实操 SOP、专题指南、截图与渲染图
│   ├── agent/              # 自动化验收脚本与执行证据
│   └── shared/data/        # 公开示例、本地测试与回归基准数据集
└── tools/                  # 开发辅助脚本与 CLI 流程工具
```

本机检出可能还包含 Git 忽略的研究、历史记录和接口契约，分别位于 `docs/research/`、`docs/archive/` 和 `docs/specs/`；新的公开检出不包含这些材料。

---

## 核心功能

| 功能分类 | 输入数据 | 输出与呈现效果 |
| --- | --- | --- |
| 分子轨道与电子密度 | 含完整基组/MO 的 Gaussian `.fchk/.fch`，或已有 `.cube/.cub` | 轨道正负相位、总/Alpha/Beta/自旋密度等值面与体积雾 |
| 静电势（ESP） | 支持的 FCHK，或密度/ESP Cube | 密度表面着色、固定色阶图例、切片、探针与沿线剖面 |
| 分子性质 | Gaussian `.log/.out`、含性质的 FCHK 或 ORCA `.out` | 已识别的能量、原子电荷与偶极，保留来源及构型关联 |
| 振动与光谱 | Gaussian `.log/.out`、ORCA `.out` 或 `.hess` | 简正模式及可用 IR／Raman 记录；OUT/HESS 配对核对并保留来源，不读取 FCHK 振动字段，见 [ORCA 专题](validation/human/topics/16-orca-results.md) |
| 几何轨迹 | Gaussian 优化日志、有序 IRC FCHK 或多帧 XYZ | 逐步浏览、收敛曲线；按显示帧率播放 XYZ 原始帧，不插值、不赋予物理时间 |
| 外部分析场景 | 配对 Cube、点/路径文件或原生结果表 | IGMH/IRI、ESP 极值/面积、NBO/E(2)、AIM、Mayer、ETS-NOCV、表面距离投影及 AICD 张量 |
| 科学结果表与定量分析 | 原生记录或外部分析输出 | 筛选、排序、分页、原始行检查；原子电荷、静态键级、Hirshfeld MO 组成、IGMH 贡献、ESP 分区/分布及 Bader 盆积分，见[原子结果专题](validation/human/topics/14-atomic-results.md) |
| ALIE 与 RDG/NCI | 外部计算的成对场 | 显式物理量角色、单位、密度有效域掩码与定量表面记录；不提供内置 ALIE/RDG 求解器 |
| 冻结前线轨道反应性（FMO） | 同源闭壳层 canonical FCHK、SCF 日志及身份记录 | 全局指标及可选 Hirshfeld 前线组成；属于冻结轨道近似，不等同 ΔSCF，见 [FMO 专题](validation/human/topics/15-fmo-reactivity.md) |
| 光谱与静态科学图 | 已有模式、结果表、路径能量或剖面 | IR/非共振 Raman 展宽、轨道能级、IRC/Mayer/剖面曲线，导出 CSV、metadata 与 SVG，见[光谱专题](validation/human/topics/13-spectra.md) |
| 二维与三维联动分析 | 有源身份的模式、原子结果或 IRC 步 | 可折叠视口图将峰、原子和路径选择关联到结果表与三维视图；图表及瞬时选择高亮不进入渲染 |
| 文献核对单 | 实际解析与求值的来源证据 | JSON/文字清单区分 verified/candidate/unmapped；BibTeX/RIS 仅输出已核对条目 |
| 外观与零点锚定配色 | 具有受支持材质的 QC 视图 | 外观预设、自由或零点锚定色域及旧映射升级；不改科学数组 |
| vdW 外壳与标签 | 原子视图及标注 | 独立半透明 vdW 外壳、结果驱动原子着色、定位/固定及按视角整理标签一次 |
| 显示叠合与关键帧副本 | 明确原子对应或优化/IRC/XYZ 原始帧 | 刚体显示叠合与 RMSD、仅含几何的副本；均不建立科学来源关联 |
| 相机排版与媒体 | QC 视图、相机和灯光；动画另需模式或 IRC 范围 | 独立 QC 相机纳入主体、标注与物理图例；导出 PNG、振动或 IRC PNG 序列及 MP4，结束后恢复源场景，见[相机排版](validation/human/SOP.md#camera-layout) |
| 工程来源恢复 | 自包含 `.blend` 与 `.qcdata/` | 按来源分组诊断证据及缓存、重新定位数据、重建显示缓存 |

> [!NOTE]
> 外部分析需要预先由相应专业量化软件完成，QCBlender 负责读取并呈现结果；插件内置计算模块不执行自洽场（SCF）能量迭代。

---

<!-- QCB_FORMATS:BEGIN -->
## 文件格式与科学数据

**加粗**表示在所述条件下已实现解析（文件数据）、计算（派生数据）或导出（输出协议）；普通字表示格式可承载但未支持或未核实的内容。加粗不代表全部处理阶段、所有生成器版本或独立科研验收均已通过。

审阅基线: [`658b68691568`](https://github.com/psiQAQ/QCBlender/commit/658b686915686c0c0a034dc1473e308190800b34) · 2026-11-06. 本次为源码审阅，不是新的 Blender／科学计算运行验收。可选字段取决于文件内容；固定本地提交和新增网站路由可能尚未发布。

| 格式／协议 | 原子结构／波函数 | 三维场数据 | 性质／构型序列 | 条件与限制 |
| --- | --- | --- | --- | --- |
| Gaussian FCHK<br>[`.fchk`](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/f_formchk.htm) / [`.fch`](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/f_formchk.htm) | **元素与原子坐标**; **基函数；轨道系数、占据数与轨道能量** | 计算派生: **分子轨道振幅 ψᵢ(r)**; **总电子密度、α/β 电子密度及自旋密度**; **静电势（核与电子贡献）** | **已存储的总能量、原子电荷与偶极矩**; 笛卡尔 Hessian／力常数与偶极导数 | 限 evaluate.prepare() 放行的实值、非周期、全电子 HF/DFT；文件可解析不代表计算已收敛。 |
| Gaussian 输出<br>[`.log`](https://cclib.github.io/data.html) / [`.out`](https://cclib.github.io/data.html) | **原子坐标与已识别的优化构型序列** | — | **区分方法的能量与收敛记录**; **原子电荷与偶极矩**; **简正模式位移、频率与 IR 强度**; **Raman 活性与退偏比**; 振子强度与跃迁性质 | Gaussian 计算段与 ORCA 文件头分别路由到各自读取器；原子性质要求明确构型关联，Raman 附加核对来源和模式身份。 |
| Gaussian Cube／标量网格变体<br>[`.cube`](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_cubegen.htm) / [`.cub`](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_cubegen.htm) | **原子坐标与仿射采样网格** | 直接存储: **已采样的轨道振幅（单／多轨道）**; **电子／自旋／α／β 密度网格**; **静电势网格**; 密度加梯度／张量专用组合布局 | — | 支持单／多交错标量数据集及带编号的轨道 Cube，保留完整仿射网格。普通标量须声明物理量和单位；声明不触发数值换算。 |
| 标准 XYZ<br>[`.xyz`](https://openbabel.org/docs/FileFormats/XYZ_cartesian_coordinates_format.html) | **元素与笛卡尔坐标** | — | **多帧构型** | 严格为元素／原子序数与三个有限 Å 坐标；多帧原子数及元素顺序须相同，仅离散切帧。不支持 extxyz、额外列、晶胞/PBC 或隐式能量。 |
| ORCA 文本输出<br>[`.out`](https://www.faccts.de/docs/orca/6.1/manual/contents/quickstartguide/running.html) / [`.log`](https://www.faccts.de/docs/orca/6.1/manual/contents/quickstartguide/running.html) | **最后明确的原子构型** | — | **已打印的能量、电荷、偶极与热化学记录**; **简正模式、频率与 IR 记录**; **Raman 活性与退偏比** | 读取选定 ORCA 计算段及其最后明确构型，不导入优化帧序列。已有 OUT 样例覆盖 4.0.1.2/5.0.0/6.0.1/6.1.0；其他版本标为未核实。不读取 MO／基组。 |
| ORCA 原生 HESS<br>[`.hess`](https://www.faccts.de/docs/orca/6.1/manual/contents/structurereactivity/frequencies.html) | **元素、坐标与原子质量** | — | **原生简正模式与频率**; **可选 IR 与 Raman 表** | 原生分节读取；配套 OUT 须显式选择，核对原子顺序、质量、允许整体平移的坐标、频率及模式。已有配对样例为 4.0.1.2/6.1.0；旧版 3.0.2 Raman 布局单独处理。 |

[完整中英文格式参考](https://notes.psiqaq.cn/QCBlender/formats/)

[专用分析结果导入协议](https://notes.psiqaq.cn/QCBlender/formats/#group-specialized) · [外部转换路径](https://notes.psiqaq.cn/QCBlender/formats/#group-conversion) · [结果导出](https://notes.psiqaq.cn/QCBlender/formats/#group-output) · [工程持久化](https://notes.psiqaq.cn/QCBlender/formats/#group-project)

### 候选格式：尚未实现

P1/P2/P3 是本次调研的建议优先级，不是已接受的里程碑或发布日期；所有候选导入器均尚未支持。

- P1: [Molden](https://notes.psiqaq.cn/QCBlender/formats/#molden), [ORCA JSON（orca_2json）](https://notes.psiqaq.cn/QCBlender/formats/#orca-json), [Multiwfn MWFN](https://notes.psiqaq.cn/QCBlender/formats/#mwfn)
- P2: [AIM WFX](https://notes.psiqaq.cn/QCBlender/formats/#wfx), [AIM WFN](https://notes.psiqaq.cn/QCBlender/formats/#wfn), [扩展 XYZ（libAtoms 变体）](https://notes.psiqaq.cn/QCBlender/formats/#extxyz), [APBS OpenDX 标量变体](https://notes.psiqaq.cn/QCBlender/formats/#apbs-dx), [VTK ImageData](https://notes.psiqaq.cn/QCBlender/formats/#vtk-vti)
- P3: [ORCA 二进制波函数](https://notes.psiqaq.cn/QCBlender/formats/#orca-gbw), [VASP CHGCAR／CHG](https://notes.psiqaq.cn/QCBlender/formats/#vasp-chgcar), [VASP LOCPOT](https://notes.psiqaq.cn/QCBlender/formats/#vasp-locpot), [VASP ELFCAR](https://notes.psiqaq.cn/QCBlender/formats/#vasp-elfcar)
<!-- QCB_FORMATS:END -->

## 兼容环境与安装方法

- **验证环境**：Windows x64、Blender 5.1.1（插件清单最低版本为 5.1.1，最高版本边界为 5.2.0）；其他版本和平台不在本次验证范围内。
- **计算适用范围**：非周期性、实数波函数、全电子 HF 与 DFT 体系。具体支持的基组与泛函见 [验证状态](docs/VALIDATION.md)。
- **运行依赖**：插件已内置必要的科学计算动态库与 Wheels，无需单独配置系统 Python 环境。

### 方式一：从 ZIP 安装（推荐）

1. 从 [GitHub Releases](https://github.com/psiQAQ/QCBlender/releases/tag/v0.1.4) 下载扩展包 `qcblender-0.1.4.zip`，并与同页的 `SHA256SUMS.txt` 核对校验和（切勿直接安装 GitHub 源码归档 ZIP）。
2. 打开 Blender，点击 **编辑（Edit） → 偏好设置（Preferences） → 获取扩展（Get Extensions） → 右上角菜单 → 从磁盘安装（Install from Disk）**，选中下载的 ZIP 文件。
3. 在偏好设置左侧切换至 **插件（Add-ons）**，搜索 **QCBlender** 并勾选启用。展开插件面板，点击 **检查科学运行环境（Check Scientific Runtime）**。各模块均通过后即可开始使用。

### 方式二：配置远程扩展仓库安装

1. 打开 **编辑（Edit） → 偏好设置（Preferences） → 系统（System） → 网络（Network）**，勾选 **允许在线访问（Allow Online Access）**。
2. 进入 **获取扩展（Get Extensions） → 仓库（Repositories） → ＋ → 添加远程仓库（Add Remote Repository）**，填入仓库地址 `https://notes.psiqaq.cn/QCBlender/index.json` 并添加。
3. 同步扩展列表后搜索 **QCBlender** 安装并启用，随后按上述步骤执行 **检查科学运行环境**。

同一 Release 页面还提供配套教程包 `qcblender-tutorial-0.1.4.zip`，内含 18 集视频、图文步骤和参考输入文件。解压时保留原始目录层级，在解压目录打开 `index.html`，即可从 B01 开始跟做。

---

## 快速上手：生成第一张分子轨道图

以教程包中的 [P01 氧分子示例文件](validation/shared/data/public/gaussian-v2/P01/o2-uhf.fchk) 为例。该 FCHK 含完整基组和分子轨道；需要固定 Alpha MO9 的操作与预期结果时，按[轨道主流程](validation/human/SOP.md#orbital)进行。轨道表面的正负表示波函数相位。

1. **导入波函数**：在 3D 视图中按 `N` 呼出侧边栏，打开 **QCBlender → 导入与导出 → 导入 → 导入 Gaussian / Cube / XYZ / ORCA**，选中 FCHK 文件。
2. **打开对象设置**：选中视口中生成的原子对象，在 **当前 QC 对象** 面板点击 **打开对象属性**。
3. **计算轨道场**：在 **创建视图与工具 → 计算** 区域点击 **生成量子化学场**。等待独立科学预检通过后，在参数对话框中：
   - 物理量选择 **分子轨道（Molecular orbital）**，选择 **Alpha** 自旋通道。
   - 按 HOMO/LUMO 索引或填入源轨道编号选中目标轨道。
   - 确认计算网格（默认间距 0.2 Å、外扩边距 3 Å），点击 **确定（OK）** 开始计算。
4. **调整显示效果**：选中新生成的场对象并打开其属性，在 **几何表示** 中调节等值面阈值（Isovalue）与正负相位开关；在 Blender 原生 **材质属性** 面板中自定义表面颜色与透明度。
5. **保存工程**：在 N 侧栏 **工程与维护 → 保存与归档** 中点击 **保存自包含工程**。系统会生成 `.blend` 文件和同名的 `.qcdata/` 数据缓存目录。
6. **渲染出图**：布置好相机与场景灯光，按 `F12` 调用 Blender 原生渲染引擎出图。

<details>
<summary>查看网格与视图初始默认值</summary>

- 默认计算网格：点间距 **0.2 Å**，边界外扩 **3 Å**，单次内存预算 **512 MiB**。
- 原子视图默认细分等级 `Quality=3`；空间切片视图单轴点数为 **201**。
- 几何节点标准资产均采用工程预设默认参数。

</details>

<details>
<summary>导出计算数据与参数摘要</summary>

选中包含目标记录的 QC 对象，点击 **N 侧栏 → 导入与导出 → 导出 → 导出数据与参数摘要**。可选数据类型随对象已有记录变化：原始 IR、优化能量与收敛记录、IRC、Mayer 键级、采样线剖面、成对场体素及 ESP 面积均可导出为 UTF-8 CSV 和 `metadata.json`；**当前视图参数摘要**则生成 `view-summary.md` 与 `metadata.json`。筛选表格、光谱、静态 SVG 和文献清单使用 **科学结果 → 导出科学 CSV / SVG**；图像、振动与 IRC 媒体使用 **渲染属性 → 图像、振动与 IRC 输出**。见[导入导出分流](docs/USER_GUIDE.md#import-export-routing)及[共同导出步骤](validation/human/SOP.md#export)。

每次导出会自动在工程所在目录（未保存时为用户文档目录）生成独立文件夹，亦可在插件偏好设置中指定全局默认导出路径。

</details>

---

## 工程保存与注意事项

- **数据存放规范**：`.blend` 工程文件记录场景拓扑、材质节点与视口布局；同名 `.qcdata/` 目录存放计算网格二进制数组与溯源信息。迁移或归档时两者必须一同存放，切勿拆分或单独重命名。
- **文件格式要求**：高斯二进制 `.chk` 文件须预先用 Gaussian 自带的 `formchk` 工具转为文本 `.fchk`。普通 Cube 若量名或单位未知，导入后使用 **声明 Cube 物理量与单位**，依据生成条件填写；声明不转换数组数值。
- **功能边界**：当前版本不支持周期性晶体体系（PBC）、有效核心势（ECP）、复数波函数、ORCA 二进制波函数（`.gbw`）以及 Multiwfn `.mwfn` 格式。
- **科学呈现须知**：视口中的原子连线仅基于共价半径估算，不代表严谨的量子力学键级；振动动画用于直观查看振动方向，不会将静态波函数转变为含时演化。

标准 XYZ 使用元素符号或原子序数及 Å 单位有限坐标。同原子数、同元素顺序的多帧可离散切换，或通过 **对象属性 → XYZ 帧 → XYZ 原始帧播放** 按源帧顺序播放；播放不插值、不赋予物理时间，停止或保存时保留当前源帧。多帧 XYZ 不能作为静态科学来源关联，单帧关联按真实构型核对。

归档前保存最新工程；归档读取磁盘上的 `.blend` 及配套 `.qcdata/`。原始计算输出另行保留。受支持的结果表、ALIE/RDG 和 FMO 导入还会将证据文件保存在 `.qcdata/` 中；这不表示所有传统导入器都复制原件。科研出图应记录方法、基组、来源身份、物理量与单位、网格、等值和色标范围。[当前数据说明](validation/shared/data/public/NOTICE.md)区分自有公开样本和历史受限原件；候选检查与独立人工／科研验收分别记录，见[验证状态](docs/VALIDATION.md)。

---

## 开发者与文档导航

完整文档架构见 [文档索引](docs/README.md)：

| 分类 | 核心入口 |
| --- | --- |
| 编译构建与测试验证 | [开发指南](docs/DEVELOPMENT.md) 与 [验证状态一览](docs/VALIDATION.md) |
| 系统架构与规范契约 | [单扩展架构 ADR](docs/adr/0001-self-contained-extension.md)；架构设计和接口契约仅保存在本机 `docs/QCBLENDER_V1_DESIGN.md`、`docs/specs/` |
| 量化理论与研究依据 | [领域术语模型](CONTEXT.md)；本机研究索引为 `docs/research/README.md` |
| 教程指引与验证用例 | [人工实操 SOP](validation/human/SOP.md)、[公共数据集说明](validation/shared/data/README.md)、复杂案例参数复现（仅本机：`docs/COMPLEX_EXAMPLES.md`）、[Agent 自动化流水线](validation/agent/README.md) |
| 协作规则与避坑指南 | [Agent 协作规则](AGENTS.md)、[本地 Issue 规则](docs/agents/issue-tracker.md)、[开发常见问题排查](docs/DEVELOPMENT_PITFALLS.md) |
| 开源许可与更新历史 | [LICENSE](LICENSE)、[第三方软件与引用声明](THIRD_PARTY.md)、[版本变更记录](docs/CHANGELOG.md) |

Alpha 首次操作使用 [P01/MO9 主流程](validation/human/SOP.md)，在“导入与导出 → 导出 → 导出数据与参数摘要”选择“当前视图参数摘要”，保存中文 Markdown 与 JSON。发布研究保存在本机 `docs/research/engineering/github-release-workflow.md`。
