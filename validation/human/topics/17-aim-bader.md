# 17. AIM 拓扑与 Bader 盆积分

[返回教程目录](../SOP.md#topics)

将密度临界点和路径画在静态结构上，再查对应体系的盆积分表。图中显示临界点的位置和源编号。配套表保留原生盆身份、核盆对应、电子数及质量信息。盆积分以表格和 CSV 表达，可按对应原子回查结构。

本页用[水二聚体 ESP 入门](03-density-esp.md#step-01)的静态 **P03-atoms**，可以另存该工程再开始。路径相对教程材料根目录。AIM 路径数据和 Bader 结果分别导入。

## 目录

- [导入临界点和路径](#step-01)
- [高亮分子间临界点](#step-02)
- [浏览路径记录](#step-03)
- [导入盆积分并核对质量](#step-04)
- [出图与重开](#figure-output)
- [附录：参数、原理与输入规范](#appendix)

<a id="aim"></a>
## AIM 临界点与路径

<a id="step-01"></a>
### 1. 导入 AIM 临界点和路径

详细说明见[附录 A1：了解 AIM 临界点与路径输入](#appendix-step-01)。

1. 隐藏 ESP 极值与密度表面，仅保持选中 **P03-atoms**。
2. 点击 **N 侧栏 → 导入与导出 → 导入外部结果 → 原子与键分析 → AIM 拓扑（AIM Topology）**。
3. 选择对应输入文件：
   - **临界点 PDB（CPs PDB）**：`shared/data/public/gaussian-v2/P03/aim/CPs.pdb`
   - **路径 PDB（Paths PDB）**：`shared/data/public/gaussian-v2/P03/aim/paths.pdb`
   - **临界点属性文本（可选）**：`shared/data/public/gaussian-v2/P03/aim/CPprop.txt`
4. 确认后生成对象 **QC AIM CP C**（6点）、**QC AIM CP N**（5点）及 **QC AIM bond paths**。截图保存至 `human/screenshots/P03-aim-import.png`。

![同源AIM临界点、路径和临界点属性三份输入](../screenshots/P03-aim-import.png)

<a id="step-02"></a>
### 2. 查看并高亮分子间的 AIM 临界点

详细说明见[附录 A2：了解临界点密度与记录编号](#appendix-step-02)。

1. 选中 **QC AIM CP N** 打开对象属性，在 **外部分析记录** 中将 `记录` 设为 `2`。
2. 确认显示源编号 8，坐标约 `(0.037, 0, 1.670) Å`，全电子密度约为 `0.02243675`。
3. 在 **外部结果浏览器** 中设 `匹配项 = 2` 并点击 **应用筛选**。两分子间对应的键临界点被高亮突出。截图保存至 `human/screenshots/P03-aim-point.png`。

![AIM 源点 8 的位置及电子密度属性](../screenshots/P03-aim-point.png)

<a id="step-03"></a>
### 3. 浏览 AIM 路径记录并观察曲线

详细说明见[附录 A3：了解路径编号、点数与曲线显示](#appendix-step-03)。

1. 选中 **QC AIM bond paths** 打开对象属性，在 **外部结果浏览器** 中确认共有 10 条拓扑路径记录。
2. 将 `路径（从1开始）` 切换至 `2`（包含 49 个采样点）。
3. 视口中观察平滑连接各原子的拓扑键径曲线。截图保存至 `human/screenshots/P03-aim-paths.png`。

![水二聚体的 AIM 路径及所选路径点数](../screenshots/P03-aim-paths.png)

<a id="bader"></a>
## Bader 盆积分

<a id="step-04"></a>
### 4. 导入 Bader 盆积分并核对质量

详细说明见[附录 A4：Bader 盆积分与双重收敛](#appendix-step-04)。

> Bader/QTAIM 盆积分是在电子密度梯度划分的空间盆内积分。本功能只导入外部盆结果，不在插件中内置盆求解器。核盆、非核吸引子（NNA）、未归属或盒外网格分别保留。

1. 保持原始静态 **P03-atoms** 活动，在 **导入分析（Import analysis）** 中选择 **Bader 盆积分（Bader basin integrals）**，输入 `shared/data/public/analysis-v1/bader-005/stdout.log`。
2. 在 **结果表（Result） → Bader basin electron integrals** 核对 **Source basin** 与 **Source atom** 两列，按 **Unnormalized electron integral [electron]** 排序或定位。盆编号不等于源原子编号，不能用行号替代原生核盆对应。
3. 勾选 **来源、参数与质量（Source, parameters and quality）**，查看总电子数、闭合残差及收敛信息；单份日志可能显示未提供收敛检查，不据此否定另行保留的独立实验。同时阅读[分析样例的科学解释与质量](../../shared/data/public/analysis-v1/README.md#科学解释与质量)，核对本例独立收敛证据。截图保存至 `human/screenshots/P03-bader-quality.png`。

![Bader 原始盆身份、核盆对应、未归一化电子积分与体积列](../screenshots/P03-bader-quality.png)

最终 `0.05 Bohr` 网格的总电子积分为 `20.00003892 e`，相对 20 e 的残差为 `0.00003892 e`。与 `0.075 Bohr` 对照时，最大原子电子积分变化为 `0.0009539283 e`，低于本例 `0.002 e` 门槛；粗网格仅总电子数闭合仍不足以说明原子积分收敛。本例有 6 个核盆、0 个 NNA、0 个未分配网格，不能据此删除其它输入中真实存在的 NNA 或未归属记录。

`Basin box volume` 是有限盒内盆体积，本例没有声称它已收敛；`Volume rho>0.001` 是另一种带密度阈值的体积。导入保留未归一化积分，不用日志随后给出的归一化原子电荷取代。单份导入日志不自动证明网格收敛；更换体系或网格时，另核对原始质量依据。

<a id="figure-output"></a>
## 出图与重开

用[相机排版](../SOP.md#camera-layout)检查所选临界点、源编号和接触路径均在画面内。图注注明密度来源。按[统一结果导出](../SOP.md#scientific-results)保存盆积分表与 `metadata.json`。按[共同保存方法](../SOP.md#save)退出重开，检查临界点/路径对象仍与静态结构匹配，并用盆表原生原子身份回查结构。

<a id="appendix"></a>
## 附录：参数、原理与输入规范

<a id="appendix-step-01"></a>
### A1. 了解 AIM 临界点与路径输入

> AIM（分子中的原子）拓扑分析从电子密度中找出临界点和路径。临界点（CP）处，电子密度向各方向的空间变化率均为零，用于描述密度分布的特征；本例文件中的 C/N 是类别编码，分别表示核临界点和键临界点。

> C/N 点对象用于在构型中定位临界点并查看其源属性；**QC AIM bond paths** 用于观察导入的路径及各路径的采样点记录。

- **临界点 PDB（CPs PDB）**：提供临界点坐标，用于在构型中定位点。
- **路径 PDB（Paths PDB）**：提供路径上的采样点，用于绘制曲线。
- **临界点属性文本（可选）（CP properties text (optional)）**：提供按源编号与点对应的临界点属性；optional 表示可不提供属性表，本例提供它以查看电子密度。

<a id="appendix-step-02"></a>
### A2. 了解临界点密度与记录编号

> Density of all electrons 是该点的总电子密度；属性值来自输入分析表，本例单位为 electron/bohr^3。

记录（Record）在 **QC AIM CP N** 的五条源记录中定位一行，匹配项（Match）在当前筛选结果中选取要高亮的点。源编号沿用原分析，不会随筛选重新编号。

<a id="appendix-step-03"></a>
### A3. 了解路径编号、点数与曲线显示

> 路径（Path）选择源路径中的第几条；points 是该路径包含的采样点数，用于了解导入曲线的离散记录。

**路径（从1开始）（Path (1-based)）** 用于浏览各条路径的来源和点数；视口中的路径显示仍由对象的可见性和几何控件管理。

<a id="appendix-step-04"></a>
### A4. Bader 盆积分与双重收敛

先核对盆的原生角色和核盆对应，再分别检查总电子闭合误差与相邻网格每原子积分的最大变化。闭合良好不保证单原子已收敛；本例门槛为总数残差 `0.001 e`、最大原子变化 `0.002 e`，只覆盖对应体系与电子积分。核盆、NNA、未归属和逸出盒边界部分保留独立记录。有限盒盆体积和密度阈值体积是不同量，本例不声称体积已收敛。单次导入若没有网格对照，质量区会明确没有提供收敛证据。
