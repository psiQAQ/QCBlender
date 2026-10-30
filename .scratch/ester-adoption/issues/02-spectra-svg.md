# 光谱与有限SVG图型

Triage: ready-for-agent
Status: resolved
Blocked by: none

## Goal

独立实现IR/Raman及Gaussian Raman读取、有限SVG图型和科学单测。依共享契约，不修改共享入口。

## Spec

遵循 [实施规格](../spec.md)，只改领取时约定文件；验收以真实输入、定向测试及适用产品验证为准，不将部分实现标为完成。

## Answer

2026-10-31 implement_spectra 已领取；独立实现 spectroscopy、gaussian_raman、scientific_svg 与对应定向测试，主 Agent 负责共享入口和最终 GUI 验证。

已实现并完成本子任务的独立科学核心及公共接口复验：
- `qcblender/spectroscopy.py`：`spectrum(data, kind, parameters=None)`、Gaussian/Lorentzian 单位面积核、原频率非共振 Stokes 权重、`spectrum_result_set`。显式频率/活性单位和静态响应证据；原始频率、源模式编号、缺失及虚频不丢失。默认参数遵循 spec。
- `qcblender/gaussian_raman.py`：`attach_gaussian_raman(data,path,job_index=None)`、原始活性及 P/U 去偏振比、来源 SHA-256/计算段/行号、静态 W=0 证据；完整数组或逐项 None 记录；`raman_result_set`。
- `qcblender/scientific_svg.py`：XML 安全的线、棒、柱、能级图；科学坐标轴、单位、刻度、图例、缺失曲线断开；不依赖绘图库。
- `qcblender/plot_data.py`：光谱 CSV/图适配、已有 IRC/Mayer/空间取样/ESP/ALIE/轨道能级，以及统一结果表的显式坐标列贡献图适配。

Passed（实际运行）：Blender 5.1.1 Python 3.13＋主仓库 `modules/science`，三个定向测试模块最终共 24 项，0 failure/error/skip。命令使用 `python -m tools.dev_workflow --run-dir .tmp/runs/ester-spectra check --site D:/workspace/QCBlender/modules/science --module test_spectroscopy --module test_gaussian_raman --module test_scientific_svg --name spectra`；最终执行已含公共接口 `ecba0f7`，精确源码/输入/环境摘要见收据。

权威证据入口：`validation/agent/reports/2026-10-31/ester-spectra/signed-ir/`（Git 忽略）；`spectra.json`、`spectra-tests.json`、`spectra.log` 为最终 24 项收据，`previous-*` 为相关修改前收据，`sha256.json` 为保全文件摘要。`P02/` 保全最终 IR/Raman 的 SVG、curve.csv、peaks.csv、metadata.json，`P04/` 为最终含虚频负轴的 IR 产物。父目录中的 21 项收据和首次提交 `d0f9870` 对应的 `real-p02/` 全部原样保留；原 `.tmp/runs/ester-spectra` 也保留，没有清理或覆盖旧收据。主 Agent 移除工作树前须将整个本报告目录保全至主仓库同路径。

Passed（公共边界）：真实 P02 的 `raman_result_set` 与 IR/Raman `spectrum_result_set` 均通过 `make_result_set` 和附加后的 `Dataset.validate`；缺失原始活性/去偏振比保持 None 与原因；非有限谱权重、重复模式行 ID 被拒绝。重叠的同一 Raman 字段明确失败，不从多个响应随意选择一条。

Passed（真实 P02）：第二计算段（`job_index=1`）频率 2170.0464/4139.9847/4391.0503 cm^-1，Raman 活性 9.2669/47.8203/21.5551 angstrom^4/amu；P 去偏振比 0.7246/0.1791/0.7500，U 为 0.8403/0.3038/0.8571；来源行 1920/1924–1926 及 SHA-256 绑定。IR/Raman 的 CSV 与 SVG XML 实际生成并核对。单位面积、半峰全宽、原频率权重、显示缩放分离、缺失/虚频与原生 ORCA 模式编号均有定向证据。

Passed（真实 P04＋类别边界）：TS 最后频率计算段的 -48.1468 cm^-1 模式和 189.8659 km/mol 原始 IR 强度在负轴参与展宽，默认范围覆盖它，峰表/统一表保留 `imaginary=True`，图题说明负频表示虚频；零频排除，Raman 虚频仍不做 Stokes 换算。类别贡献图允许类别列单位为空，但仍要求 y 贡献单位；普通数值 x 列仍须明确单位。

Failed（已纠正并复验）：首轮测试误以 P02 第一计算段为频率段，造成无 Raman 数组与错误负例预期；真实日志有独立优化/频率两段。修正测试选择为第二段，保留优化段不伪造 Raman 的测试。原失败收据由 dev_workflow 的 previous 文件保留。

P04 新增真实测试首轮选择含多个构型的前段，该段现有读取器按明确的几何关联规则不提供 modes；测试改选日志最后独立频率段后通过，没有放松读取器或科学前提。此失败及修复后的收据也保留。

Not Run（本子任务授权范围外）：Blender GUI、二维图视觉核对、整包安装与独立科研人工验收由主 Agent 的最终产品阶段完成；本任务 resolved 仅表示独立模块、真实科学输入及公共接口边界已验收，不表示最终产品与人工验收完成。

接入说明：Gaussian `read_log` 成功后调用 `attach_gaussian_raman(data,path)`，默认跟随 `selected_job`，要求 Dataset 来源 SHA-256 完全一致；可将 `raman_result_set(data)` 放入 `metadata.result_sets`。导出时调用 `spectrum(data,'ir'/'raman',parameters)`，使用 `spectrum_csv` 的峰表/曲线两个快照和结果参数 JSON，`render_svg(spectrum_plot(result))` 生成二维图。其它统一表按 `result_set_plot(table,x_key,y_key,kind='bar'/'line'/'levels',categorical=...)` 显式选列，不推断单位/归一化。ORCA 原生模式编号通过 `modes.source_numbers` 或 `mode_source_numbers` 保留；`raman_response` 必须以 `static` 开头才进行非共振换算，未知/动态响应只保留原始表。

Raman 换算的一手参考：[ORCA 6.1.1 Manual §5.18.4](https://orca-manual.mpi-muelheim.mpg.de/contents/spectroscopyproperties/vibrations.html#raman-spectra)，2026-10-31 查阅；省略所有模式共用常数，不冒称绝对散射截面。

## Comments

2026-10-31 用户已批准实施及本地分阶段并行提交/快进整合/归档；不新增依赖，不远端发布。

