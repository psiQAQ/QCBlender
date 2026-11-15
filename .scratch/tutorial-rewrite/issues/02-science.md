Triage: ready-for-agent
Status: claimed
Blocked by: none

# 四类自有科学数据

采用 [规格](../spec.md) 的案例、方法和预算。复用已有 Gaussian/Multiwfn，不安装依赖。先完成对硝基苯胺实际链路，再优先确认 DA TS；逐阶段验证源记录和教学输入。私有环境信息及计算原件位于本机忽略目录，公开输入须经过审查。

## Comments

独立分支 `feat/tutorial-science` 负责计算控制器和数据，主Agent维护共享索引。现有RDKit已找到，没有安装依赖；首个对硝基苯胺任务已启动并读回SCF。进程、输入和累计资源记录位于本机 `.local/gaussian/tutorial-rewrite/`。DNS曾失败，保留原记录，同一入口重试后恢复，未改网络或凭据配置。

2026-11-16 计划复核：本轮只读核对本机已有材料，不恢复远端计算。pNA 已有源数据、频率与图谱清单；氢键取向苯酚二聚体已有分析材料。第二取向尚无最终验收，DA首次IRC失败后的双向路径/端点/逐步Mayer和萘AICD仍待完成；这些是历史记录状态，不代表本轮重新检查了远端作业。

按 [逐视频输入交接](../curriculum-readiness.md) 放行已有结果。pNA原子结果与FMO另需同源分析，不把FCHK存在当作全套分析完成。01-molecule-xyz与05-igmh-iri的两取向比较保持原目标；06/17/08中单取向足够的部分不等待另一取向，12-gaussian-log使用pNA优化日志，不依赖DA。困难计算互相独立，在既定单任务12小时、累计72小时、峰值40GiB范围内按证据处理；不新增任意重试次数、不扩大计算或改案例。
