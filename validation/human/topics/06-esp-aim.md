<a id="06-外部-esp-与-aim-分析"></a>
# 06. ESP 表面定量

[返回教程目录](../SOP.md#topics)

在一张标明密度阈值和 ESP 单位的表面图上定位势的极值，再用源面积分箱和区域表说明某段势值覆盖多少表面。比较两个构型时，沿用同一表面定义、势值单位和色标范围。每个构型使用自己的同源极值、面积和区域记录。

本页可直接接续[水二聚体 ESP 入门步骤 1–5](03-density-esp.md#step-01)，在同一工程中保留 **P03-atoms、P03-density、P03-esp**。开始时显示原子层和已按 ESP 着色的密度表面，独立 ESP 表面保持隐藏。路径相对教程材料根目录。每次换对象后重新打开其对象属性。

## 目录

- [匹配密度等值面并导入 ESP 分析](#step-01)
- [浏览并高亮极值](#step-02)
- [筛选表面积](#step-03)
- [整体指标和区域](#step-07)
- [出图与重开](#figure-output)
- [附录：参数、原理与输入规范](#appendix)
- [AIM/Bader 对应步骤](#aim)

<a id="esp"></a>
## ESP 极值与面积

<a id="step-01"></a>
### 1. 匹配密度等值面并导入 ESP 分析

详细说明见[附录 A1：了解 ESP 表面分析、输入文件与单位](#appendix-step-01)。

1. 在 **QC 对象导航** 中选中 **P03-density**，打开对象属性。
2. 将 **几何表示 → 正值阈值** 设置为 `0.001`（与本例外部 ESP 分析采用的密度表面一致）。
3. 导航选中 **P03-esp**（保持该场表面隐藏）。
4. 点击 **N 侧栏 → 导入与导出 → 导入外部结果 → 空间场分析 → ESP 表面分析（ESP Surface Analysis）**。
5. 配置导入参数：
   - **极值点 PDB（Extrema PDB）**：`shared/data/public/gaussian-v2/P03/esp/surfanalysis.pdb`
   - **面积分布文本（Area distribution text）**：`shared/data/public/gaussian-v2/P03/esp/stdout.log`
   - **表面定义（Surface definition）**：`rho=0.001 electron/bohr^3`
   - **极值单位（Extrema value unit）**：`kcal/mol`
   - **分布中心值单位（Distribution center unit）**：`kcal/mol`
   - **面积单位（Area unit）**：`angstrom^2`
6. 确认导入，生成对象 **QC ESP maximum**、**QC ESP minimum** 与 **QC ESP area data**。截图保存至 `human/screenshots/P03-esp-analysis-import.png`。

![ESP极值和面积输入、rho表面定义及各自单位](../screenshots/P03-esp-analysis-import.png)

<a id="step-02"></a>
### 2. 浏览 ESP 极值并高亮指定源点

详细说明见[附录 A2：区分源记录、匹配项与高亮标签](#appendix-step-02)。

1. 选中 **QC ESP minimum** 并打开对象属性，展开 **外部分析记录**。记录总数为 2，设置 `记录 = 1`，数值显示为 `-48.88 kcal/mol`。
2. 选中 **QC ESP maximum** 打开对象属性，记录总数为 3，设置 `记录 = 2`，对应源编号 2、数值 `57.88 kcal/mol`。
3. 展开 **外部结果浏览器**，设置 `匹配项（从1开始） = 2`，点击 **应用筛选（Apply Filter）**。视口中高亮该极值点并浮现标签。截图保存至 `human/screenshots/P03-esp-extrema.png`。

![ESP 最大值、最小值与所选源点标签](../screenshots/P03-esp-extrema.png)

<a id="step-03"></a>
### 3. 按 ESP 范围筛选表面积

详细说明见[附录 A3：了解面积区间、范围重叠与源百分比](#appendix-step-03)。

1. 选中 **QC ESP area data** 打开对象属性，确认总记录为 40 条、总表面积为 `74.6808 angstrom^2`。
2. 在 **外部结果浏览器** 中开启中心值上下限两端的开关，再设置过滤条件：
   - **面积分箱选择**：中心值在范围内（Center in range）
   - **中心（Center） [kcal/mol] 从 / 至**：`0 / 20`
3. 点击 **应用筛选**，界面回显筛选面积 `15.0671 angstrom^2`（占比 `20.1752%`）。截图保存至 `human/screenshots/P03-esp-area.png`。

![ESP 面积分布的源总面积和范围内面积](../screenshots/P03-esp-area.png)

4. 按[共同导出方法](../SOP.md#export)，选择 **数据=ESP_AREA、行=当前筛选**，保留 `esp_area.csv` 与 `metadata.json`；需要全表时改为 **行=全部**。完成后关闭中心值两端开关并应用筛选。

<a id="surface-bader"></a>
<a id="整体指标表面区域与-bader"></a>
<a id="surface-metrics"></a>
## 整体指标与表面区域

<a id="step-07"></a>
<a id="7-读取-esp-整体指标和原子片段区域"></a>
### 4. 读取 ESP 整体指标和原子/片段区域

详细说明见[附录 A4：ESP 全表面与区域统计](#appendix-step-07)。

1. 选中原始静态 **P03-atoms**，进入 **科学结果（Scientific Results） → 导入分析（Import analysis）**，选择 **ESP 整体表面指标（ESP whole-surface metrics）**。文件选 `shared/data/public/analysis-v1/esp/stdout.log`，表面定义填 `rho=0.001 electron/bohr^3`。
2. 在 **结果表（Result）** 查看整体指标，逐行读取其原单位；本例整体表面积为 `74.68083 angstrom^2`，不能把所有列都解释为 ESP 单位。
3. 再次导入同一日志，选择 **ESP 原子 / 片段区域（ESP atom / fragment regions）**，片段填 `1,2,3`，保留同一表面定义。查看 **ESP atom surface regions** 和 **ESP fragment surface region**；切回原子分区表，选择区域行并定位相应原子，勾选 **来源、参数与质量（Source, parameters and quality）**。截图展示原子分区而非整体指标表，保存至 `human/screenshots/P03-esp-summary-regions.png`。

![ESP 表面分区的原子或片段身份、面积及整分子百分比分母](../screenshots/P03-esp-summary-regions.png)

> 本例采用 Voronoi-like 最近核归属，以三角形重心决定所属原子，再按声明成员聚合片段。区域百分比的分母是整个分子表面积。

原子 1–3 的片段面积为 `40.36305 angstrom^2`。零面积子区域的均值等缺失量保持为空并附原因，不把原生日志中的 NaN 填成 0。需要分布图时，用 **ESP / ALIE 面积分布（ESP / ALIE area distribution）** 导入同一日志，设置 **物理量（Quantity） = ESP、数值单位（Value unit） = kcal/mol** 和相同表面定义；X 选源分箱中心，Y 选面积。完整/筛选表和 SVG 沿用[统一结果与 CSV/SVG](../SOP.md#scientific-results)。

<a id="figure-output"></a>
## 出图与重开

在[相机排版](../SOP.md#camera-layout)中纳入密度表面、需要展示的极值标签和带单位的色标。图注写明电子密度等值条件、ESP 单位和面积占比的分母。另存分箱或区域的 CSV、`metadata.json` 和分布 SVG。按[共同保存方法](../SOP.md#save)退出重开，核对极值源编号、表面阈值、颜色范围及区域表。

<a id="appendix"></a>
## 附录：参数、原理与输入规范

<a id="appendix-step-01"></a>
### A1. 了解 ESP 表面分析、输入文件与单位

> ESP 是静电势，描述单位正试探电荷在某位置的势能。ESP 极值是在指定表面上找到的最大值和最小值；本例外部分析使用电子密度为 0.001 electron/bohr^3 的等值面。

> 最大值、最小值对象用于定位外部分析给出的 ESP 极值点；**QC ESP area data** 是面积分布的记录对象，用于查看和筛选各势值区间的面积及占比。

> PDB 是保存点坐标等记录的文本格式；rho 表示电子密度。

- **极值点 PDB（Extrema PDB）**：提供极值点的位置与数值，用于在表面附近定位极值。
- **面积分布文本（Area distribution text）**：提供面积表，用于查看各 ESP 区间占据的表面积。
- **表面定义（Surface definition）**：记录外部分析所用表面，需与本例密度表面的阈值一致。
- **极值单位（Extrema value unit） / 分布中心值单位（Distribution center unit）**：分别声明极值与面积区间势值的单位。

> kcal/mol 表示千卡每摩尔，本例按外部分析的约定表达 ESP 数值；angstrom^2 是平方埃，用来表达表面积。导入时声明这些单位，不改变源表中的数值。

<a id="appendix-step-02"></a>
### A2. 区分源记录、匹配项与高亮标签

**外部分析记录（External Analysis Records）** 用于回查源数据，**外部结果浏览器（External Result Browser）** 用于筛选并高亮视口中的点。两个面板的编号各有用途：

- **记录（从1开始）（Record (1-based)）**：当前对象源记录表中的第几行，从 1 开始。改变它只浏览记录及属性。
- **匹配项（从1开始）（Match (1-based)）**：当前匹配列表中的第几个结果，从 1 开始；筛选条件改变后，匹配位置可能变化。设置后点击 **应用筛选（Apply Filter）**，更新视口中的高亮。

高亮点默认附带源编号及数值标签（Value Labels），方便将视口位置与源记录对应。

<a id="appendix-step-03"></a>
### A3. 了解面积区间、范围重叠与源百分比

> 面积区间（bin）按 ESP 值分组统计表面积。每个区间有中心势值，以及源表中记录的 Begin、End 边界。

**面积分箱选择（Area bin selection）** 决定怎样判断一个区间是否选入：

- **中心值在范围内（Center in range）**：中心势值在范围内就选入完整区间，适合按源表中心值分组比较。
- **记录区间与范围重叠（Recorded interval overlaps range）**：源区间的 Begin–End 与指定范围有重叠或边界接触，就选入完整区间，适合查找与某势值范围相关的源区间。仅在源表记录边界时可用，面积不会按重叠长度拆分。

范围两端的开关分别启用 **从（From）** 下限和 **至（To）** 上限；关闭一端表示该侧不限范围，边界值包含在内。

> 源百分比沿用原分析表；本例以原分析的总表面积为分母。筛选后只加总选中区间的面积和源百分比，便于查看它们占整个表面的比例。

#### 比较区间重叠模式

保持上下限开关开启和范围 0–20，改为 **区间与范围重叠** 并应用。本例还会选入 −5–0 与 20–25 kcal/mol 两个完整分箱，面积为 **22.9027 angstrom^2**、源百分比约 **30.6673%**；面积不会按重叠长度拆分。完成后恢复 **中心值在范围内**，关闭两端开关并应用，回到全表。

<a id="appendix-step-07"></a>
<a id="a7-esp-全表面与区域统计"></a>
### A4. ESP 全表面与区域统计

各指标有各自单位，表面积、均值、方差和原子百分比不能统一当作 ESP。最近核的类 Voronoi 分区按三角形重心归属原子，再聚合声明片段；百分比分母是整个分子表面积。零面积区域的均值等不可用量保持缺失，不用 0 替代。面积分布使用原生面积 bin，不能把顶点数当作面积。

## AIM 与 Bader 步骤入口

<a id="aim"></a>
<a id="aim-临界点与路径"></a>

- [AIM 临界点与路径](17-aim-bader.md#aim)

<a id="step-04"></a>
<a id="4-导入-aim-临界点和路径"></a>

- [4. 导入 AIM 临界点和路径](17-aim-bader.md#step-01)

<a id="step-05"></a>
<a id="5-查看并高亮分子间的-aim-临界点"></a>

- [5. 查看并高亮分子间的 AIM 临界点](17-aim-bader.md#step-02)

<a id="step-06"></a>
<a id="6-浏览-aim-路径记录并观察曲线"></a>

- [6. 浏览 AIM 路径记录并观察曲线](17-aim-bader.md#step-03)

<a id="step-08"></a>
<a id="8-导入-bader-盆积分并核对质量"></a>

- [8. 导入 Bader 盆积分并核对质量](17-aim-bader.md#step-04)

<a id="appendix-step-04"></a>
<a id="a4-了解-aim-临界点与路径输入"></a>

- [A4. 了解 AIM 临界点与路径输入](17-aim-bader.md#appendix-step-01)

<a id="appendix-step-05"></a>
<a id="a5-了解临界点密度与记录编号"></a>

- [A5. 了解临界点密度与记录编号](17-aim-bader.md#appendix-step-02)

<a id="appendix-step-06"></a>
<a id="a6-了解路径编号点数与曲线显示"></a>

- [A6. 了解路径编号、点数与曲线显示](17-aim-bader.md#appendix-step-03)

<a id="appendix-step-08"></a>
<a id="a8-bader-盆积分与双重收敛"></a>

- [A8. Bader 盆积分与双重收敛](17-aim-bader.md#appendix-step-04)
