# 18. 简正模式与振动出图

[返回教程目录](../SOP.md#topics)

把对硝基苯胺源模式 30 的平衡构型和两个振动极值放在同一幅图中，再输出一个显示周期。按[光谱专题](13-spectra.md)可回查同一源模式的谱峰。

![对硝基苯胺源模式 30 的平衡构型与位移矢量、正向极值和负向极值](../renders/U13-pna-mode-paper.png)

图中由左至右是平衡构型及位移箭头、正向极值、负向极值。未缩放的谐振动频率为 1413.6158 cm⁻¹，IR 强度为 533.2506 km/mol，最大原子位移的显示尺度为 0.35 Å。[同源深底封面](../renders/U13-pna-mode-cover.png)使用同一模式和三个相位。

先完成[安装](../SOP.md#install)并[准备新工程](../SOP.md#new-scene)。路径均相对于教程材料根目录。使用仅含公开输入的材料包时，从[水分子频率段练习](#p02-practice)开始。每次换对象后重新打开其对象属性。

## 目录

- [导入频率计算段](#step-01)
- [选择并播放模式](#step-02)
- [查看位移矢量并导出 IR](#step-03)
- [设置一个显示周期并导出 PNG 序列或 MP4](#step-04)
- [出图与重开](#figure-output)
- [用另一份频率结果重做三联图](#migrate-frequency-input)
- [补充练习：水分子频率段](#p02-practice)
- [附录：参数、原理与输入规范](#appendix)

<a id="vibration"></a>
## 选择振动并导出 IR 数据

<a id="step-01"></a>
### 1. 导入频率计算段

1. 点击 **N 侧栏 → 导入与导出 → 导入 → 导入 Gaussian / ORCA / Cube / XYZ**，选择 `shared/data/public/tutorial-series-v1/p-nitroaniline/p-nitroaniline.log`。
2. 在 **选择 Gaussian 计算段（Choose Gaussian Calculation）** 中选第 **2** 段，核对包含 `Freq=Raman` 和 `Pop=NBO`，已正常结束。第 1 段对应优化。

   ![对硝基苯胺第 2 频率计算段及正常结束状态](../screenshots/U13-pna-job.jpg)

3. 确认导入，命名为 **pNA-frequency**。完成[原始 IR 导出](#step-03)后，在导出的 IR 表核对 **42 个正频模式、0 个虚频**。计算条件为气相、中性单重态、B3LYP-D3(BJ)/def2-SVP。详细说明见[附录 A1](#appendix-step-01)。

<a id="step-02"></a>
### 2. 选择振动模式并播放

播放振幅和速度是展示参数，不是实际振动幅度或物理频率；静态轨道与密度不会因此成为时变波函数。

详细说明见[附录 A2：区分源模式与显示振幅](#appendix-step-02)。

1. 选中 **pNA-frequency**，打开对象属性。
2. 展开 **科学记录与振动模式**，在列表中选择源模式 `30`。核对 **频率 `1413.6158 cm⁻¹`**、**IR 强度 `533.2506 km/mol`**。按位移箭头观察原子方向，需要给模式命名时先检查整组源位移。
3. 展开 **高级参数**，配置动画参数：
   - **播放振动（Animate）**：开启
   - **振动振幅（Å）**：`0.35`
   - **每秒周期数**：`1.0`

   ![源模式 30 的频率、IR 强度、振动振幅和预览速度](../screenshots/U13-pna-mode-settings.jpg)

4. 播放底部时间轴观察分子往复振动。若位移遮挡原子标签，调小显示振幅，再从相机预览确认。

<a id="step-03"></a>
### 3. 查看位移矢量并导出 IR

1. 停止播放，在 **几何表示** 中开启 **显示位移矢量（Show Displacement Vectors）**，直观观察各原子的振动矢量方向。
2. 进入数据导出面板，选择类型 `IR`，将原始频率与强度导出为 `ir.csv` 表格。

<a id="vibration-output"></a>
## 单周期与振动输出

<a id="step-04"></a>
### 4. 设置一个显示周期并导出 PNG 序列或 MP4

详细说明见[附录 A3：显示周期、取景与媒体恢复](#appendix-step-03)。

如果打开对象属性后看不到 **渲染属性**，先解除属性编辑器对对象的固定，再切到 **渲染属性**。也可选中振动对象，将鼠标移到 3D 视图，按 `F3` 搜索 **设置单个振动周期** 或 **导出三维图、振动或 IRC**。

1. 保持本页 **pNA-frequency** 活动并选中源模式 30，确认显示振幅仍为 `0.35 Å`。先按[主线出图](../SOP.md#render)设置场景相机与灯光，再按[相机排版](../SOP.md#camera-layout)选择完整振动周期，纳入可见位移箭头和标注。

   ![按渲染相机排版时选完整振动周期](../screenshots/U13-pna-cycle-camera.jpg)

2. 进入 **渲染属性 → 图像、振动与 IRC 输出（Image, Vibration and IRC Output）**，点击 **设置单个振动周期（Set One Vibration Cycle）**，设置 **单周期帧数（Frames in one cycle） = 48、显示帧率（Display frames per second） = 24**。时间轴应为第 1–48 帧，对应一个 2 秒显示周期，不重复第 49 帧的起始相位。
3. 点击 **导出三维图、振动或 IRC（Export 3D Image, Vibration or IRC）**，将 **输出（Output）** 设为 **振动 PNG 序列（Vibration PNG sequence）**，设置尺寸 `1920×1080`、**每振动周期帧数（Frames per vibration cycle） = 48、显示帧率（Display frames per second） = 24**，按需要设置 **透明背景（PNG）（Transparent background (PNG)）**、**包含可见 QC 标注（Include visible QC annotations）** 和 **图注（可选）（Caption (optional)）**。核对振动极值处的相机越框预检；**按完整运动范围和标注调整临时相机（Fit temporary camera to full motion and labels）** 默认关闭，只有需要时才开启，导出使用相机副本并在结束后恢复原相机。在 **新建输出文件夹（New output folder）** 选择尚不存在的目录，如 `work/human/tutorial-rewrite/p-nitroaniline-vibration/vibration-png/`。

   ![振动 PNG 序列的尺寸、周期、帧率和取景检查](../screenshots/U13-pna-cycle-png-dialog.jpg)

4. 导出后查看 48 张 `frame-…png` 和 `metadata.json`；确认场景原有输出路径、格式、fps、帧范围及振动控制已恢复至导出前。第 2 步本来就在准备时间轴，因此导出后恢复的是第 2 步设好的周期状态。
5. 需要视频时将输出改选 **振动 MP4（Vibration MP4）**，另选新目录 `work/human/tutorial-rewrite/p-nitroaniline-vibration/vibration-mp4/`，关闭透明背景后导出。MP4 使用 Blender 自带 H.264 编码，尺寸需为偶数；需要 alpha 时保留 PNG 序列。本轮不导出 GIF。

   ![振动 MP4 的尺寸、周期、帧率和取景检查](../screenshots/U13-pna-cycle-mp4-dialog.jpg)

> 周期帧数、显示帧率和显示振幅只控制画面，不把厘米倒数的科学频率换算成真实时间轴。虚频若用于往复位移演示，也不能因此当作稳定的物理振动。

导出不覆盖旧输出目录；失败后保留错误记录与已有部分文件，先按错误修正，再选择新的目录。对象已有动画或驱动器时，使用独立视图准备振动，避免覆盖现有动画控制。IR/Raman 原始峰、展宽与静态 SVG 见[专题 13](13-spectra.md)；[点击峰棒联动模式](13-spectra.md#step-04)使用同一源模式身份，浮层不进入三维成品。

<a id="figure-output"></a>
## 出图与重开

论文图、深底封面和振动动画在制作工程中分别使用三个场景。论文图和封面统一取向、显示比例和振幅；箭头画在平衡构型上，正负极值用于对照同一模式的两个位移方向。动画设置为 48 帧、24 fps，一个显示周期为 2 秒。**设置单个振动周期**会把前面的预览速度更新为每秒 0.5 个显示周期。

保存带频率来源的工程、原始 IR 表和动画输出的 `metadata.json`。按[共同保存方法](../SOP.md#save)退出重开，选择原来的源模式，复查频率、位移矢量、显示振幅和单周期帧范围。仓库本机制作工程为 `.local/tutorial-video/archive/legacy/18-vibration/projects/pna-mode-30/pna-mode-30.blend`，须与同名 `.qcdata/` 一起打开。本机工程用于查阅三个场景，教程材料包可按本节步骤自行重做。

<a id="migrate-frequency-input"></a>
## 用另一份频率结果重做三联图

- [导入新频率计算段](#step-01)，按新数据的源模式号、频率和位移选择模式。用[原始 IR 表](#step-03)或[光谱联动](13-spectra.md#step-04)核对目标峰。图注使用新计算条件、模式号、未缩放频率及对应强度。
- 停止时间轴并关闭 **播放振动**。保留统一的相机方向和显示比例，按结构尺寸选定一个显示振幅。将 **振动相位（Phase）** 设为 `0`，开启位移箭头，按[共同出图方法](../SOP.md#render)渲染平衡构型。再将相位分别设为约 `1.570796`、`-1.570796` 弧度，关闭箭头，各渲染一幅。排版时保留平衡、正向极值、负向极值的标签。
- 按[完整振动周期](#step-04)重新检查新结构及标注是否越框，再输出 48 帧、24 fps 的显示周期。将新图、源表和动画存入该案例自己的工程目录。

<a id="appendix"></a>
## 附录：参数、原理与输入规范

<a id="appendix-step-01"></a>
### A1. 理解谐振动频率与 IR 强度

> 振动模式是在对应构型附近的一组原子位移方向及频率。IR 强度描述该模式的红外吸收强度，频率和强度均来自源计算。

对硝基苯胺主线使用原始谐振动频率，不套用经验缩放因子。频率和位移用于解释计算光谱；若对照实验，需交代计算方法、谐振近似和测量条件。

<a id="appendix-step-02"></a>
### A2. 区分源模式与显示振幅

振动振幅、相位和每秒周期数只控制可视化位移与播放速度，不改变源频率、IR 强度或平衡构型。时间轴暂停后保留当前帧，继续播放可观察完整周期。

<a id="appendix-step-03"></a>
### A3. 显示周期、取景与媒体恢复

48 帧、24 fps 是一个 2 秒的显示周期，末帧不重复起始相位。它不把科学振动频率换算成可观看的真实时间。导出前预检振动极值处的原子包络；画框不足时先调整相机，或明确启用默认关闭的临时相机取景。临时相机由副本承担，结束或失败后恢复原场景相机和输出状态。PNG 可含 alpha；MP4 为 Blender 原生 H.264，像素尺寸需为偶数。导出失败保留现有部分文件，修正后使用新的输出目录。

<a id="p02-practice"></a>
### 补充练习：水分子频率段

另建工程后，按下面的公开样例练习。该水分子结果使用 RHF/STO-3G。

详细说明见[附录 A1：理解谐振动频率与 IR 强度](#appendix-step-01)。

1. 点击 **N 侧栏 → 导入与导出 → 导入 → 导入 Gaussian / ORCA / Cube / XYZ**，选择 `shared/data/public/gaussian-v2/P02/water_neutral_nbo_opt_freq.out`。
2. 在计算段弹窗中选择：
   - **计算段（Calculation）**：设为第 `2` 段（包含 Freq 和 Pop=NBO）
3. 水分子练习截图位于 `human/screenshots/P02-frequency-job-selection.png`。

![第2计算段的Freq和Pop=NBO任务、正常结束及可用电子能量](../screenshots/P02-frequency-job-selection.png)

4. 确认导入，生成原子对象并命名为 **P02-frequency**。

选 **P02-frequency** 的源模式 **3**（反对称伸缩），核对频率 `4391.0503 cm⁻¹` 和 IR 强度 `29.9720 km/mol`。开启播放，设振幅 `0.35 Å`、每秒周期数 `1.0`，观察底部时间轴。

![水分子源模式 3 的频率、IR 强度、振幅和播放设置](../screenshots/P02-vibration-mode.png)

按[单周期输出](#step-04)输出这个模式。水分子练习可用 `work/human/ester-adoption/P02/vibration-png/` 和 `work/human/ester-adoption/P02/vibration-mp4/`。输出 48 帧、24 fps 后复核 `metadata.json` 及场景恢复。

![水分子源模式 3 的单周期范围、PNG 序列与统一输出配置](../screenshots/P02-vibration-export.png)
