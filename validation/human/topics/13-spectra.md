# 13. IR 与 Raman 光谱

[返回教程目录](../SOP.md#topics)

路径均相对教程材料根目录（同时含 `human/` 和 `shared/`）。先完成[安装](../SOP.md#install)。本例读取已有 Gaussian 结果，不需要重新计算频率。

> IR 强度描述模式的红外吸收强度；Raman 活性描述极化率响应，不能直接当作测得的 Raman 强度。去偏振比是散射偏振分量的比值，无量纲。

## 1. 导入 P02 频率计算段

1. 用主线的导入入口打开 `shared/data/public/gaussian-v2/P02/water_neutral_nbo_opt_freq.out`。
2. 选择第 **2** 计算段（含 `Freq` 和 `Pop=NBO`），将生成的原子对象命名为 **P02-frequency**。第 1 段是优化段，不能用它代替频率段。
3. 选中 **P02-frequency**，展开 **N 侧栏 → 科学结果（Scientific Results）**，点击 **刷新（Refresh）**。在 **结果表（Result）** 中选择 **Gaussian harmonic Raman modes**，核对三条源记录：

| 源模式 | 频率（cm^-1） | IR 强度（km/mol） | Raman 活性（angstrom^4/amu） | 去偏振比 P | 去偏振比 U |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 2170.0464 | 7.2376 | 9.2669 | 0.7246 | 0.8403 |
| 2 | 4139.9847 | 44.2869 | 47.8203 | 0.1791 | 0.3038 |
| 3 | 4391.0503 | 29.9720 | 21.5551 | 0.7500 | 0.8571 |

IR 列位于 **Vibrational modes** 表；Raman 表保留活性和两类去偏振比。模式显示及位移箭头见[专题 12](12-gaussian-log.md#step-05)。本例 RHF/STO-3G 的谐振动结果用于学习功能，不把它当作实验峰位预测。

## 2. 导出展宽后的 IR

> 半高全宽（FWHM）是在峰高一半处量得的峰宽。本功能的 Gaussian、Lorentzian 核面积均为 1，因此改变宽度会改变峰高，不改变单峰积分权重。

1. 保持 **P02-frequency** 活动，点击 **导出科学 CSV / SVG（Export Scientific CSV / SVG）**，在 **Export** 中选择 **IR 光谱（IR spectrum）**。
2. 设置 **峰线型（Line shape）=高斯（Gaussian）**、**频率缩放系数（Frequency scale）=1**、**半高全宽（FWHM）=16 cm^-1**；按[统一结果与 CSV/SVG](../SOP.md#scientific-results)选择输出位置并导出。
3. 打开本次 `qc-results-…/` 目录：`peaks.csv` 是原始峰及显示参数，`curve.csv` 是采样曲线，`plot.svg` 是静态图，`metadata.json` 保存模型与参数。
4. 再以 **洛伦兹（Lorentzian）** 导出一份，观察尾部更长的线型。比较时保持相同频率缩放和 FWHM；重叠峰的总图高度不等于单峰原始强度。

IR 的负频模式保留在负轴并标记为虚频，零频模式不参与展宽。出现负频时先查对应计算构型和源日志，不用删除负峰来表示体系已成为极小点。

## 3. 按激光与温度换算非共振 Raman

> 非共振 Stokes 模型描述静态极化率近似下、散射光频率低于入射光的 Raman 分支。本功能省略所有模式共用的比例常数，输出相对权重，不给绝对散射截面。

1. 重新打开 **导出科学 CSV / SVG（Export Scientific CSV / SVG）**，选择 **Raman 光谱（Raman spectrum）**。
2. 设置以下参数，截图保存至 `human/screenshots/P02-spectra-raman-dialog.png`。

| 参数 | 本例设置 |
| --- | --- |
| 峰线型（Line shape） | 高斯（Gaussian） |
| 频率缩放系数（Frequency scale） | 1 |
| 半高全宽（FWHM (cm^-1)） | 16 |
| 激光波长（Laser wavelength (nm)） | 532 |
| 温度（Temperature (K)） | 298.15 |

![P02 非共振 Raman 的线型、频率缩放、峰宽、激光波长与温度](../screenshots/P02-spectra-raman-dialog.png)

3. 导出后打开 `plot.svg`，与 `peaks.csv` 中的模式身份和原始活性对照。需要保留本教程成品时，将该 SVG 复制为 `human/renders/P02-raman-spectrum.svg`。

![P02 在 532 nm、298.15 K、高斯 FWHM 16 cm^-1 条件下的 Raman 静态 SVG](../renders/P02-raman-spectrum.svg)

换算权重使用未缩放频率；**频率缩放系数（Frequency scale）** 只改变显示峰位。修改缩放不应改变 `peaks.csv` 中的 Stokes 积分权重。虚频、零频及频率不低于入射激光波数的模式不做 Stokes 换算，原始记录与排除原因继续保留。缺值不补成 0；静态响应依据未知时，先导出原始活性表，不强行生成非共振谱。

本轮二维输出为 CSV＋SVG，不提供二维 PNG。三维振动的 PNG 序列与 MP4 见[专题 12 的动画输出](12-gaussian-log.md#vibration-output)。保存和缺失来源处理分别沿用[共同保存方法](../SOP.md#save)和[工程来源恢复](../SOP.md#source-recovery)。
