# 13. IR 与 Raman 光谱

[返回教程目录](../SOP.md#topics)

把对硝基苯胺的 IR 与相对 Stokes Raman 谱画在波数范围一致的两个面板中。保留原始峰棒和展宽曲线，并回到[振动专题](18-vibration.md)观察源模式 30 的原子位移。两个谱分别标明纵轴和模型参数。

## 目录

- [操作步骤](#operations)
  - [1. 导入对硝基苯胺频率计算段](#step-01)
  - [2. 导出展宽后的 IR](#step-02)
  - [3. 按激光与温度换算非共振 Raman](#step-03)
- [4. 点击谱峰联动三维模式](#step-04)
- [出图与重开](#figure-output)
- [补充练习：水分子光谱](#p02-practice)
- [附录：参数、原理与输入规范](#appendix)
  - [A1. 频率计算段与原始记录](#appendix-step-01)
  - [A2. 单位面积展宽、峰棒与显示轴](#appendix-step-02)
  - [A3. 非共振 Raman 权重与保存](#appendix-step-03)

路径均相对教程材料根目录（同时含 `human/` 和 `shared/`）。先完成[安装](../SOP.md#install)。本例读取已有 Gaussian 结果。使用仅含公开输入的材料包时，从[水分子光谱练习](#p02-practice)开始。

> IR 强度描述模式的红外吸收强度；Raman 活性描述极化率响应，不能直接当作测得的 Raman 强度。去偏振比是散射偏振分量的比值，无量纲。

<a id="operations"></a>
## 操作步骤

<a id="step-01"></a>
<a id="1-导入-p02-频率计算段"></a>
### 1. 导入对硝基苯胺频率计算段

1. 打开[振动专题的频率对象](18-vibration.md#step-01)，或导入 `shared/data/local/tutorial-rewrite/p-nitroaniline/p-nitroaniline.log` 的第 **2** 计算段，命名为 **pNA-frequency**。
2. 选中 **pNA-frequency**，展开 **N 侧栏 → 科学结果（Scientific Results）**，点击 **刷新（Refresh）**。依次查看 **Vibrational modes** 和 **Gaussian harmonic Raman modes**，核对各有 **42** 条正频模式。
3. 选择源模式 **30**，核对频率 **1413.6158 cm⁻¹**，IR 强度 **533.2506 km/mol**，Raman 活性 **452.2353 Å⁴/amu**。Raman 原始记录还包含去偏振比 P **0.3163**、U **0.4806**。需要查看原子位移时，回到[振动模式](18-vibration.md#step-02)。

<a id="step-02"></a>
### 2. 导出展宽后的 IR

详细说明见[附录 A2](#appendix-step-02)。

1. 保持 **pNA-frequency** 活动，点击 **导出科学 CSV / SVG（Export Scientific CSV / SVG）**，在 **导出（Export）** 中选择 **IR 光谱（IR spectrum）**。
2. 设置 **峰线型（Line shape）=高斯（Gaussian）**、**频率缩放系数（Frequency scale）=1**、**半高全宽（cm^-1）（FWHM (cm^-1)）=16**；保留 **显示原始峰棒（Show original peak sticks）** 与 **波数横轴降序（Descending wavenumber axis）** 为开启；按[统一结果与 CSV/SVG](../SOP.md#scientific-results)选择输出位置并导出。
3. 查看图中原始峰棒与展宽曲线，核对波数轴从高到低；峰棒标示原始峰身份与相对位置，不把峰棒高度和展宽曲线峰高视为相同单位。打开本次 `qc-results-…/` 目录：`peaks.csv` 是原始峰及显示参数，`curve.csv` 是采样曲线，`plot.svg` 是静态图，`metadata.json` 保存模型与参数。
4. 再以 **洛伦兹（Lorentzian）** 导出一份，观察尾部更长的线型。比较时保持相同频率缩放和 FWHM；重叠峰的总图高度不等于单峰原始强度。

<a id="step-03"></a>
### 3. 按激光与温度换算非共振 Raman

详细说明见[附录 A3](#appendix-step-03)。

> 非共振 Stokes 模型描述静态极化率近似下、散射光频率低于入射光的 Raman 分支。本功能省略所有模式共用的比例常数，输出相对权重，不给绝对散射截面。

1. 重新打开 **导出科学 CSV / SVG（Export Scientific CSV / SVG）**，选择 **Raman 光谱（Raman spectrum）**。
2. 设置以下参数。

| 参数 | 本例设置 |
| --- | --- |
| 峰线型（Line shape） | 高斯（Gaussian） |
| 频率缩放系数（Frequency scale） | 1 |
| 半高全宽（FWHM (cm^-1)） | 16 |
| 激光波长（Laser wavelength (nm)） | 532 |
| 温度（Temperature (K)） | 298.15 |
| 显示原始峰棒（Show original peak sticks） | 开启 |
| 波数横轴降序（Descending wavenumber axis） | 开启 |

3. 导出后打开 `plot.svg`，与 `peaks.csv` 中的模式身份和原始活性对照。源模式 30 在本例给定条件下有最大的相对 Stokes 峰棒权重，同时也是最大原始 IR 强度的源模式。展宽曲线上的总峰高还受到邻近模式叠加影响。
4. 按[共同保存方法](../SOP.md#save)保存自包含工程，保留同名 `.qcdata/`。重开后复查频率段与源模式，再用相同模型参数导出峰表比较。

二维光谱输出为 CSV＋SVG。三维振动的 PNG 序列和 MP4 见[振动输出](18-vibration.md#vibration-output)。来源缺失时按[工程来源恢复](../SOP.md#source-recovery)处理。

<a id="step-04"></a>
### 4. 点击谱峰联动三维模式

1. 选中 **pNA-frequency**，展开 **N 侧栏 → 联动分析（Linked Analysis）**，点击 **绑定当前对象（Bind Active Object）**。分析选择 **IR**，点击 **打开联动分析（Open Linked Analysis）**。
2. 在视口底部点击源模式 **30** 的峰棒，核对源频率 `1413.6158 cm^-1`。结果表的源记录与三维模式同步变化。使用[振动专题](18-vibration.md#step-02)的振幅及位移箭头观察位移差异。切换模式列表也会更新图中高亮。

3. 将分析切换为 **Raman**，保留 `532 nm`、`298.15 K`；把 **显示频率缩放（Display frequency scale）** 设为 `0.98`。悬停读数分别列出源频率、显示频率和源值；缩放只改变横轴显示峰位，不改源频率或 Raman 活性。
4. 用水平缩放、位置或图内滚轮查看局部；**复位（Reset）** 恢复完整横轴。`−` 折叠浮层，**关闭（Close）** 结束当前浮层；保存后重开不会自动恢复浮层、拾取或拖动。

曲线左轴为展宽后的强度密度，峰棒右轴为积分权重；IR 使用源积分强度，Raman 使用当前激光与温度换算的 Stokes 权重，原始 Raman 活性另列在悬停读数中。重叠峰会列出候选模式，按源编号、频率和原始强度选择，不能把合并的峰高当作单一模式。缺少强度或单位依据时显示原因，不补零。浮层及瞬时高亮仅用于交互，不进入 PNG／视频；需要二维成品仍按本页 CSV/SVG 流程导出。浮层绑定保持不变，选中辅助对象不会把它改绑到其他数据。

---

<a id="figure-output"></a>
## 出图与重开

并排保存 IR 与 Raman 的 `plot.svg`，将波数轴设成相同方向与范围。图注写明频率缩放 1、高斯 FWHM 16 cm⁻¹，Raman 图再注明 532 nm、298.15 K 及相对 Stokes 模型。每幅图随附同次导出的峰表、曲线表和 `metadata.json`。退出后重开工程，重新绑定[联动分析](#step-04)，核对源模式、峰位和位移。配套 `manifest.json`、`ir-modes.csv` 和 `raman-modes.csv` 可回查本案例的源记录和参数。

<a id="appendix"></a>
## 附录：参数、原理与输入规范

<a id="appendix-step-01"></a>
### A1. 频率计算段与原始记录

频率、IR 强度、Raman 活性及去偏振比各有物理意义和单位。主线用气相 B3LYP-D3(BJ)/def2-SVP 谐振动结果，补充练习用 RHF/STO-3G；图注应注明各自的计算方法。解释与实测峰位的差异时，还需考虑谐振近似和测量条件。

<a id="appendix-step-02"></a>
### A2. 单位面积展宽、峰棒与显示轴

> 半高全宽（FWHM）是在峰高一半处量得的峰宽。本功能的 Gaussian、Lorentzian 核面积均为 1，因此改变宽度会改变峰高，不改变单峰积分权重。

IR 的负频模式保留在负轴并标记为虚频，零频模式不参与展宽。出现负频时先查对应计算构型和源日志，不用删除负峰来表示体系已成为极小点。

峰棒使用积分强度或模型权重轴，展宽曲线纵轴还除以波数单位；两者各有标注，不能直接比较峰高。显示原始峰棒和波数轴方向只影响绘图，不改变源模式、频率或峰权重。

<a id="appendix-step-03"></a>
### A3. 非共振 Raman 权重与保存

换算权重使用未缩放频率；**频率缩放系数（Frequency scale）** 只改变显示峰位。修改缩放不应改变 `peaks.csv` 中的 Stokes 积分权重。虚频、零频及频率不低于入射激光波数的模式不做 Stokes 换算，原始记录与排除原因继续保留。缺值不补成 0；静态响应依据未知时，先导出原始活性表，不强行生成非共振谱。

二维输出为 CSV 与静态 SVG；三维振动媒体见[振动输出](18-vibration.md#vibration-output)。保存 `.blend` 与 `.qcdata/` 后，重开核对来源和模式；已导出的光谱文件另行保留。

<a id="p02-practice"></a>
### 补充练习：水分子光谱

用下列公开输入另做一组光谱。本练习沿用上述 Gaussian、FWHM、激光及温度参数。

详细说明见[附录 A1](#appendix-step-01)。

1. 用主线的导入入口打开 `shared/data/public/gaussian-v2/P02/water_neutral_nbo_opt_freq.out`。
2. 选择第 **2** 计算段（含 `Freq` 和 `Pop=NBO`），将生成的原子对象命名为 **P02-frequency**。第 1 段是优化段，不能用它代替频率段。
3. 选中 **P02-frequency**，展开 **N 侧栏 → 科学结果（Scientific Results）**，点击 **刷新（Refresh）**。在 **结果表（Result）** 中选择 **Gaussian harmonic Raman modes**，核对三条源记录：

| 源模式 | 频率（cm^-1） | IR 强度（km/mol） | Raman 活性（angstrom^4/amu） | 去偏振比 P | 去偏振比 U |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 2170.0464 | 7.2376 | 9.2669 | 0.7246 | 0.8403 |
| 2 | 4139.9847 | 44.2869 | 47.8203 | 0.1791 | 0.3038 |
| 3 | 4391.0503 | 29.9720 | 21.5551 | 0.7500 | 0.8571 |

IR 列位于 **Vibrational modes** 表；Raman 表保留活性和两类去偏振比。模式显示及位移箭头见[水分子振动练习](18-vibration.md#p02-practice)。本例 RHF/STO-3G 的谐振动结果用于学习功能，不把它当作实验峰位预测。

![水分子 Raman 的线型、缩放、峰宽、激光波长与温度](../screenshots/P02-spectra-raman-dialog.png)

![水分子在 532 nm、298.15 K、高斯 FWHM 16 cm⁻¹ 条件下的 Raman 静态 SVG](../renders/P02-raman-spectrum.svg)

水分子练习可另存 `P02-spectra-portable.blend`，保留同名 `.qcdata/`，重开复查三条模式。联动时点源模式 2 的峰棒，源频率为 `4139.9847 cm^-1`，再与结果表及三维位移对应。

![水分子谱峰、源模式和三维位移联动](../screenshots/P02-linked-spectrum.jpg)

---

[返回主流程](../SOP.md) · [ORCA 兼容性](16-orca-results.md)
