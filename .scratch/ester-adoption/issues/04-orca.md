# ORCA OUT/HESS

Triage: ready-for-agent
Status: resolved
Blocked by: none

## Goal

取得许可清楚真实样例，独立解析OUT/HESS，保持已验证版本与单位边界。

## Spec

遵循 [实施规格](../spec.md)，只改领取时约定文件；验收以真实输入、定向测试及适用产品验证为准，不将部分实现标为完成。

## Answer

当前整合与产品验收已完成，见[本批验收](../../../../validation/agent/acceptance/ester-adoption.md)。下列独立开发阶段的范围和 Not Run 保留当时身份，最终结论以上述记录为准。

### 独立开发阶段记录

独立模块已实现，待主 Agent 接入共享读取入口及产品界面。

- `qcblender/orca_results.py` 提供 `inspect_out(path)`、`read_out(path, job_index=0)`、`read_hess(path, out_path=None, job_index=0)`，返回现有 Dataset 原子、模式、能量、热化学、偶极、原子电荷结构；不依赖 ORCA 程序或新增依赖。
- 作业按重新启动与 `JOB NUMBER` 分段，不跨作业继承几何；失败/中断能量保留原始记录，自动能量选择为 unavailable。性质只读取最后显式几何之后的记录；能量仅声明 job 关联，不伪称逐步几何绑定。
- 原生列分块矩阵与对称标签读取、Bohr 转换、原子质量、虚频和原生模式编号保留；native 位移不再次质量加权，显示归一化单独存放。
- IR eps、Int、T²、T 分量分别保留；只有打印 km/mol 的 Int 提供 mode_ir_intensities。旧 4.0.1.2 T² 单位 unknown。现代 Raman Activity 用官方 5.0.4 手册 p299 / 6.0 §6.12.3.4 补充 angstrom^4/amu 的 unit_evidence，并保存 NumFreq + %elprop Polar1 的静态响应依据。
- 真实公开输入在 `validation/shared/data/public/orca-v1/`，原始字节与 cclib BSD-3-Clause、RMG-Py MIT 许可保留，sources.json 固定 URL/commit/SHA-256。`validation/shared/data/regression/orca/` 的 opan MIT 3.0.2 HESS 只验证旧 Raman 布局，无配对 OUT，不能称现代 HESS 验证。

验证：
- Passed（实际运行）：Blender 5.1 自带 Python 3.13 + 主仓库 modules/science，`python -m tools.dev_workflow --run-dir .tmp/runs/ester-orca/4 check --module test_orca_results --site D:/workspace/QCBlender/modules/science --name orca --scope qcblender/orca_results.py --scope tests/test_orca_results.py --scope validation/shared/data/public/orca-v1 --scope validation/shared/data/regression/orca`，16 项测试、0 failure/error/skip；收据 `.tmp/runs/ester-orca/4/orca.json`，摘要 `orca-tests.json`。主 Agent 整合时保全到最终证据目录。
- Passed（真实科学输入）：OUT 5.0.0/6.0.1 原文几何、能量、质量、IR 三物理量、Raman 活性/去偏振比、热化学与行号核对；4.0.1.2 配对所有模式矩阵逐值对照（5.1e-7）、所有频率打印精度对照（0.0051 cm^-1）、虚频 -503.235928 cm^-1。
- Passed（错误边界）：缺矩阵/缺节、缺 IR 行、未知单位/版本、原子顺序/坐标/频率不匹配、无显式几何的后续作业、不完整/失败状态、Dataset 保存重读。
- Not Run：现代 HESS 配对（缺真实输入）；GUI、候选安装、最终打包/冷重开由主 Agent 串行整合验收；独立人工科研验收未执行。

主 Agent 更新公共接口后复跑16项测试通过；收据保全到主仓库 validation/agent/reports/2026-10-31/ester-adoption/orca/5/。本任务解析与真实来源范围 resolved；共享入口和GUI产品验收在07/10继续，现代HESS与人工科研状态不变。

## Comments

2026-10-31 用户已批准实施及本地分阶段并行提交/快进整合/归档；不新增依赖，不远端发布。


2026-10-31 子 Agent 完成独立 ORCA 模块及 16 项真实输入/错误边界测试；现代 HESS 明确未验证，未安装依赖或启动 Blender。

2026-10-31 配对来源复核：能量、电荷、偶极、热化学逐性质绑定 OUT source；HESS 原生模式和光谱分别绑定 HESS source，避免配对后把 OUT 行号错归 HESS。补充断言后 16 项测试仍 Passed（批次4）。
