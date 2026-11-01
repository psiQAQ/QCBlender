# 文档能力、入口与科学契约同步

Triage: ready-for-agent
Status: resolved
Blocked by: 01

## Goal

按报告四同步门户、用户指南、验证、外部分析、领域定义、数据及节点契约、设计与复杂例子；清理重复入口和过时状态，保留历史身份。修正 ORCA/XYZ/evidence_assets，补齐三类导入/导出和现有功能边界。

## 验收

描述对应当前代码及实际候选；FMO、Raman、Bader、显示叠合与源关联定义一致；链接和锚点可核对，保留科学限定及未完成人工验收。

## Answer

已同步公开门户、用户指南、验证入口、领域术语、外部导入、架构和本机契约；保留已发布 Alpha、当前本地候选与历史证据的区别。三类导入/导出、ORCA、XYZ、evidence_assets、FMO/Raman/Bader/显示副本边界均按源码核对。删除 ARTIFACTS 与 CHANGELOG 各一处完全重复的旧段落，不改变历史结论。

- Passed（文档核对）：公开 5 文件 142 处本地链接及 14 个锚点；主 Agent 6 文件 32 处本地文件链接，私有引用按主检出解析；git diff --check。本机 5 文件继续 Git 忽略，已逐字节同步主检出；映射及摘要在 `.tmp/runs/review-improvements-20261101/documents/checks.json`，精确差异在同目录 `local-documents.patch`。普通权限同步在契约文件处被拒绝；获准提权后正常写入，未更改 ACL。
- Not Run：本阶段不重跑未变化的产品测试；网站与教程材料检查归阶段 03。独立人工和科研接受保持 Not Run。公开文档子提交 `8e72a87` 已快进整合。
- 实质结构调整：外部导入指南增加入口分流和定量类型表，科学定义回流领域/数据契约；架构表及数据流加入结果表、证据和静态科学图。
