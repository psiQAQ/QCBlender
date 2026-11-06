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
