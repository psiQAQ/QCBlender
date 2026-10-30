# 外部分析与真实Multiwfn样例

Triage: ready-for-agent
Status: resolved
Blocked by: none

## Goal

ESP/区域、IGMH积分贡献、电荷/静态键级/MO组成、Bader、ALIE/RDG所需原生解析和真实样例。

## Spec

遵循 [实施规格](../spec.md)，只改领取时约定文件；验收以真实输入、定向测试及适用产品验证为准，不将部分实现标为完成。

## Answer

科学模块与真实样例已完成。主 Agent 更新公共接口后复跑12项原生分析测试通过（.tmp/runs/ester-external/interop/checks.json），本任务科学解析与样例范围 resolved；共享UI/worker接入及实际产品验收仍在07/10，不转写为已通过。

- 实现：`qcblender/quantitative_analysis.py`，提供原生 Multiwfn 电荷、完整静态键矩阵、MO 组成、ESP 整体/原子/片段、IGMH、Bader、表面积分布、完整表面顶点和 ALIE/RDG 成对场导入，以及显式通用原子/键级 CSV 入口。结果集保留单位、静态参考、来源 SHA-256、原文证据、原始积分/归一化及缺值原因；不混入 charges 或 IRC-Mayer。
- 生成与来源：`tools/generate_analysis_samples.py`；`validation/shared/data/public/analysis-v1/manifest.json` 和 README 是本子任务科学样例身份及质量的权威入口。公开 63 个必要原生输出/收据约 12.1 MB，输入引用 P03 FCHK，不重复保存；源数据与派生结果分开。原生程序 2026.9.20 启动及各运行 PID 已保留，未启动 Blender、未新增 Gaussian、未安装依赖。
- Passed（实际运行）：真实 Multiwfn 首批三种电荷、三种完整键级矩阵、HOMO/LUMO Hirshfeld 组成、ESP 区域、IGMH 原子/原子对、ALIE 完整场/表面、RDG 成对场、ESP/ALIE 真实面积分布。
- Passed（科学质量）：Bader 五档 0.20/0.15/0.10/0.075/0.05 Bohr；最终电子总和 20.00003892 e，最后两档最大原子积分变化 0.0009539283 e。0.002 e 原子变化及 0.001 e 电子闭合门槛均通过，外层盆体积未声称收敛。IGMH 原子对指数和与 delta-g_inter 来自不同定义，未强制闭合；每个片段原子和、原子对和使用独立原生分母。
- Passed（定向单元/真实文件）：Blender 5.1 Python 3.13 + 既有主仓库 `modules/science`；`python -m tools.dev_workflow ... check --module test_quantitative_analysis`，12 项，0 failures/errors/skips。临时执行报告 `.tmp/runs/ester-analysis/check-distribution/checks-tests.json`；可保全摘要与代码/测试 SHA-256 已写入公开 manifest。
- Not Run：Blender GUI、结果浏览/导出实际接入、工程保存冷重开与独立人工科研签署；由主任务串行整合后验收。发布、push 不在本轮范围。

## Comments

2026-10-31 用户已批准实施及本地分阶段并行提交/快进整合/归档；不新增依赖，不远端发布。

2026-10-31 implement_external：初始菜单探测中 Mulliken/MO/IGMH 各有一条输入序列提前结束；首次表面区域序列漏答局部面片导出问题，180 秒超时并仅停止本次 Popen 句柄对应的 PID 47836。失败日志留在本机任务目录，成功修正后另起目录，不覆盖或包装成科学样例。最终公开样例仅收录 returncode=0 的已核实输出。

