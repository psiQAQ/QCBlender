# 光谱与有限SVG图型

Triage: ready-for-agent
Status: claimed
Blocked by: none

## Goal

独立实现IR/Raman及Gaussian Raman读取、有限SVG图型和科学单测。依共享契约，不修改共享入口。

## Spec

遵循 [实施规格](../spec.md)，只改领取时约定文件；验收以真实输入、定向测试及适用产品验证为准，不将部分实现标为完成。

## Answer

2026-10-31 implement_spectra 已领取；独立实现 spectroscopy、gaussian_raman、scientific_svg 与对应定向测试，主 Agent 负责共享入口和最终 GUI 验证。

已实现独立核心（等待公共接口整合复验）：
- `qcblender/spectroscopy.py`：`spectrum(data, kind, parameters=None)`、Gaussian/Lorentzian 单位面积核、原频率非共振 Stokes 权重、`spectrum_result_set`。显式频率/活性单位和静态响应证据；原始频率、源模式编号、缺失及虚频不丢失。默认参数遵循 spec。
- `qcblender/gaussian_raman.py`：`attach_gaussian_raman(data,path,job_index=None)`、原始活性及 P/U 去偏振比、来源 SHA-256/计算段/行号、静态 W=0 证据；完整数组或逐项 None 记录；`raman_result_set`。
- `qcblender/scientific_svg.py`：XML 安全的线、棒、柱、能级图；科学坐标轴、单位、刻度、图例、缺失曲线断开；不依赖绘图库。
- `qcblender/plot_data.py`：光谱 CSV/图适配、已有 IRC/Mayer/空间取样/ESP/ALIE/轨道能级，以及统一结果表的显式坐标列贡献图适配。

Passed（实际运行）：Blender 5.1.1 Python 3.13＋主仓库 `modules/science`，三个定向测试模块共 19 项。命令使用 `python -m tools.dev_workflow --run-dir .tmp/runs/ester-spectra check --site D:/workspace/QCBlender/modules/science --module test_spectroscopy --module test_gaussian_raman --module test_scientific_svg --name spectra`；收据 `.tmp/runs/ester-spectra/spectra.json`，测试摘要 `spectra-tests.json`，日志 `spectra.log`。

Passed（真实 P02）：第二计算段（`job_index=1`）频率 2170.0464/4139.9847/4391.0503 cm^-1，Raman 活性 9.2669/47.8203/21.5551 angstrom^4/amu；P 去偏振比 0.7246/0.1791/0.7500，U 为 0.8403/0.3038/0.8571；来源行 1920/1924–1926 及 SHA-256 绑定。IR/Raman 的 CSV 与 SVG XML 实际生成并核对。单位面积、半峰全宽、原频率权重、显示缩放分离、缺失/虚频与原生 ORCA 模式编号均有定向证据。

Failed（已纠正并复验）：首轮测试误以 P02 第一计算段为频率段，造成无 Raman 数组与错误负例预期；真实日志有独立优化/频率两段。修正测试选择为第二段，保留优化段不伪造 Raman 的测试。原失败收据由 dev_workflow 的 previous 文件保留。

Not Run：公共 `result_tables` 构造和跨模块 Dataset 校验，等待主 Agent 串行更新任务分支；Blender GUI、二维图视觉核对、整包安装与独立科研人工验收由主 Agent 的最终产品阶段完成。本任务状态在公共接口复验前保持 claimed。

Raman 换算的一手参考：[ORCA 6.1.1 Manual §5.18.4](https://orca-manual.mpi-muelheim.mpg.de/contents/spectroscopyproperties/vibrations.html#raman-spectra)，2026-10-31 查阅；省略所有模式共用常数，不冒称绝对散射截面。

## Comments

2026-10-31 用户已批准实施及本地分阶段并行提交/快进整合/归档；不新增依赖，不远端发布。

