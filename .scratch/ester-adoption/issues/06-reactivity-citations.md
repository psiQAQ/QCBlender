# FMO与引用

Triage: ready-for-agent
Status: resolved
Blocked by: 01, 03

## Goal

在已有轨道和组成上计算标明近似的全局/局部FMO；按真实工程证据导出核对清单与BibTeX/RIS。

## Spec

遵循 [实施规格](../spec.md)，只改领取时约定文件；验收以真实输入、定向测试及适用产品验证为准，不将部分实现标为完成。

## Answer

Passed：全局/局部 FMO 与来源引用导出已接入结果浏览；真实 P03 与不适用输入定向验证、GUI FMO 对话框复验完成。候选/未知引用及冻结轨道近似边界保留。

- `qcblender/reactivity.py`：`canonical_fchk_evidence(fchk_path, log_path=None)` 核对原生 SP 受限 SCF 路由、无轨道替换请求、同伴 Gaussian 正常终止和全部 SCF eigenvalue 列表；无同伴日志仅 candidate。证据绑定 FCHK SHA-256、原始能量和系数矩阵规范化 SHA-256；当前数组/电子占据不匹配时拒绝。
- `assess_fmo(data, canonical_evidence=...)` 返回 available/unavailable 和具体理由；开壳层、非 2/0 占据、分数占据、缺完整前线、前线简并、非正能隙、电子数不闭合或源身份变化均不计算普通标量。简并阈值默认 `1e-5 hartree`，不会任取一个简并轨道。
- `composition_run_evidence(run_json)` 验证成功 Multiwfn 收据；`fmo_analysis(data, canonical_evidence=..., composition_sets=..., composition_receipt=...)` 返回独立 Dataset/result_sets。全局严格使用规格公式及 `eta=I-A` 约定；保留负轨道亲和能，不将其宣称为稳定负离子证据；NNu 明确不可用。局部要求同源 FCHK 输入 SHA、原生 MO 输出 SHA、原子/构型及 MO 自旋/编号/能量/占据一致；从原生 Hirshfeld 百分比除 100 得 f−/f+/f0/dual，不再次归一化，保留原生组成积分及归一化诊断。局部证据不足仅关闭局部，全局仍可用。
- `qcblender/citations.py` 与 `citations_registry.json`：精简 22 条文献登记，按当前 Dataset 的实际 source/parser、result_sets、analysis 和已求值 field.backend 建立核对单，不读取已安装库清单推断使用。分别保留 usage_status 和 bibliography_status；verified/candidate/unmapped 不是科研签署。出版社或官方 IOData/GBasis/cclib/ORCA 引用说明已实际核对，核对日期和直接来源见登记表。Gaussian16/Multiwfn2024/ADCH/ALIE 的独立原始网站核对受 403/502/超时等影响，明确 candidate，不把访问失败记 Passed；Wiberg-Lowdin 的历史索引映射也保留 candidate 限制。未有可靠映射的方法、基组、数值积分算法明确 unmapped，不编 DOI。
- `citation_checklist(datasets)` 与 `citation_bundle(checklist, include_candidates=False)` 返回 JSON/核对文本/BibTeX/RIS 文件内容供主 Agent 的 data_export 接入，无方法学草稿、外发或隐式写文件。BibTeX/RIS 默认仅 verified，候选仍完整列于核对单，显式选项可包含候选并保留状态备注。
- Passed（真实原生输入＋定向单元）：P03 `RHF/6-31G(d)` FCHK/原生 Gaussian log/新 Hirshfeld MO log/运行收据；全局公式、每个原子局部数值逐值、P01 UHF 实际拒绝、占据/简并/源改变拒绝、局部缺证据降级、结果 Dataset 保存重读、实际小网格字段 backend 引用、候选/未知引用和四种导出。Blender 5.1 随带 Python 3.13＋既有 `D:/workspace/QCBlender/modules/science`，`tools.dev_workflow` 执行 `test_reactivity`/`test_citations` 共 14 项，0 failures/errors/skips。收据 `.tmp/runs/ester-reactivity/check-source-identity/checks-tests.json`，源码和测试身份见同目录 `checks.json`。
- Not Run：Blender GUI、共享 worker/导出按钮接入、最终安装、工程完整原始证据资产打包与冷重开、独立人工科研验收；由主任务串行完成。worker 应用 `preserve_evidence` 保全 FCHK、Gaussian log、MO log、MO run.json，构建时需包含 `qcblender/citations_registry.json`。

## Comments

2026-10-31 用户已批准实施及本地分阶段并行提交/快进整合/归档；不新增依赖，不远端发布。

2026-10-31 01/03 已 resolved 后领取06。检查实际 P03 FCHK 时发现03样例 manifest 的方法曾误写 B3LYP，已立即交主 Agent 纠正03生成器/manifest；本任务始终使用实际 RHF 源身份。未改原始输入，未新 QM、未安装依赖、未启动 Blender，旧 external 失败日志和报告未清理。


2026-10-31 主 Agent 最终验收：Passed：全局/局部 FMO 与来源引用导出已接入结果浏览；真实 P03 与不适用输入定向验证、GUI FMO 对话框复验完成。候选/未知引用及冻结轨道近似边界保留。 证据统一见[本批验收](../../../../validation/agent/acceptance/ester-adoption.md)。独立人工科研签署与发布未执行。
