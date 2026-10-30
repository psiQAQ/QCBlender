# 14. 原子电荷、静态键级与轨道组成

[返回教程目录](../SOP.md#topics)

路径均相对教程材料根目录。先完成[安装](../SOP.md#install)，导入 `shared/data/public/gaussian-v2/P03/water-dimer.fchk`，将原子对象命名为 **P03-atoms**。本例为 RHF/6-31G(d) 水二聚体，6 个原子、20 个电子；原子 1–3 和 4–6 分别是两个水分子。

> 原子电荷是按指定电子分配方法得到的部分电荷。静态键级属于固定构型和指定方法；它与显示用的距离连线、沿 IRC 的逐步 Mayer 记录分别保留。

本页使用已生成的原生 Multiwfn 结果，不需要运行 Multiwfn。完整输入与归一化说明见[分析样例说明](../../shared/data/public/analysis-v1/README.md)。导入时选 **P03-atoms** 原始静态对象，不选轨迹当前帧或关键帧显示副本。

## 1. 比较三种原子电荷

1. 保持 **P03-atoms** 活动，在 **N 侧栏 → 科学结果（Scientific Results）** 点击 **导入分析（Import analysis）**。
2. 选择 **Analysis = Atomic charge**，依次使用下表的文件与 **Method**。每次完成导入后再进行下一次；文件夹名称不能代替方法声明。

| Native output / geometry Cube | Method |
| --- | --- |
| `shared/data/public/analysis-v1/mulliken/stdout.log` | Mulliken |
| `shared/data/public/analysis-v1/hirshfeld/stdout.log` | Hirshfeld |
| `shared/data/public/analysis-v1/adch/stdout.log` | ADCH |

3. 在 **结果表（Result）** 中选择 **ADCH atomic charge**。按[统一结果与 CSV/SVG](../SOP.md#scientific-results)将 **排序列（Sort by）** 和 **数值筛选 / 着色列（Numeric column / color）** 都设为 **Charge [e]**；点选一行，再用 **定位（Locate）** 或 **固定显示（Pin）** 找到对应原子。
4. 点击 **原子着色（Color atoms）**，按当前电荷数值为原子着色；点击 **元素配色（Element colors）** 恢复元素颜色。截图保存至 `human/screenshots/P03-atomic-results.png`。

![P03 的 ADCH 原子电荷表、源原子定位与按值着色](../screenshots/P03-atomic-results.png)

着色只使用当前筛选中一原子一数值的记录；没有匹配值的原子以中性色显示。图形节点可用 `qc_result_value` 与 `qc_result_valid` 分别读取值和有效标志，不能把未匹配原子的存储占位值当作真实电荷。筛选和排序不改源电荷，导出保留原方法与单位。

## 2. 导入静态多方法键级

1. 再次选择 **导入分析（Import analysis） → Static bond order**，按下表导入三份原生矩阵。

| Native output / geometry Cube | Method |
| --- | --- |
| `shared/data/public/analysis-v1/mayer/bndmat.txt` | Mayer |
| `shared/data/public/analysis-v1/wiberg/bndmat.txt` | Wiberg-Lowdin |
| `shared/data/public/analysis-v1/fuzzy/bndmat.txt` | Fuzzy |

2. 在 **结果表（Result）** 选择相应的 `… static bond orders` 表，按 **Bond order** 排序，选择 O1–H2 等原子对并点击 **定位（Locate）**。
3. 按主线的统一导出方法保留完整表，再按需要导出筛选快照。

每份表有 15 个不重复的非对角原子对。小值和负值保留；矩阵对角线是另一类原生记录，不作为原子对键级。这里的 Wiberg 使用 Löwdin 正交基，不称 NAO Wiberg。不要把这些固定构型的表当作[专题 07 的 IRC-Mayer 路径](07-irc-mayer.md)。

## 3. 查看 Hirshfeld 轨道组成

> 轨道组成把指定自旋、指定源编号的分子轨道按方法分解到原子或片段；百分比不是原子电荷，也不是电子数。

1. 选中 **P03-atoms**，进入 **导入分析（Import analysis） → Hirshfeld 轨道组成（Hirshfeld MO composition）**。
2. 将 **原生输出 / 几何 Cube（Native output / geometry Cube）** 设为 `shared/data/public/analysis-v1/mo/stdout.log`；将 **片段原子编号（从 1 开始；片段间用 ; 分隔）（Fragments (1-based; separate with ;)）** 设为 `1,2,3;4,5,6`。
3. 完成导入后选择 **Hirshfeld 轨道组成（Hirshfeld MO composition）** 表。将数值筛选列设为 **MO number**，上下限都设为 `10`，只看 HOMO 10 的 6 条原子记录。核对自旋为 `restricted`、占据数为 `2`，O1 的原生贡献为 `88.743%`。
4. 点选 O1 行后用 **定位（Locate）** 联动原子位置；点击 **Orbital** 打开该源轨道的场生成参数。需要生成轨道时沿用主线的网格与[轨道出图流程](../SOP.md#orbital)。截图保存至 `human/screenshots/P03-mo-composition.png`。

![限制性 HOMO 10 的 Hirshfeld 原子组成、占据数与轨道选择](../screenshots/P03-mo-composition.png)

5. 将轨道筛选改为 `11`，查看 LUMO 11（占据数 `0`）；或切换 **Hirshfeld fragment MO composition** 表比较两个水片段。原子贡献图以 **Source atom** 为 X、**Native normalized contribution** 为 Y；片段图以 **Fragment** 为 X、**Contribution** 为 Y，选 **柱图（Bars）** 并启用 **X 为类别（X contains categories）**。

HOMO 10/LUMO 11 的归一化前积分分别为 `100.000055%`、`100.007137%`。导入保留原生归一化百分比和原始积分，不为凑满 100% 再归一化；打印舍入也可能使六行之和略偏离 100%。按原子着色前先限定到单一轨道，避免一个原子对应两条数值。

本页的二维图和完整筛选表统一按[统一结果与 CSV/SVG](../SOP.md#scientific-results)导出；保存与来源修复见[共同保存方法](../SOP.md#save)和[工程来源恢复](../SOP.md#source-recovery)。
