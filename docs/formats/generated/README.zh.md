## 文件格式与科学数据

**加粗**表示在所述条件下已实现解析（文件数据）、计算（派生数据）或导出（输出协议）；普通字表示格式可承载但未支持或未核实的内容。加粗不代表全部处理阶段、所有生成器版本或独立科研验收均已通过。

审阅基线: [`ff7e32499fe3`](https://github.com/psiQAQ/QCBlender/commit/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164) · 2026-11-06. 本次为源码审阅，不是重新完成 Blender／科学计算运行验收。可选字段取决于实际计算和文件内容。

| 格式／协议 | 原子结构／波函数 | 三维场数据 | 性质／构型序列 | 条件与限制 |
| --- | --- | --- | --- | --- |
| Gaussian FCHK<br>[`.fchk`](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/f_formchk.htm) / [`.fch`](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/f_formchk.htm) | **元素与原子坐标**; **基函数；轨道系数、占据数与轨道能量** | 计算派生: **分子轨道振幅 ψᵢ(r)**; **总电子密度、α/β 电子密度及自旋密度**; **静电势（核与电子贡献）** | **已存储的总能量、原子电荷与偶极矩**; 笛卡尔 Hessian／力常数与偶极导数 | 限 evaluate.prepare() 放行的实值、非周期、全电子 HF/DFT；文件可解析不代表计算已收敛。 |
| Gaussian 输出<br>[`.log`](https://cclib.github.io/data.html) / [`.out`](https://cclib.github.io/data.html) | **原子坐标与已识别的优化构型序列** | — | **区分方法的能量与收敛记录**; **原子电荷与偶极矩**; **简正模式位移、频率与 IR 强度**; Raman 活性; 振子强度与跃迁性质 | 仅 Gaussian 的选定计算段；不是通用 ORCA .out 入口。多构型任务不能把原子性质自动绑定到最后构型。 |
| Gaussian Cube／标量网格变体<br>[`.cube`](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_cubegen.htm) / [`.cub`](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_cubegen.htm) | **原子坐标与仿射采样网格** | 直接存储: **已采样的轨道振幅（单／多轨道）**; **电子／自旋／α／β 密度网格**; **静电势网格**; 密度加梯度／张量专用组合布局 | — | 支持单／多交错标量数据集及带编号的轨道 Cube，保留完整仿射网格。普通标量须声明物理量和单位；声明不触发数值换算。 |
| 标准 XYZ<br>[`.xyz`](https://openbabel.org/docs/FileFormats/XYZ_cartesian_coordinates_format.html) | **元素与笛卡尔坐标** | — | **多帧构型** | 严格为元素／原子序数与三个有限 Å 坐标；多帧原子数及元素顺序须相同，仅离散切帧。不支持 extxyz、额外列、晶胞/PBC 或隐式能量。 |

[完整中英文格式参考](https://notes.psiqaq.cn/QCBlender/formats/)

<details>
<summary>专用分析结果导入协议</summary>

| 格式／协议 | 文件直接存储的数据 | 派生场／结果 | 条件与限制 |
| --- | --- | --- | --- |
| [IGMH／IRI 配对 Cube](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/EXTERNAL_ANALYSIS_IMPORT.md)<br>[`two .cube/.cub`](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/EXTERNAL_ANALYSIS_IMPORT.md) | **外部 δg 或 IRI 标量场**; **外部 sign(λ₂)ρ 着色场** | — | 要求静态参考、相同原子顺序、构型与网格；分量／片段身份由用户声明而非软件推导。 |
| [ETS-NOCV 通道 Cube](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/EXTERNAL_ANALYSIS_IMPORT.md)<br>[`.cube/.cub + pair table`](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/EXTERNAL_ANALYSIS_IMPORT.md) | **通道形变密度 Δρₖ(r)** | — | 通道／自旋及静态参考须与 ETS-NOCV 表匹配；不是 NTO 导入器。 |
| [ESP 极值 PDB 变体](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py)<br>[`.pdb`](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py) | **ESP 极值位置、类型与数值** | — | 生成器以 C/O 标签标记极大／极小点，并借用 B-factor 栏存储 ESP；不采用普通 PDB 温度因子的语义。 |
| [QTAIM 临界点／路径 PDB 变体](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py)<br>[`CPs.pdb`](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py) / [`paths.pdb`](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py) | **临界点位置／类型与已采样拓扑路径** | — | 使用专用临界点标签与路径分组；此入口不代表支持普通蛋白质、残基和晶体模型。 |
| [QTAIM 性质文本变体](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py)<br>[`CPprop.txt`](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py) | **已输出的临界点性质记录** | — | 读取已知临界点编号对应的键值记录；数值标签不保证所有单位和理论定义均已归一化。 |
| [ESP 面积分布表变体](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py)<br>[`.txt`](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py) | **ESP 区间、表面积与百分比** | — | 要求识别 Center/Area 表头及有效分箱；不是通用 TXT 解析器，也不重新计算表面。 |
| [Gaussian 输出中的 NBO 块](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/EXTERNAL_ANALYSIS_IMPORT.md)<br>[`Gaussian .log/.out`](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/EXTERNAL_ANALYSIS_IMPORT.md) | **NBO 占据数、能量与原子／类型身份**; **给体—受体二阶稳定化能 E(2)** | — | 须显式选择 Gaussian 计算段及 NBO 块；NBO 编号不是正则分子轨道索引。 |
| [有序 IRC FCHK 清单](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/EXTERNAL_ANALYSIS_IMPORT.md)<br>[`.csv + .fchk/.fch`](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/EXTERNAL_ANALYSIS_IMPORT.md) | **有序 IRC 构型与逐步能量** | — | UTF-8，step,fchk 两列；步号从 1 连续，文件唯一。清单引用数据，本身不保存波函数。 |
| [Mayer 文本与步序清单](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py)<br>[`.txt + .csv`](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py) | **Mayer 键级与逐步变化** | — | 读取已识别的 Mayer 文本块；step,mayer_output 清单须与 IRC 步序及原子对集合匹配。 |
| [ETS-NOCV 通道表变体](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py)<br>[`.txt`](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py) | **通道能量、NOCV 本征值与轨道能量** | — | 要求已识别的 Pair/Energy/Orbital 表、显式自旋和能量单位；拒绝占位或冲突记录。 |
| [Gaussian CSGT／AICD 来源包](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/aicd.py)<br>[`JSON declaration + tensor dump + input + log`](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/aicd.py) | **采样电流响应张量与积分权重** | **AICD 各向异性与选定磁场方向响应矢量** | 限闭壳层单重态、固定匹配构型，并核对 CSGT 路由与张量来源。有限网格重映射用于显示，不重新求解量子响应。 |
| [表面距离投影变体](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md)<br>[`three-column data + scan declaration/log`](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md) | **二维表面距离采样与有效性状态** | — | 二维深度图，不是三维体数据；要求未缩放 Å 输入、已定向静态参考，并保留有效／未命中／未知三态。 |

</details>

<details>
<summary>外部转换路径</summary>

| 格式／协议 | 文件直接存储的数据 | 派生场／结果 | 条件与限制 |
| --- | --- | --- | --- |
| [Gaussian 二进制检查点（仅转换路径）](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_formchk.htm)<br>[`.chk`](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_formchk.htm) | 构型与检查点波函数／性质记录 | — | 先在外部使用 Gaussian formchk 生成 FCHK，再导入；审阅入口不直接读取 CHK，也不自动调用 formchk。 |

</details>

<details>
<summary>结果导出</summary>

| 格式／协议 | 文件直接存储的数据 | 派生场／结果 | 条件与限制 |
| --- | --- | --- | --- |
| [科学 CSV 与元数据导出](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/data_export.py)<br>[`.csv + metadata.json`](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/data_export.py) | **IR、优化、IRC、Mayer、剖面、配对体素、ESP 面积、投影与 AICD 数据表** | — | 列模式按输出类型定义；不是 FCHK/Cube 回写，也不是通用 CSV 导入。视图摘要另导出 Markdown 与 metadata.json。 |

</details>

<details>
<summary>工程持久化</summary>

| 格式／协议 | 文件直接存储的数据 | 派生场／结果 | 条件与限制 |
| --- | --- | --- | --- |
| [QCBlender 工程配套文件](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/README.md)<br>[`.blend + .qcdata/`](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/README.md) | **场景、缓存数组与来源信息** | — | 场景与科学数组／来源分别存储，必须一同移动。这是工程持久化，不是新的通用量子化学交换格式；原计算输出须另行归档。 |

</details>

<details>
<summary>候选格式：尚未实现</summary>

P1/P2/P3 是本次调研的建议优先级，不是已接受的里程碑或发布日期；所有候选导入器均尚未支持。

| 格式／协议 | 文件直接存储的数据 | 派生场／结果 | 条件与限制 |
| --- | --- | --- | --- |
| [Molden](https://www.theochem.ru.nl/molden/molden_format.html)<br>[`.molden`](https://www.theochem.ru.nl/molden/molden_format.html) / [`.molden.input`](https://www.theochem.ru.nl/molden/molden_format.html) | 原子坐标; 基函数／原始函数、轨道系数与占据数; 可选模式、频率及 IR/Raman 强度 | 由完整且受支持记录求得的轨道与密度场 | P1 · 优先接入高斯基组／轨道交换；逐生成器验证球谐／笛卡尔顺序及归一化；可选振动段另行验收。 |
| [ORCA JSON（orca_2json）](https://www.faccts.de/docs/orca/6.1/manual/contents/utilitiesvisualization/orca_2json.html)<br>[`.json`](https://www.faccts.de/docs/orca/6.1/manual/contents/utilitiesvisualization/orca_2json.html) | 原子坐标; 基函数／原始函数、轨道系数与占据数; 可选密度矩阵与积分 | 由完整且受支持记录求得的轨道与密度场 | P1 · 优先采用有版本文档的模式，而非逆向 GBW；密度依赖导出输入与设置，不能把任意 JSON 当 ORCA 数据。 |
| [ORCA 输出](https://www.faccts.de/docs/orca/6.1/manual/contents/quickstartguide/running.html)<br>[`.out`](https://www.faccts.de/docs/orca/6.1/manual/contents/quickstartguide/running.html) / [`.log`](https://www.faccts.de/docs/orca/6.1/manual/contents/quickstartguide/running.html) | 原子坐标与优化构型; 已打印能量、电荷与振动结果 | — | P1 · 需要程序识别和新适配器；改名为 .log 不会使 ORCA 输出变成 Gaussian 文件。先接构型、能量与振动记录。 |
| [Multiwfn MWFN](https://www.cambridge.org/engage/chemrxiv/article-details/62d2a74c468933e3ac5b49aa)<br>[`.mwfn`](https://www.cambridge.org/engage/chemrxiv/article-details/62d2a74c468933e3ac5b49aa) | 原子坐标; 基函数／原始函数、轨道系数与占据数 | 由完整且受支持记录求得的轨道与密度场 | P1 · 适合收缩基组交换；实现前复核生成器当前规范及自旋／矩阵约定。导入 MWFN 不代表执行全部 Multiwfn 分析。 |
| [AIM WFX](https://aim.tkgristmill.com/wfxformat.html)<br>[`.wfx`](https://aim.tkgristmill.com/wfxformat.html) | 原子坐标; 原始高斯函数、轨道系数与占据数; 可选附加电子密度函数 EDF | 由完整且受支持记录求得的轨道与密度场 | P2 · 类似 XML 但并非合法 XML；须明确 EDF/ECP、自旋与分数占据策略；一阶信息不是完整多电子波函数。 |
| [AIM WFN](https://iodata.readthedocs.io/en/latest/_modules/iodata/formats/wfn.html)<br>[`.wfn`](https://iodata.readthedocs.io/en/latest/_modules/iodata/formats/wfn.html) | 原子坐标; 原始高斯函数、轨道系数与占据数 | 由完整且受支持记录求得的轨道与密度场 | P2 · 采用解收缩原始函数展开；不保证虚轨道与自旋信息。仅有占据轨道时不能承诺 LUMO 显示。 |
| [ORCA Hessian／频率文件](https://www.faccts.de/docs/orca/6.1/manual/contents/structurereactivity/frequencies.html)<br>[`.hess`](https://www.faccts.de/docs/orca/6.1/manual/contents/structurereactivity/frequencies.html) | 原子与坐标; Hessian、频率与简正模式 | — | P2 · 采用独立振动数据契约及单位；可选段取决于计算。 |
| [扩展 XYZ（libAtoms 变体）](https://github.com/libAtoms/extxyz)<br>[`.xyz`](https://github.com/libAtoms/extxyz) / [`.extxyz`](https://github.com/libAtoms/extxyz) | 原子坐标与多帧构型; 晶格与周期边界标记; 力、电荷等命名原子性质及帧元数据 | — | P2 · 须与标准 XYZ 使用独立解析器；晶胞/PBC、附加性质与力／能量单位须明确约定。 |
| [APBS OpenDX 标量变体](https://apbs.readthedocs.io/en/latest/formats/opendx.html)<br>[`.dx`](https://apbs.readthedocs.io/en/latest/formats/opendx.html) | 已采样的势或其他已声明标量场 | — | P2 · 适合外部标量势数据；须保留生成器单位及 origin/delta 顺序；不推定支持所有 OpenDX 类型。 |
| [VTK ImageData](https://docs.vtk.org/en/latest/vtk_file_formats/vtkxml_file_format.html)<br>[`.vti`](https://docs.vtk.org/en/latest/vtk_file_formats/vtkxml_file_format.html) | 命名标量网格（声明后可表示密度等）; 命名矢量或张量数组 | — | P2 · 通用结构化数组；物理量及单位由应用元数据定义，.vti 后缀并不保证。须区分点数据与单元数据。 |
| [ORCA 二进制波函数](https://www.faccts.de/docs/orca/6.1/manual/contents/quickstartguide/running.html)<br>[`.gbw`](https://www.faccts.de/docs/orca/6.1/manual/contents/quickstartguide/running.html) | 原子坐标; 基函数／原始函数、轨道系数与占据数 | — | P3 · 初期优先外部 orca_2json／orca_2mkl 转换；直接读取须验证各版本二进制布局。可读转换后的 Cube 不等于可读 GBW。 |
| [VASP CHGCAR／CHG](https://vasp.at/wiki/CHGCAR)<br>[`CHGCAR`](https://vasp.at/wiki/CHGCAR) / [`CHG`](https://vasp.at/wiki/CHGCAR) | 周期结构与晶格; 电荷密度与磁化网格记录 | — | P3 · 依赖周期晶胞模型、VASP 归一化和自旋数据块处理；把数值写入 Cube 不能自动解决这些语义。 |
| [VASP LOCPOT](https://vasp.at/wiki/LOCPOT)<br>[`LOCPOT`](https://vasp.at/wiki/LOCPOT) | 周期局域势网格 | — | P3 · 须保留生成选项与势能参考；局域有效势不必然等同于静电势。 |
| [VASP ELFCAR](https://vasp.at/wiki/ELFCAR)<br>[`ELFCAR`](https://vasp.at/wiki/ELFCAR) | 电子定域化函数 ELF | — | P3 · 周期 ELF 网格，不是密度或轨道振幅；保留晶胞与自旋约定。 |

</details>
