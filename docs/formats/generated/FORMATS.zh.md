# 文件格式与科学数据

**加粗**表示在所述条件下已实现解析（文件数据）、计算（派生数据）或导出（输出协议）；普通字表示格式可承载但未支持或未核实的内容。加粗不代表全部处理阶段、所有生成器版本或独立科研验收均已通过。

此处“导出”指列明的结果输出，不是回写原始输入格式。“未核实”不等于“不可能”。工程保存另列说明。

审阅基线: `658b686915686c0c0a034dc1473e308190800b34` · 2026-11-06. 本次为源码审阅，不是新的 Blender／科学计算运行验收。可选字段取决于文件内容；固定本地提交和新增网站路由可能尚未发布。

## 主导入格式

### Gaussian FCHK (gaussian-fchk)

[.fchk, .fch](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/f_formchk.htm) · `producer_defined`

限 evaluate.prepare() 放行的实值、非周期、全电子 HF/DFT；文件可解析不代表计算已收敛。

原格式回写: 在审阅的导入／导出路径中未实现

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| **元素与原子坐标** | 直接存储 | 已实现 | 已实现 | 不适用 | 有条件 | 未核实 |
| **基函数；轨道系数、占据数与轨道能量** | 直接存储 | 已实现 | 已实现 | 不适用 | 未核实 | 未核实 |
| **可用的 SCF 及其他一阶密度矩阵** | 直接存储 | 已实现 | 已实现 | 不适用 | 未核实 | 未核实 |
| **已存储的总能量、原子电荷与偶极矩** | 直接存储 | 已实现 | 已实现 | 不适用 | 有条件 | 有条件 |
| **分子轨道振幅 ψᵢ(r)** | 计算派生 | 不适用 | 不适用 | 有条件 | 有条件 | 未核实 |
| **总电子密度、α/β 电子密度及自旋密度** | 计算派生 | 不适用 | 不适用 | 有条件 | 有条件 | 未核实 |
| **静电势（核与电子贡献）** | 计算派生 | 不适用 | 不适用 | 有条件 | 有条件 | 未核实 |
| 笛卡尔 Hessian／力常数与偶极导数 | 直接存储 | 不支持 | 不支持 | 不适用 | 不支持 | 不支持 |
| 相关方法密度的空间场 | 计算派生 | 不适用 | 不适用 | 不支持 | 不支持 | 未核实 |
| **MO 能量、占据数与自旋标签** | 直接存储 | 有条件 | 有条件 | 不适用 | 有条件 | 有条件 |

**元素与原子坐标** — 条件: 仅在对应记录存在且有效时。 单位: `source bohr; normalized Å`. 格式参考: [fchk](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/f_formchk.htm). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

**基函数；轨道系数、占据数与轨道能量** — 条件: 仅在对应记录存在且有效时。 单位: `atomic units; basis conventions retained`. 格式参考: [fchk](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/f_formchk.htm). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py).

**可用的 SCF 及其他一阶密度矩阵** — 条件: 适配层保留可用矩阵；当前场求值仅使用通过资格检查的 SCF 矩阵。 单位: `producer/quantity dependent`. 格式参考: [fchk](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/f_formchk.htm). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py).

**已存储的总能量、原子电荷与偶极矩** — 条件: 仅在对应记录存在且有效时。 导出仅限已适配到科学结果表的记录，不回写源格式。 单位: `energy hartree; charge e; dipole e·bohr`. 格式参考: [fchk](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/f_formchk.htm). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md) · [result-tables](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/result_tables.py) · [result-workflow](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/result_workflow.py).

**分子轨道振幅 ψᵢ(r)** — 条件: 限 evaluate.prepare() 放行的实值、非周期、全电子 HF/DFT；文件可解析不代表计算已收敛。 单位: `bohr^(-3/2)`. 格式参考: [fchk](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/f_formchk.htm). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [evaluate](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/evaluate.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

**总电子密度、α/β 电子密度及自旋密度** — 条件: 限 evaluate.prepare() 放行的实值、非周期、全电子 HF/DFT；文件可解析不代表计算已收敛。 单位: `electron/bohr³`. 格式参考: [fchk](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/f_formchk.htm). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [evaluate](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/evaluate.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

**静电势（核与电子贡献）** — 条件: 限 evaluate.prepare() 放行的实值、非周期、全电子 HF/DFT；文件可解析不代表计算已收敛。 单位: `hartree/e`. 格式参考: [fchk](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/f_formchk.htm). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [evaluate](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/evaluate.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

笛卡尔 Hessian／力常数与偶极导数 — 条件: FCHK 可含这些记录，但 read_fchk() 未转入数据模型；不得宣称已支持 FCHK 振动播放。 单位: `producer/quantity dependent`. 格式参考: [fchk](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/f_formchk.htm). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py).

相关方法密度的空间场 — 条件: 保存相关密度矩阵不等于已支持相应场求值。 单位: `producer/quantity dependent`. 格式参考: [fchk](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/f_formchk.htm). QCBlender 证据: [evaluate](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/evaluate.py).

**MO 能量、占据数与自旋标签** — 条件: 科学结果表导出轨道标量记录，不导出基函数或 MO 系数矩阵。 单位: `hartree; electron; spin channel`. 格式参考: [qcb-readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [result-tables](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/result_tables.py) · [result-workflow](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/result_workflow.py).

### Gaussian 输出 (gaussian-log)

[.log, .out](https://cclib.github.io/data.html) · `producer_output`

Gaussian 计算段与 ORCA 文件头分别路由到各自读取器；原子性质要求明确构型关联，Raman 附加核对来源和模式身份。

原格式回写: 在审阅的导入／导出路径中未实现

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| **原子坐标与已识别的优化构型序列** | 直接存储 | 已实现 | 已实现 | 不适用 | 有条件 | 未核实 |
| **区分方法的能量与收敛记录** | 直接存储 | 已实现 | 已实现 | 不适用 | 有条件 | 有条件 |
| **原子电荷与偶极矩** | 直接存储 | 已实现 | 已实现 | 不适用 | 有条件 | 有条件 |
| **简正模式位移、频率与 IR 强度** | 直接存储 | 已实现 | 已实现 | 不适用 | 有条件 | 有条件 |
| **已打印的激发能／选态能量** | 直接存储 | 已实现 | 已实现 | 不适用 | 未核实 | 未核实 |
| 按输出选项打印的轨道系数与基组记录 | 直接存储 | 不支持 | 不支持 | 不适用 | 不支持 | 不支持 |
| **Raman 活性与退偏比** | 直接存储 | 有条件 | 有条件 | 不适用 | 有条件 | 有条件 |
| 振子强度与跃迁性质 | 直接存储 | 不支持 | 不支持 | 不适用 | 不支持 | 不支持 |
| NMR 屏蔽张量 | 直接存储 | 不支持 | 不支持 | 不适用 | 不支持 | 不支持 |
| **展宽 IR／非共振 Stokes Raman 光谱** | 计算派生 | 不适用 | 不适用 | 有条件 | 有条件 | 有条件 |

**原子坐标与已识别的优化构型序列** — 条件: 仅在对应记录存在且有效时。 单位: `Å`. 格式参考: [cclib](https://cclib.github.io/data.html). QCBlender 证据: [log](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/gaussian_log.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

**区分方法的能量与收敛记录** — 条件: 仅在对应记录存在且有效时。 单位: `normalized hartree; original units retained`. 格式参考: [cclib](https://cclib.github.io/data.html). QCBlender 证据: [log](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/gaussian_log.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

**原子电荷与偶极矩** — 条件: 要求选定计算段中构型关联明确。 导出仅限已适配到科学结果表的记录，不回写源格式。 单位: `e; Debye`. 格式参考: [cclib](https://cclib.github.io/data.html). QCBlender 证据: [log](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/gaussian_log.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md) · [result-tables](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/result_tables.py) · [result-workflow](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/result_workflow.py).

**简正模式位移、频率与 IR 强度** — 条件: 仅在对应记录存在且有效时。 单位: `cm⁻¹; km/mol; normalized display displacements`. 格式参考: [cclib](https://cclib.github.io/data.html). QCBlender 证据: [log](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/gaussian_log.py) · [export](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/data_export.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

**已打印的激发能／选态能量** — 条件: 仅能量事件解析；不代表完整 TD 光谱、NTO 或电子—空穴分析。 单位: `producer/quantity dependent`. 格式参考: [cclib](https://cclib.github.io/data.html). QCBlender 证据: [log](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/gaussian_log.py).

按输出选项打印的轨道系数与基组记录 — 条件: 仅在对应记录存在且有效时。 单位: `producer/quantity dependent`. 格式参考: [cclib](https://cclib.github.io/data.html). QCBlender 证据: [log](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/gaussian_log.py).

**Raman 活性与退偏比** — 条件: 必须匹配计算段、来源摘要和频率顺序；缺失打印字段保持缺失，原始活性不证明静态响应。 单位: `angstrom^4/amu; dimensionless ratios`. 格式参考: [cclib](https://cclib.github.io/data.html). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [raman](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/gaussian_raman.py) · [result-tables](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/result_tables.py) · [result-workflow](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/result_workflow.py).

振子强度与跃迁性质 — 条件: 仅在对应记录存在且有效时。 单位: `producer/quantity dependent`. 格式参考: [cclib](https://cclib.github.io/data.html). QCBlender 证据: [log](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/gaussian_log.py).

NMR 屏蔽张量 — 条件: 仅在对应记录存在且有效时。 单位: `producer/quantity dependent`. 格式参考: [cclib](https://cclib.github.io/data.html). QCBlender 证据: [log](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/gaussian_log.py).

**展宽 IR／非共振 Stokes Raman 光谱** — 条件: IR 要求明确强度单位；Raman 要求 angstrom^4/amu 活性与已证明的静态响应，未知单位或响应拒绝换算。激光波长、温度、线宽及频率缩放显式保留；不是绝对散射截面，也不生成新模式。 单位: `IR source unit; relative Raman weight (common prefactor omitted)`. 格式参考: [orca-vibrations](https://www.faccts.de/docs/orca/6.1/manual/contents/spectroscopyproperties/vibrations.html). QCBlender 证据: [spectroscopy](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/spectroscopy.py) · [result-workflow](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/result_workflow.py).

### Gaussian Cube／标量网格变体 (cube)

[.cube, .cub](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_cubegen.htm) · `producer_defined_with_variants`

支持单／多交错标量数据集及带编号的轨道 Cube，保留完整仿射网格。普通标量须声明物理量和单位；声明不触发数值换算。

原格式回写: 在审阅的导入／导出路径中未实现

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| **原子坐标与仿射采样网格** | 直接存储 | 已实现 | 已实现 | 不适用 | 有条件 | 未核实 |
| **已采样的轨道振幅（单／多轨道）** | 直接存储 | 已实现 | 已实现 | 不适用 | 有条件 | 未核实 |
| **电子／自旋／α／β 密度网格** | 直接存储 | 有条件 | 有条件 | 不适用 | 有条件 | 未核实 |
| **静电势网格** | 直接存储 | 有条件 | 有条件 | 不适用 | 有条件 | 未核实 |
| **其他外部计算的标量场** | 直接存储 | 有条件 | 有条件 | 不适用 | 有条件 | 未核实 |
| 密度加梯度／张量专用组合布局 | 直接存储 | 不支持 | 不支持 | 不适用 | 不支持 | 不支持 |

**原子坐标与仿射采样网格** — 条件: 仅在对应记录存在且有效时。 单位: `source bohr; all-negative voxel-count Å convention accepted`. 格式参考: [cube](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_cubegen.htm). QCBlender 证据: [cube](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/cube.py) · [cube-tests](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/tests/test_science_cube.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

**已采样的轨道振幅（单／多轨道）** — 条件: 仅在对应记录存在且有效时。 单位: `bohr^(-3/2) for identified MO profile`. 格式参考: [cube](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_cubegen.htm). QCBlender 证据: [cube](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/cube.py) · [cube-tests](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/tests/test_science_cube.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

**电子／自旋／α／β 密度网格** — 条件: 按标量数组读取；物理身份须由原计算及显式声明确定。 单位: `explicitly assigned; commonly electron/bohr³`. 格式参考: [cube](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_cubegen.htm). QCBlender 证据: [cube](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/cube.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

**静电势网格** — 条件: 仅在对应记录存在且有效时。 单位: `explicitly assigned; commonly hartree/e`. 格式参考: [cube](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_cubegen.htm). QCBlender 证据: [cube](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/cube.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

**其他外部计算的标量场** — 条件: 支持带名称的通用标量显示，不代表验证或实现 ELF、IRI、QTAIM 等生成算法。 单位: `producer/quantity dependent`. 格式参考: [cube](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_cubegen.htm). QCBlender 证据: [cube](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/cube.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

密度加梯度／张量专用组合布局 — 条件: 多个数值通道不等于已具有矢量／张量语义；未发现专用解码器。 单位: `producer/quantity dependent`. 格式参考: [cube](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_cubegen.htm). QCBlender 证据: [cube](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/cube.py).

### 标准 XYZ (xyz)

[.xyz](https://openbabel.org/docs/FileFormats/XYZ_cartesian_coordinates_format.html) · `de_facto`

严格为元素／原子序数与三个有限 Å 坐标；多帧原子数及元素顺序须相同，仅离散切帧。不支持 extxyz、额外列、晶胞/PBC 或隐式能量。

原格式回写: 在审阅的导入／导出路径中未实现

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| **元素与笛卡尔坐标** | 直接存储 | 已实现 | 已实现 | 不适用 | 有条件 | 未核实 |
| **多帧构型** | 直接存储 | 已实现 | 已实现 | 不适用 | 有条件 | 未核实 |

**元素与笛卡尔坐标** — 条件: 仅在对应记录存在且有效时。 单位: `Å`. 格式参考: [xyz](https://openbabel.org/docs/FileFormats/XYZ_cartesian_coordinates_format.html). QCBlender 证据: [xyz](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/xyz.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

**多帧构型** — 条件: 仅在对应记录存在且有效时。 单位: `Å; no required physical time`. 格式参考: [xyz](https://openbabel.org/docs/FileFormats/XYZ_cartesian_coordinates_format.html). QCBlender 证据: [xyz](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/xyz.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

### ORCA 文本输出 (orca-log)

[.out, .log](https://www.faccts.de/docs/orca/6.1/manual/contents/quickstartguide/running.html) · `producer_output`

读取选定 ORCA 计算段及其最后明确构型，不导入优化帧序列。已有 OUT 样例覆盖 4.0.1.2/5.0.0/6.0.1/6.1.0；其他版本标为未核实。不读取 MO／基组。

原格式回写: 在审阅的导入／导出路径中未实现

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| **最后明确的原子构型** | 直接存储 | 有条件 | 有条件 | 不适用 | 有条件 | 未核实 |
| **已打印的能量、电荷、偶极与热化学记录** | 直接存储 | 有条件 | 有条件 | 不适用 | 有条件 | 有条件 |
| **简正模式、频率与 IR 记录** | 直接存储 | 有条件 | 有条件 | 不适用 | 有条件 | 有条件 |
| **Raman 活性与退偏比** | 直接存储 | 有条件 | 有条件 | 不适用 | 有条件 | 有条件 |
| **展宽 IR／非共振 Stokes Raman 光谱** | 计算派生 | 不适用 | 不适用 | 有条件 | 有条件 | 有条件 |

**最后明确的原子构型** — 条件: 限一个选定计算段；最后构型之前的原子性质不会重新绑定到该构型。 单位: `Å`. 格式参考: [orca-vibrations](https://www.faccts.de/docs/orca/6.1/manual/contents/spectroscopyproperties/vibrations.html). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [orca](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/orca_results.py) · [result-tables](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/result_tables.py) · [result-workflow](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/result_workflow.py).

**已打印的能量、电荷、偶极与热化学记录** — 条件: 原子性质仅接收最后构型之后的已识别记录；能量事件保留方法与状态，热化学量不重新计算。 单位: `hartree; e; e*bohr or unknown; K; atm`. 格式参考: [orca-vibrations](https://www.faccts.de/docs/orca/6.1/manual/contents/spectroscopyproperties/vibrations.html). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [orca](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/orca_results.py) · [result-tables](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/result_tables.py) · [result-workflow](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/result_workflow.py).

**简正模式、频率与 IR 记录** — 条件: 动画需要完整模式矩阵；只有频率不生成模式。保留原生零频／虚频记录；显示位移归一化，不重复质量加权。 单位: `cm^-1; source-declared IR units`. 格式参考: [orca-vibrations](https://www.faccts.de/docs/orca/6.1/manual/contents/spectroscopyproperties/vibrations.html). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [orca](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/orca_results.py) · [result-tables](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/result_tables.py) · [result-workflow](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/result_workflow.py).

**Raman 活性与退偏比** — 条件: 保留打印值。无单位 Activity 列只对已有文档依据的 5.0.0/6.0.1 输出赋予单位；6.1.0 的数值活性本身不足以放行 Stokes 换算。 单位: `angstrom^4/amu only with documented units; otherwise unknown; ratios dimensionless`. 格式参考: [orca-vibrations](https://www.faccts.de/docs/orca/6.1/manual/contents/spectroscopyproperties/vibrations.html). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [orca](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/orca_results.py) · [result-tables](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/result_tables.py) · [result-workflow](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/result_workflow.py).

**展宽 IR／非共振 Stokes Raman 光谱** — 条件: IR 要求明确强度单位；Raman 要求 angstrom^4/amu 活性与已证明的静态响应，未知单位或响应拒绝换算。激光波长、温度、线宽及频率缩放显式保留；不是绝对散射截面，也不生成新模式。 单位: `IR source unit; relative Raman weight (common prefactor omitted)`. 格式参考: [orca-vibrations](https://www.faccts.de/docs/orca/6.1/manual/contents/spectroscopyproperties/vibrations.html). QCBlender 证据: [spectroscopy](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/spectroscopy.py) · [result-workflow](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/result_workflow.py).

### ORCA 原生 HESS (orca-hess)

[.hess](https://www.faccts.de/docs/orca/6.1/manual/contents/structurereactivity/frequencies.html) · `producer_defined`

原生分节读取；配套 OUT 须显式选择，核对原子顺序、质量、允许整体平移的坐标、频率及模式。已有配对样例为 4.0.1.2/6.1.0；旧版 3.0.2 Raman 布局单独处理。

原格式回写: 在审阅的导入／导出路径中未实现

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| **元素、坐标与原子质量** | 直接存储 | 有条件 | 有条件 | 不适用 | 有条件 | 未核实 |
| **原生简正模式与频率** | 直接存储 | 有条件 | 有条件 | 不适用 | 有条件 | 有条件 |
| **笛卡尔 Hessian 矩阵** | 直接存储 | 有条件 | 有条件 | 不适用 | 不支持 | 未核实 |
| **可选 IR 与 Raman 表** | 直接存储 | 有条件 | 有条件 | 不适用 | 有条件 | 有条件 |
| **展宽 IR／非共振 Stokes Raman 光谱** | 计算派生 | 不适用 | 不适用 | 有条件 | 有条件 | 有条件 |

**元素、坐标与原子质量** — 条件: 要求 $atoms 分节；单独 HESS 的生成器版本未核实。 单位: `bohr input → Å; u`. 格式参考: [orca-hess](https://www.faccts.de/docs/orca/6.1/manual/contents/structurereactivity/frequencies.html) · [orca-vibrations](https://www.faccts.de/docs/orca/6.1/manual/contents/spectroscopyproperties/vibrations.html). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [orca](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/orca_results.py).

**原生简正模式与频率** — 条件: 要求完整 $vibrational_frequencies 与 $normal_modes；保留原生零频／虚频，不重新对角化或质量加权。 单位: `cm^-1; source Cartesian normal coordinates`. 格式参考: [orca-hess](https://www.faccts.de/docs/orca/6.1/manual/contents/structurereactivity/frequencies.html) · [orca-vibrations](https://www.faccts.de/docs/orca/6.1/manual/contents/spectroscopyproperties/vibrations.html). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [orca](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/orca_results.py) · [result-tables](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/result_tables.py) · [result-workflow](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/result_workflow.py).

**笛卡尔 Hessian 矩阵** — 条件: 要求完整 $hessian 矩阵并保留原值；它不是三维张量场，也不代表实现了 Hessian 本征求解器。 单位: `hartree/bohr^2`. 格式参考: [orca-vibrations](https://www.faccts.de/docs/orca/6.1/manual/contents/spectroscopyproperties/vibrations.html). QCBlender 证据: [orca](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/orca_results.py).

**可选 IR 与 Raman 表** — 条件: 现代 IR 单位需与配套 OUT 的列和值核对；旧 IR T² 与 HESS Raman 单位保持未知，缺单位阻止相应谱线换算。 单位: `cm^-1; activity/intensity unknown unless verified; depolarization dimensionless`. 格式参考: [orca-vibrations](https://www.faccts.de/docs/orca/6.1/manual/contents/spectroscopyproperties/vibrations.html). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [orca](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/orca_results.py) · [result-tables](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/result_tables.py) · [result-workflow](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/result_workflow.py).

**展宽 IR／非共振 Stokes Raman 光谱** — 条件: IR 要求明确强度单位；Raman 要求 angstrom^4/amu 活性与已证明的静态响应，未知单位或响应拒绝换算。激光波长、温度、线宽及频率缩放显式保留；不是绝对散射截面，也不生成新模式。 单位: `IR source unit; relative Raman weight (common prefactor omitted)`. 格式参考: [orca-vibrations](https://www.faccts.de/docs/orca/6.1/manual/contents/spectroscopyproperties/vibrations.html). QCBlender 证据: [spectroscopy](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/spectroscopy.py) · [result-workflow](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/result_workflow.py).

## 专用分析结果导入协议

### IGMH／IRI 配对 Cube (paired-cube)

[two .cube/.cub](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/USER_GUIDE.md) · `application_profile`

要求静态参考、相同原子顺序、构型与网格；分量／片段身份由用户声明而非软件推导。

原格式回写: 在审阅的导入／导出路径中未实现

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| **外部 δg 或 IRI 标量场** | 直接存储 | 有条件 | 有条件 | 不适用 | 有条件 | 有条件 |
| **外部 sign(λ₂)ρ 着色场** | 直接存储 | 有条件 | 有条件 | 不适用 | 有条件 | 有条件 |

**外部 δg 或 IRI 标量场** — 条件: 仅在对应记录存在且有效时。 单位: `producer/quantity dependent`. 格式参考: [qcb-external](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/USER_GUIDE.md) · [cube](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_cubegen.htm). QCBlender 证据: [external-guide](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/USER_GUIDE.md) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

**外部 sign(λ₂)ρ 着色场** — 条件: 仅在对应记录存在且有效时。 单位: `producer/quantity dependent`. 格式参考: [qcb-external](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/USER_GUIDE.md) · [cube](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_cubegen.htm). QCBlender 证据: [external-guide](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/USER_GUIDE.md) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

### ETS-NOCV 通道 Cube (nocv-cube)

[.cube/.cub + pair table](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/USER_GUIDE.md) · `application_profile`

通道／自旋及静态参考须与 ETS-NOCV 表匹配；不是 NTO 导入器。

原格式回写: 在审阅的导入／导出路径中未实现

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| **通道形变密度 Δρₖ(r)** | 直接存储 | 有条件 | 有条件 | 不适用 | 有条件 | 未核实 |

**通道形变密度 Δρₖ(r)** — 条件: 仅在对应记录存在且有效时。 单位: `declared density unit`. 格式参考: [qcb-external](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/USER_GUIDE.md) · [cube](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_cubegen.htm). QCBlender 证据: [external-guide](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/USER_GUIDE.md) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

### ESP 极值 PDB 变体 (esp-pdb)

[.pdb](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/external_results.py) · `producer_profile`

生成器以 C/O 标签标记极大／极小点，并借用 B-factor 栏存储 ESP；不采用普通 PDB 温度因子的语义。

原格式回写: 在审阅的导入／导出路径中未实现

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| **ESP 极值位置、类型与数值** | 直接存储 | 有条件 | 有条件 | 不适用 | 有条件 | 未核实 |

**ESP 极值位置、类型与数值** — 条件: 仅在对应记录存在且有效时。 单位: `Å; explicitly declared ESP convention`. 格式参考: [qcb-results](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/external_results.py) · [pdb](https://www.wwpdb.org/documentation/file-format-content/format33/sect9.html). QCBlender 证据: [results](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/external_results.py) · [external-guide](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/USER_GUIDE.md).

### QTAIM 临界点／路径 PDB 变体 (aim-pdb)

[CPs.pdb, paths.pdb](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/external_results.py) · `producer_profile`

使用专用临界点标签与路径分组；此入口不代表支持普通蛋白质、残基和晶体模型。

原格式回写: 在审阅的导入／导出路径中未实现

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| **临界点位置／类型与已采样拓扑路径** | 直接存储 | 有条件 | 有条件 | 不适用 | 有条件 | 未核实 |
| 通用分子／残基模型与 PDB 注释 | 直接存储 | 不支持 | 不支持 | 不适用 | 不支持 | 不支持 |

**临界点位置／类型与已采样拓扑路径** — 条件: 仅在对应记录存在且有效时。 单位: `Å`. 格式参考: [qcb-results](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/external_results.py) · [pdb](https://www.wwpdb.org/documentation/file-format-content/format33/sect9.html). QCBlender 证据: [results](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/external_results.py) · [external-guide](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/USER_GUIDE.md).

通用分子／残基模型与 PDB 注释 — 条件: 仅在对应记录存在且有效时。 单位: `producer/quantity dependent`. 格式参考: [qcb-results](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/external_results.py) · [pdb](https://www.wwpdb.org/documentation/file-format-content/format33/sect9.html). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py).

### QTAIM 性质文本变体 (aim-properties)

[CPprop.txt](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/external_results.py) · `producer_profile`

读取已知临界点编号对应的键值记录；数值标签不保证所有单位和理论定义均已归一化。

原格式回写: 在审阅的导入／导出路径中未实现

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| **已输出的临界点性质记录** | 直接存储 | 有条件 | 有条件 | 不适用 | 有条件 | 未核实 |

**已输出的临界点性质记录** — 条件: 仅在对应记录存在且有效时。 单位: `source-specific; retain labels`. 格式参考: [qcb-results](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/external_results.py). QCBlender 证据: [results](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/external_results.py).

### ESP 面积分布表变体 (esp-area)

[.txt](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/external_results.py) · `producer_profile`

要求识别 Center/Area 表头及有效分箱；不是通用 TXT 解析器，也不重新计算表面。

原格式回写: 在审阅的导入／导出路径中未实现

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| **ESP 区间、表面积与百分比** | 直接存储 | 有条件 | 有条件 | 不适用 | 有条件 | 有条件 |

**ESP 区间、表面积与百分比** — 条件: 仅在对应记录存在且有效时。 单位: `declared potential / area units; %`. 格式参考: [qcb-results](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/external_results.py). QCBlender 证据: [results](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/external_results.py) · [export](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/data_export.py).

### Gaussian 输出中的 NBO 块 (nbo-log)

[Gaussian .log/.out](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/USER_GUIDE.md) · `producer_profile`

须显式选择 Gaussian 计算段及 NBO 块；NBO 编号不是正则分子轨道索引。

原格式回写: 在审阅的导入／导出路径中未实现

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| **NBO 占据数、能量与原子／类型身份** | 直接存储 | 有条件 | 有条件 | 不适用 | 有条件 | 有条件 |
| **给体—受体二阶稳定化能 E(2)** | 直接存储 | 有条件 | 有条件 | 不适用 | 有条件 | 有条件 |

**NBO 占据数、能量与原子／类型身份** — 条件: 仅在对应记录存在且有效时。 导出仅限已适配到科学结果表的记录，不回写源格式。 单位: `occupation in electrons; orbital energy hartree`. 格式参考: [qcb-external](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/USER_GUIDE.md). QCBlender 证据: [nbo](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/nbo.py) · [external-guide](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/USER_GUIDE.md) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md) · [result-tables](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/result_tables.py) · [result-workflow](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/result_workflow.py).

**给体—受体二阶稳定化能 E(2)** — 条件: 仅在对应记录存在且有效时。 导出仅限已适配到科学结果表的记录，不回写源格式。 单位: `E(2) kcal/mol; ΔE and Fij hartree`. 格式参考: [qcb-external](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/USER_GUIDE.md). QCBlender 证据: [nbo](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/nbo.py) · [external-guide](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/USER_GUIDE.md) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md) · [result-tables](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/result_tables.py) · [result-workflow](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/result_workflow.py).

### 有序 IRC FCHK 清单 (irc-manifest)

[.csv + .fchk/.fch](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/USER_GUIDE.md) · `project_contract`

UTF-8，step,fchk 两列；步号从 1 连续，文件唯一。清单引用数据，本身不保存波函数。

原格式回写: 在审阅的导入／导出路径中未实现

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| **有序 IRC 构型与逐步能量** | 直接存储 | 有条件 | 有条件 | 不适用 | 有条件 | 有条件 |

**有序 IRC 构型与逐步能量** — 条件: 仅在对应记录存在且有效时。 单位: `Å; hartree`. 格式参考: [qcb-external](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/USER_GUIDE.md) · [csv](https://www.rfc-editor.org/rfc/rfc4180). QCBlender 证据: [external-guide](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/USER_GUIDE.md) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md) · [export](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/data_export.py).

### Mayer 文本与步序清单 (mayer-profile)

[.txt + .csv](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/external_results.py) · `project_contract`

读取已识别的 Mayer 文本块；step,mayer_output 清单须与 IRC 步序及原子对集合匹配。

原格式回写: 在审阅的导入／导出路径中未实现

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| **Mayer 键级与逐步变化** | 直接存储 | 有条件 | 有条件 | 不适用 | 有条件 | 有条件 |

**Mayer 键级与逐步变化** — 条件: 仅在对应记录存在且有效时。 单位: `dimensionless`. 格式参考: [qcb-results](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/external_results.py) · [qcb-external](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/USER_GUIDE.md) · [csv](https://www.rfc-editor.org/rfc/rfc4180). QCBlender 证据: [results](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/external_results.py) · [external-guide](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/USER_GUIDE.md) · [export](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/data_export.py).

### ETS-NOCV 通道表变体 (ets-table)

[.txt](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/external_results.py) · `producer_profile`

要求已识别的 Pair/Energy/Orbital 表、显式自旋和能量单位；拒绝占位或冲突记录。

原格式回写: 在审阅的导入／导出路径中未实现

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| **通道能量、NOCV 本征值与轨道能量** | 直接存储 | 有条件 | 有条件 | 不适用 | 有条件 | 有条件 |

**通道能量、NOCV 本征值与轨道能量** — 条件: 仅在对应记录存在且有效时。 导出仅限已适配到科学结果表的记录，不回写源格式。 单位: `declared kcal/mol or hartree; eigenvalues dimensionless`. 格式参考: [qcb-results](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/external_results.py). QCBlender 证据: [results](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/external_results.py) · [external-guide](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/USER_GUIDE.md) · [result-tables](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/result_tables.py) · [result-workflow](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/result_workflow.py).

### Gaussian CSGT／AICD 来源包 (aicd-bundle)

[JSON declaration + tensor dump + input + log](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/aicd.py) · `project_contract`

限闭壳层单重态、固定匹配构型，并核对 CSGT 路由与张量来源。有限网格重映射用于显示，不重新求解量子响应。

原格式回写: 在审阅的导入／导出路径中未实现

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| **采样电流响应张量与积分权重** | 直接存储 | 有条件 | 有条件 | 不适用 | 有条件 | 有条件 |
| **AICD 各向异性与选定磁场方向响应矢量** | 计算派生 | 不适用 | 不适用 | 有条件 | 有条件 | 有条件 |

**采样电流响应张量与积分权重** — 条件: 仅在对应记录存在且有效时。 单位: `tensors: atomic current-density / atomic field; weights: original quadrature convention`. 格式参考: [qcb-aicd](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/aicd.py). QCBlender 证据: [aicd](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/aicd.py) · [export](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/data_export.py).

**AICD 各向异性与选定磁场方向响应矢量** — 条件: 仅在对应记录存在且有效时。 单位: `response per unit field; normalized direction`. 格式参考: [qcb-aicd](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/aicd.py). QCBlender 证据: [aicd](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/aicd.py) · [export](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/data_export.py).

### 表面距离投影变体 (surface-projection)

[three-column data + scan declaration/log](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md) · `project_contract`

二维深度图，不是三维体数据；要求未缩放 Å 输入、已定向静态参考，并保留有效／未命中／未知三态。

原格式回写: 在审阅的导入／导出路径中未实现

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| **二维表面距离采样与有效性状态** | 直接存储 | 有条件 | 有条件 | 不适用 | 有条件 | 有条件 |

**二维表面距离采样与有效性状态** — 条件: 仅在对应记录存在且有效时。 单位: `Å; depth = z_hit − z_start`. 格式参考: [qcb-validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md) · [qcb-export](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/data_export.py). QCBlender 证据: [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md) · [export](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/data_export.py).

## 外部转换路径

### Gaussian 二进制检查点（仅转换路径） (gaussian-chk)

[.chk](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_formchk.htm) · `producer_binary`

先在外部使用 Gaussian formchk 生成 FCHK，再导入；审阅入口不直接读取 CHK，也不自动调用 formchk。

原格式回写: 在审阅的导入／导出路径中未实现

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| 构型与检查点波函数／性质记录 | 直接存储 | 不支持 | 不支持 | 不适用 | 不支持 | 不支持 |

构型与检查点波函数／性质记录 — 条件: 仅在对应记录存在且有效时。 单位: `producer/quantity dependent`. 格式参考: [formchk](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_formchk.htm). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py).

## 结果导出

### 科学 CSV／SVG 与元数据 (result-csv)

[.csv + metadata.json, .svg](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/data_export.py) · `project_contract`

列模式按输出类型定义；不是 FCHK/Cube 回写，也不是通用 CSV 导入。视图摘要另导出 Markdown 与 metadata.json。

原格式回写: 仅对应协议的保存／输出

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| **IR、优化、IRC、Mayer、剖面、配对体素、ESP 面积、投影与 AICD 数据表** | 输出 | 不支持 | 不适用 | 不适用 | 不适用 | 有条件 |
| **筛选结果表、光谱、曲线与轨道能级图** | 输出 | 不支持 | 不适用 | 不适用 | 不适用 | 有条件 |

**IR、优化、IRC、Mayer、剖面、配对体素、ESP 面积、投影与 AICD 数据表** — 条件: 仅在对应记录存在且有效时。 单位: `producer/quantity dependent`. 格式参考: [qcb-export](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/data_export.py) · [csv](https://www.rfc-editor.org/rfc/rfc4180). QCBlender 证据: [export](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/data_export.py).

**筛选结果表、光谱、曲线与轨道能级图** — 条件: 导出科学 CSV／SVG 使用选中记录或图表定义，元数据保留参数、单位和缺值。SVG 是静态科学图，不是分子几何导出。 单位: `quantity-dependent`. 格式参考: [qcb-export](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/data_export.py). QCBlender 证据: [result-tables](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/result_tables.py) · [result-workflow](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/result_workflow.py) · [scientific-svg](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/scientific_svg.py).

## 工程持久化

### QCBlender 工程配套文件 (project-pair)

[.blend + .qcdata/](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/README.md) · `project_contract`

场景与科学数组／来源分别存储，必须一同移动。这是工程持久化，不是新的通用量子化学交换格式；原计算输出须另行归档。

原格式回写: 仅对应协议的保存／输出

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| **场景、缓存数组与来源信息** | 直接存储 | 有条件 | 有条件 | 不适用 | 有条件 | 有条件 |

**场景、缓存数组与来源信息** — 条件: 仅在对应记录存在且有效时。 单位: `per-record scientific units`. 格式参考: [qcb-project](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/README.md). QCBlender 证据: [readme](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/README.md) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

## 候选格式：尚未实现

P1/P2/P3 是本次调研的建议优先级，不是已接受的里程碑或发布日期；所有候选导入器均尚未支持。

### Molden (molden)

[.molden, .molden.input](https://www.theochem.ru.nl/molden/molden_format.html) · `creator_defined`

优先接入高斯基组／轨道交换；逐生成器验证球谐／笛卡尔顺序及归一化；可选振动段另行验收。

原格式回写: 在审阅的导入／导出路径中未实现

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| 原子坐标 | 直接存储 | 不支持 | 不支持 | 不适用 | 不支持 | 不支持 |
| 基函数／原始函数、轨道系数与占据数 | 直接存储 | 不支持 | 不支持 | 不适用 | 不支持 | 不支持 |
| 由完整且受支持记录求得的轨道与密度场 | 计算派生 | 不适用 | 不适用 | 不支持 | 不支持 | 不支持 |
| 可选模式、频率及 IR/Raman 强度 | 直接存储 | 不支持 | 不支持 | 不适用 | 不支持 | 不支持 |

原子坐标 — 条件: 仅在对应记录存在且有效时。 单位: `source convention`. 格式参考: [molden](https://www.theochem.ru.nl/molden/molden_format.html). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

基函数／原始函数、轨道系数与占据数 — 条件: 仅在对应记录存在且有效时。 单位: `source convention`. 格式参考: [molden](https://www.theochem.ru.nl/molden/molden_format.html). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

由完整且受支持记录求得的轨道与密度场 — 条件: 仅在对应记录存在且有效时。 单位: `quantity-dependent`. 格式参考: [molden](https://www.theochem.ru.nl/molden/molden_format.html). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

可选模式、频率及 IR/Raman 强度 — 条件: 仅在对应记录存在且有效时。 单位: `section-dependent`. 格式参考: [molden](https://www.theochem.ru.nl/molden/molden_format.html). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

### ORCA JSON（orca_2json） (orca-json)

[.json](https://www.faccts.de/docs/orca/6.1/manual/contents/utilitiesvisualization/orca_2json.html) · `producer_schema`

优先采用有版本文档的模式，而非逆向 GBW；密度依赖导出输入与设置，不能把任意 JSON 当 ORCA 数据。

原格式回写: 在审阅的导入／导出路径中未实现

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| 原子坐标 | 直接存储 | 不支持 | 不支持 | 不适用 | 不支持 | 不支持 |
| 基函数／原始函数、轨道系数与占据数 | 直接存储 | 不支持 | 不支持 | 不适用 | 不支持 | 不支持 |
| 由完整且受支持记录求得的轨道与密度场 | 计算派生 | 不适用 | 不适用 | 不支持 | 不支持 | 不支持 |
| 可选密度矩阵与积分 | 直接存储 | 不支持 | 不支持 | 不适用 | 不支持 | 不支持 |

原子坐标 — 条件: 仅在对应记录存在且有效时。 单位: `source convention`. 格式参考: [orca-json](https://www.faccts.de/docs/orca/6.1/manual/contents/utilitiesvisualization/orca_2json.html). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

基函数／原始函数、轨道系数与占据数 — 条件: 仅在对应记录存在且有效时。 单位: `source convention`. 格式参考: [orca-json](https://www.faccts.de/docs/orca/6.1/manual/contents/utilitiesvisualization/orca_2json.html). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

由完整且受支持记录求得的轨道与密度场 — 条件: 仅在对应记录存在且有效时。 单位: `quantity-dependent`. 格式参考: [orca-json](https://www.faccts.de/docs/orca/6.1/manual/contents/utilitiesvisualization/orca_2json.html). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

可选密度矩阵与积分 — 条件: 仅在对应记录存在且有效时。 单位: `ORCA convention`. 格式参考: [orca-json](https://www.faccts.de/docs/orca/6.1/manual/contents/utilitiesvisualization/orca_2json.html). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

### Multiwfn MWFN (mwfn)

[.mwfn](https://www.cambridge.org/engage/chemrxiv/article-details/62d2a74c468933e3ac5b49aa) · `creator_defined`

适合收缩基组交换；实现前复核生成器当前规范及自旋／矩阵约定。导入 MWFN 不代表执行全部 Multiwfn 分析。

原格式回写: 在审阅的导入／导出路径中未实现

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| 原子坐标 | 直接存储 | 不支持 | 不支持 | 不适用 | 不支持 | 不支持 |
| 基函数／原始函数、轨道系数与占据数 | 直接存储 | 不支持 | 不支持 | 不适用 | 不支持 | 不支持 |
| 由完整且受支持记录求得的轨道与密度场 | 计算派生 | 不适用 | 不适用 | 不支持 | 不支持 | 不支持 |

原子坐标 — 条件: 仅在对应记录存在且有效时。 单位: `source convention`. 格式参考: [mwfn-paper](https://www.cambridge.org/engage/chemrxiv/article-details/62d2a74c468933e3ac5b49aa) · [mwfn](https://iodata.readthedocs.io/en/stable/_modules/iodata/formats/mwfn.html). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

基函数／原始函数、轨道系数与占据数 — 条件: 仅在对应记录存在且有效时。 单位: `source convention`. 格式参考: [mwfn-paper](https://www.cambridge.org/engage/chemrxiv/article-details/62d2a74c468933e3ac5b49aa) · [mwfn](https://iodata.readthedocs.io/en/stable/_modules/iodata/formats/mwfn.html). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

由完整且受支持记录求得的轨道与密度场 — 条件: 仅在对应记录存在且有效时。 单位: `quantity-dependent`. 格式参考: [mwfn-paper](https://www.cambridge.org/engage/chemrxiv/article-details/62d2a74c468933e3ac5b49aa) · [mwfn](https://iodata.readthedocs.io/en/stable/_modules/iodata/formats/mwfn.html). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

### AIM WFX (wfx)

[.wfx](https://aim.tkgristmill.com/wfxformat.html) · `creator_defined`

类似 XML 但并非合法 XML；须明确 EDF/ECP、自旋与分数占据策略；一阶信息不是完整多电子波函数。

原格式回写: 在审阅的导入／导出路径中未实现

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| 原子坐标 | 直接存储 | 不支持 | 不支持 | 不适用 | 不支持 | 不支持 |
| 原始高斯函数、轨道系数与占据数 | 直接存储 | 不支持 | 不支持 | 不适用 | 不支持 | 不支持 |
| 由完整且受支持记录求得的轨道与密度场 | 计算派生 | 不适用 | 不适用 | 不支持 | 不支持 | 不支持 |
| 可选附加电子密度函数 EDF | 直接存储 | 不支持 | 不支持 | 不适用 | 不支持 | 不支持 |

原子坐标 — 条件: 仅在对应记录存在且有效时。 单位: `source convention`. 格式参考: [wfx](https://aim.tkgristmill.com/wfxformat.html). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

原始高斯函数、轨道系数与占据数 — 条件: 仅在对应记录存在且有效时。 单位: `source convention`. 格式参考: [wfx](https://aim.tkgristmill.com/wfxformat.html). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

由完整且受支持记录求得的轨道与密度场 — 条件: 仅在对应记录存在且有效时。 单位: `quantity-dependent`. 格式参考: [wfx](https://aim.tkgristmill.com/wfxformat.html). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

可选附加电子密度函数 EDF — 条件: 仅在对应记录存在且有效时。 单位: `atomic units`. 格式参考: [wfx](https://aim.tkgristmill.com/wfxformat.html). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

### AIM WFN (wfn)

[.wfn](https://iodata.readthedocs.io/en/latest/_modules/iodata/formats/wfn.html) · `de_facto`

采用解收缩原始函数展开；不保证虚轨道与自旋信息。仅有占据轨道时不能承诺 LUMO 显示。

原格式回写: 在审阅的导入／导出路径中未实现

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| 原子坐标 | 直接存储 | 不支持 | 不支持 | 不适用 | 不支持 | 不支持 |
| 原始高斯函数、轨道系数与占据数 | 直接存储 | 不支持 | 不支持 | 不适用 | 不支持 | 不支持 |
| 由完整且受支持记录求得的轨道与密度场 | 计算派生 | 不适用 | 不适用 | 不支持 | 不支持 | 不支持 |

原子坐标 — 条件: 仅在对应记录存在且有效时。 单位: `source convention`. 格式参考: [wfn](https://iodata.readthedocs.io/en/latest/_modules/iodata/formats/wfn.html). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

原始高斯函数、轨道系数与占据数 — 条件: 仅在对应记录存在且有效时。 单位: `source convention`. 格式参考: [wfn](https://iodata.readthedocs.io/en/latest/_modules/iodata/formats/wfn.html). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

由完整且受支持记录求得的轨道与密度场 — 条件: 仅在对应记录存在且有效时。 单位: `quantity-dependent`. 格式参考: [wfn](https://iodata.readthedocs.io/en/latest/_modules/iodata/formats/wfn.html). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

### 扩展 XYZ（libAtoms 变体） (extxyz)

[.xyz, .extxyz](https://github.com/libAtoms/extxyz) · `creator_defined`

须与标准 XYZ 使用独立解析器；晶胞/PBC、附加性质与力／能量单位须明确约定。

原格式回写: 在审阅的导入／导出路径中未实现

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| 原子坐标与多帧构型 | 直接存储 | 不支持 | 不支持 | 不适用 | 不支持 | 不支持 |
| 晶格与周期边界标记 | 直接存储 | 不支持 | 不支持 | 不适用 | 不支持 | 不支持 |
| 力、电荷等命名原子性质及帧元数据 | 直接存储 | 不支持 | 不支持 | 不适用 | 不支持 | 不支持 |

原子坐标与多帧构型 — 条件: 仅在对应记录存在且有效时。 单位: `producer convention`. 格式参考: [extxyz](https://github.com/libAtoms/extxyz). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

晶格与周期边界标记 — 条件: 仅在对应记录存在且有效时。 单位: `producer convention`. 格式参考: [extxyz](https://github.com/libAtoms/extxyz). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

力、电荷等命名原子性质及帧元数据 — 条件: 仅在对应记录存在且有效时。 单位: `producer convention`. 格式参考: [extxyz](https://github.com/libAtoms/extxyz). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

### APBS OpenDX 标量变体 (apbs-dx)

[.dx](https://apbs.readthedocs.io/en/latest/formats/opendx.html) · `producer_profile`

适合外部标量势数据；须保留生成器单位及 origin/delta 顺序；不推定支持所有 OpenDX 类型。

原格式回写: 在审阅的导入／导出路径中未实现

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| 已采样的势或其他已声明标量场 | 直接存储 | 不支持 | 不支持 | 不适用 | 不支持 | 不支持 |

已采样的势或其他已声明标量场 — 条件: 仅在对应记录存在且有效时。 单位: `producer-declared`. 格式参考: [dx](https://apbs.readthedocs.io/en/latest/formats/opendx.html). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

### VTK ImageData (vtk-vti)

[.vti](https://docs.vtk.org/en/latest/vtk_file_formats/vtkxml_file_format.html) · `maintainer_defined`

通用结构化数组；物理量及单位由应用元数据定义，.vti 后缀并不保证。须区分点数据与单元数据。

原格式回写: 在审阅的导入／导出路径中未实现

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| 命名标量网格（声明后可表示密度等） | 直接存储 | 不支持 | 不支持 | 不适用 | 不支持 | 不支持 |
| 命名矢量或张量数组 | 直接存储 | 不支持 | 不支持 | 不适用 | 不支持 | 不支持 |

命名标量网格（声明后可表示密度等） — 条件: 仅在对应记录存在且有效时。 单位: `application-defined`. 格式参考: [vtk](https://docs.vtk.org/en/latest/vtk_file_formats/vtkxml_file_format.html). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

命名矢量或张量数组 — 条件: 仅在对应记录存在且有效时。 单位: `application-defined`. 格式参考: [vtk](https://docs.vtk.org/en/latest/vtk_file_formats/vtkxml_file_format.html). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

### ORCA 二进制波函数 (orca-gbw)

[.gbw](https://www.faccts.de/docs/orca/6.1/manual/contents/quickstartguide/running.html) · `producer_binary`

初期优先外部 orca_2json／orca_2mkl 转换；直接读取须验证各版本二进制布局。可读转换后的 Cube 不等于可读 GBW。

原格式回写: 在审阅的导入／导出路径中未实现

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| 原子坐标 | 直接存储 | 不支持 | 不支持 | 不适用 | 不支持 | 不支持 |
| 基函数／原始函数、轨道系数与占据数 | 直接存储 | 不支持 | 不支持 | 不适用 | 不支持 | 不支持 |

原子坐标 — 条件: 仅在对应记录存在且有效时。 单位: `source convention`. 格式参考: [orca-run](https://www.faccts.de/docs/orca/6.1/manual/contents/quickstartguide/running.html) · [orca-tools](https://www.faccts.de/docs/orca/6.1/manual/contents/utilitiesvisualization/utilities.html) · [orca-json](https://www.faccts.de/docs/orca/6.1/manual/contents/utilitiesvisualization/orca_2json.html). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

基函数／原始函数、轨道系数与占据数 — 条件: 仅在对应记录存在且有效时。 单位: `source convention`. 格式参考: [orca-run](https://www.faccts.de/docs/orca/6.1/manual/contents/quickstartguide/running.html) · [orca-tools](https://www.faccts.de/docs/orca/6.1/manual/contents/utilitiesvisualization/utilities.html) · [orca-json](https://www.faccts.de/docs/orca/6.1/manual/contents/utilitiesvisualization/orca_2json.html). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

### VASP CHGCAR／CHG (vasp-chgcar)

[CHGCAR, CHG](https://vasp.at/wiki/CHGCAR) · `producer_defined`

依赖周期晶胞模型、VASP 归一化和自旋数据块处理；把数值写入 Cube 不能自动解决这些语义。

原格式回写: 在审阅的导入／导出路径中未实现

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| 周期结构与晶格 | 直接存储 | 不支持 | 不支持 | 不适用 | 不支持 | 不支持 |
| 电荷密度与磁化网格记录 | 直接存储 | 不支持 | 不支持 | 不适用 | 不支持 | 不支持 |

周期结构与晶格 — 条件: 仅在对应记录存在且有效时。 单位: `VASP convention`. 格式参考: [chgcar](https://vasp.at/wiki/CHGCAR). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

电荷密度与磁化网格记录 — 条件: 仅在对应记录存在且有效时。 单位: `VASP stored normalization`. 格式参考: [chgcar](https://vasp.at/wiki/CHGCAR). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

### VASP LOCPOT (vasp-locpot)

[LOCPOT](https://vasp.at/wiki/LOCPOT) · `producer_defined`

须保留生成选项与势能参考；局域有效势不必然等同于静电势。

原格式回写: 在审阅的导入／导出路径中未实现

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| 周期局域势网格 | 直接存储 | 不支持 | 不支持 | 不适用 | 不支持 | 不支持 |

周期局域势网格 — 条件: 仅在对应记录存在且有效时。 单位: `eV; generating settings determine meaning`. 格式参考: [locpot](https://vasp.at/wiki/LOCPOT). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

### VASP ELFCAR (vasp-elfcar)

[ELFCAR](https://vasp.at/wiki/ELFCAR) · `producer_defined`

周期 ELF 网格，不是密度或轨道振幅；保留晶胞与自旋约定。

原格式回写: 在审阅的导入／导出路径中未实现

| 物理量／数据 | 表示方式 | 导入 | 解析 | 计算 | 可视化 | 导出 |
| --- | --- | --- | --- | --- | --- | --- |
| 电子定域化函数 ELF | 直接存储 | 不支持 | 不支持 | 不适用 | 不支持 | 不支持 |

电子定域化函数 ELF — 条件: 仅在对应记录存在且有效时。 单位: `dimensionless`. 格式参考: [elfcar](https://vasp.at/wiki/ELFCAR). QCBlender 证据: [readers](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md).

## 来源与权威性索引

原厂手册镜像与实现文档均明确标注；不附第三方手册副本，不虚构原件字节快照的哈希值。

- **xyz** — [Open Babel: XYZ Cartesian coordinates](https://openbabel.org/docs/FileFormats/XYZ_cartesian_coordinates_format.html); `primary_implementation_documentation`; online documentation; Format definition. De facto description, not an official universal XYZ specification.
- **fchk** — [Gaussian 09: Structure of the Formatted Checkpoint File](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/f_formchk.htm); `original_manual_mirror`; Gaussian 09; FCHK version 3; Basis set data; labels; units. Original producer manual hosted by a university. The current gaussian.com/formchk/ endpoint could not be retrieved; do not label this a freshly verified G16 specification.
- **formchk** — [Gaussian 09: formchk utility](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_formchk.htm); `original_manual_mirror`; Gaussian 09; Invocation; version selection.
- **cube** — [Gaussian 09: cubegen utility and output layouts](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_cubegen.htm); `original_manual_mirror`; Gaussian 09; kind; output file formats. Producer profile; variants are not all interchangeable. Current gaussian.com/cubegen/ could not be retrieved.
- **cclib** — [cclib parsed data](https://cclib.github.io/data.html); `primary_implementation_documentation`; 1.8.1; atomcoords; atomcharges; moments; vibrational and electronic properties. Describes parser data, not a universal log-file schema or QCBlender coverage.
- **molden** — [The Molden Format](https://www.theochem.ru.nl/molden/molden_format.html); `creator_specification`; online specification; includes Molden 4.4 conventions; Atoms; GTO; MO; geometries; vibrations.
- **wfx** — [WFX file format specification](https://aim.tkgristmill.com/wfxformat.html); `creator_specification`; 1.0.4c; Required tags; primitive functions; MO data; EDF. WFX is XML-like but is not well-formed XML.
- **wfn** — [IOData WFN reader/writer](https://iodata.readthedocs.io/en/latest/_modules/iodata/formats/wfn.html); `primary_implementation_documentation`; online IOData source; load_one; primitive expansion. Implementation reference, not an asserted universal original WFN standard.
- **mwfn** — [IOData MWFN reader and original-format reference](https://iodata.readthedocs.io/en/stable/_modules/iodata/formats/mwfn.html); `primary_implementation_documentation`; online IOData source; MWFN convention and load_one. Primary implementation cross-check for the separately linked original MWFN definition. Producer website was not retrievable; current-format extensions need confirmation before reader implementation.
- **extxyz** — [libAtoms Extended XYZ specification](https://github.com/libAtoms/extxyz); `creator_specification`; main README as inspected; Extended XYZ specification; key/value metadata; Properties; Lattice. Separate profile from strict four-column XYZ. Force/energy meanings require producer conventions.
- **orca-json** — [ORCA: orca_2json](https://www.faccts.de/docs/orca/6.1/manual/contents/utilitiesvisualization/orca_2json.html); `producer_manual`; 6.1; Invocation; MOs; basis sets; densities. Density export requires corresponding .densities data; JSON is a container, this is an ORCA-specific schema.
- **orca-tools** — [ORCA utility programs](https://www.faccts.de/docs/orca/6.1/manual/contents/utilitiesvisualization/utilities.html); `producer_manual`; 6.1; orca_2mkl; interchange utilities.
- **orca-run** — [ORCA running and generated files](https://www.faccts.de/docs/orca/6.1/manual/contents/quickstartguide/running.html); `producer_manual`; 6.1; Output files; GBW. Documents user-level contents, not a stable public binary byte layout.
- **orca-hess** — [ORCA vibrational frequencies](https://www.faccts.de/docs/orca/6.1/manual/contents/structurereactivity/frequencies.html); `producer_manual`; 6.1; Hessian files; frequency calculations.
- **pdb** — [wwPDB coordinate format](https://www.wwpdb.org/documentation/file-format-content/format33/sect9.html); `maintainer_specification`; 3.3; ATOM; HETATM; MODEL. Defines the PDB container. Multiwfn CP/ESP conventions are separate producer profiles.
- **csv** — [RFC 4180: CSV](https://www.rfc-editor.org/rfc/rfc4180); `informational_rfc`; 4180; Section 2. Informational RFC, not a chemistry schema; QCBlender requires specific headers and meanings.
- **dx** — [APBS OpenDX scalar-data profile](https://apbs.readthedocs.io/en/latest/formats/opendx.html); `producer_manual`; online APBS documentation; Regular-grid scalar data. Only the APBS scalar profile is assessed here, not every OpenDX object type.
- **vtk** — [VTK XML file formats](https://docs.vtk.org/en/latest/vtk_file_formats/vtkxml_file_format.html); `maintainer_specification`; online VTK documentation; ImageData; PointData; CellData; DataArray. Named arrays need an independent physical-quantity/unit contract.
- **chgcar** — [VASP CHGCAR](https://vasp.at/wiki/CHGCAR); `producer_manual`; online VASP wiki; Charge density; spin blocks; PAW data. VASP grid normalization and periodic-cell semantics must be retained.
- **locpot** — [VASP LOCPOT](https://vasp.at/wiki/LOCPOT); `producer_manual`; online VASP wiki; Local-potential file. Potential definition depends on generating settings; not automatically molecular ESP.
- **elfcar** — [VASP ELFCAR](https://vasp.at/wiki/ELFCAR); `producer_manual`; online VASP wiki; Electron localization function grid.
- **qcb-readers** — [QCBlender: qcblender/readers.py](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/readers.py); `project_contract`; 658b686915686c0c0a034dc1473e308190800b34; read_source; read_fchk. Pinned local source reviewed; remote availability is not asserted. Repository-specific semantics, not a general external standard.
- **qcb-external** — [QCBlender user guide: dedicated analysis and import/export routing](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/USER_GUIDE.md); `project_contract`; 658b686915686c0c0a034dc1473e308190800b34; Dedicated profiles and CSV headers. Pinned local source reviewed; remote availability is not asserted. Repository-specific semantics, not a general external standard.
- **qcb-results** — [QCBlender: qcblender/external_results.py](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/external_results.py); `project_contract`; 658b686915686c0c0a034dc1473e308190800b34; PDB/TXT record syntax. Pinned local source reviewed; remote availability is not asserted. Repository-specific semantics, not a general external standard.
- **qcb-export** — [QCBlender: qcblender/data_export.py](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/data_export.py); `project_contract`; 658b686915686c0c0a034dc1473e308190800b34; available_exports; _tables. Pinned local source reviewed; remote availability is not asserted. Repository-specific semantics, not a general external standard.
- **qcb-aicd** — [QCBlender: qcblender/aicd.py](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/qcblender/aicd.py); `project_contract`; 658b686915686c0c0a034dc1473e308190800b34; FORMAT; parse_dump; import_aicd. Pinned local source reviewed; remote availability is not asserted. Repository-specific semantics, not a general external standard.
- **qcb-validation** — [QCBlender: docs/VALIDATION.md](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/docs/VALIDATION.md); `project_contract`; 658b686915686c0c0a034dc1473e308190800b34; Input/scientific boundaries. Pinned local source reviewed; remote availability is not asserted. Repository-specific semantics, not a general external standard.
- **qcb-project** — [QCBlender: README.md](https://github.com/psiQAQ/QCBlender/blob/658b686915686c0c0a034dc1473e308190800b34/README.md); `project_contract`; 658b686915686c0c0a034dc1473e308190800b34; Project Saving & Scientific Constraints. Pinned local source reviewed; remote availability is not asserted. Repository-specific semantics, not a general external standard.
- **mwfn-paper** — [mwfn: A Strict, Concise and Extensible Format for Electronic Wavefunction Storage and Exchange](https://www.cambridge.org/engage/chemrxiv/article-details/62d2a74c468933e3ac5b49aa); `creator_preprint`; Version 6, 2022-07-18; DOI 10.26434/chemrxiv-2021-lt04f-v6; Abstract, version history and supplementary-material entry. Original definition reference. Detailed fields in this audit were cross-checked against the separately linked IOData implementation; the full PDF and supplements were not analyzed here.
- **orca-vibrations** — [ORCA 6.1: Vibrational spectroscopy](https://www.faccts.de/docs/orca/6.1/manual/contents/spectroscopyproperties/vibrations.html); `producer_manual`; 6.1; 5.18.4 Raman spectra; 5.18.7 normal modes; 5.18.8 HESS sections. Producer manual inspected 2026-11-06. Format content is distinct from the narrower QCBlender parser and unit gates.
