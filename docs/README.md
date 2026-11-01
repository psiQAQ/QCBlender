# 文档索引

第一次使用从[人工教程](../validation/human/SOP.md)开始；安装包、输入和教程材料集中在 [validation](../validation/README.md)。公开文档提供使用说明、开发约定和架构决策；标记为“仅本机”的研究、历史与设计材料不包含在新的公开检出中。按候选归档的技术验收材料集中在 `validation/agent/`。使用说明描述当前仓库能力；公开 Alpha 包与后续本地候选的身份分别见[验证范围](VALIDATION.md)，不能仅按同一版本号认定功能相同。

## 当前使用与开发

| 要查什么 | 入口 |
| --- | --- |
| 界面入口与日常操作 | [用户指南](USER_GUIDE.md)；[三类导入与三类导出](USER_GUIDE.md#import-export-routing)；逐步操作见[人工教程](../validation/human/SOP.md) |
| 科学结果、光谱与反应性 | [IR/Raman 与 SVG（13）](../validation/human/topics/13-spectra.md)、[原子结果与着色（14）](../validation/human/topics/14-atomic-results.md)、[冻结前线轨道 FMO（15）](../validation/human/topics/15-fmo-reactivity.md) |
| ORCA 文本结果与 HESS | [OUT/HESS 配对及版本边界（16）](../validation/human/topics/16-orca-results.md)；不包括 `.gbw` 波函数求值 |
| 宣传与教程网站 | [网站维护与预览](../website/README.md)、GitHub Pages 方案（仅本机：`docs/research/engineering/website-github-pages.md`） |
| 文件支持、物理量及科学限制 | [支持范围](VALIDATION.md) |
| 外部分析文件要求 | 外部结果导入（仅本机：`docs/EXTERNAL_ANALYSIS_IMPORT.md`） |
| 真实案例的计算条件与重建 | 复杂案例（仅本机：`docs/COMPLEX_EXAMPLES.md`） |
| 环境、打包与同批验证 | [开发说明](DEVELOPMENT.md)、[开发问题记录](DEVELOPMENT_PITFALLS.md) |
| 当前安装包、保留工程与重建位置 | [产物入口](ARTIFACTS.md) |
| 已完成变化 | [演进记录](CHANGELOG.md) |

## 设计、规则与证据

| 内容 | 入口与用途 |
| --- | --- |
| 领域与架构 | [领域词汇](../CONTEXT.md)、架构职责（仅本机：`docs/QCBLENDER_V1_DESIGN.md`）、[单扩展 ADR](adr/0001-self-contained-extension.md) |
| 实现契约 | 科学数据（仅本机：`docs/specs/qc-data-contract.md`）、几何节点（仅本机：`docs/specs/geometry-nodes.md`） |
| 研究依据 | 研究索引（仅本机：`docs/research/README.md`）：来源、输入语义、技术取舍和固定日期审查 |
| 技术验收 | [验收索引](../validation/agent/acceptance/README.md)：候选身份、GUI 操作登记和验证方法 |
| v1 来源与历史操作 | [v1 材料](../validation/agent/v1-acceptance/README.md)：冻结清单、来源条件、复跑记录与原截图 |
| 更早的规划与批次摘要 | 历史索引（仅本机：`docs/archive/README.md`） |
| Agent 约定 | [任务跟踪](agents/issue-tracker.md)、[分派标签](agents/triage-labels.md)、[领域文档](agents/domain.md)、[Blender 交互](agents/blender-interaction.md)、[存储维护](agents/storage-maintenance.md) |

当前操作和支持范围以本页上半部分入口为准。研究中的建议与旧候选的 Passed / Failed / Not Run 保留各自日期和范围；独立使用者操作与科研验收由实际反馈确认。
