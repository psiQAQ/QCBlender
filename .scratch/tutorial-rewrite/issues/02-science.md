Triage: ready-for-agent
Status: claimed
Blocked by: none

# 四类自有科学数据

采用 [规格](../spec.md) 的案例、方法和预算。先验收苯酚第二取向，再补齐DA双向IRC、端点及逐步Mayer、萘全电子／π磁响应和必要后处理；全部必需数据通过后进入作品预览。复用已有Gaussian/Multiwfn和有效结果，不安装依赖。私有环境信息及计算原件保留在本机忽略目录。

## Comments

2026-11-16 实际续算：已取回并验收第二取向，72个频率均为正，最低6.6493 cm^-1；环面夹角38.584°、环心距4.8215 Å，与氢键取向82.853°／5.7283 Å不同。以“第二取向”表述最终结构，不沿用初始堆叠构型的名称作结论。权威清单为本机 `validation/shared/data/local/tutorial-rewrite/phenol-dimer-stacked/manifest.json`。原生Gaussian累计6925.425秒；当前已启动正向LQA，进程与命令由原控制器收据记录。科学验收使用现有my_base Python，并在sys.path末尾追加仓库modules/science；不安装依赖。

2026-11-16 批准更新：以当前规格的“先补计算、再整套预览认可、最后制作教程”为准；下方旧批次记录保留其历史身份。

独立分支 `feat/tutorial-science` 负责计算控制器和数据，主Agent维护共享索引。现有RDKit已找到，没有安装依赖；首个对硝基苯胺任务已启动并读回SCF。进程、输入和累计资源记录位于本机 `.local/gaussian/tutorial-rewrite/`。DNS曾失败，保留原记录，同一入口重试后恢复，未改网络或凭据配置。

2026-11-16 计划复核：本轮只读核对本机已有材料，不恢复远端计算。pNA 已有源数据、频率与图谱清单；氢键取向苯酚二聚体已有分析材料。第二取向尚无最终验收，DA首次IRC失败后的双向路径/端点/逐步Mayer和萘AICD仍待完成；这些是历史记录状态，不代表本轮重新检查了远端作业。

按 [逐视频输入交接](../curriculum-readiness.md) 放行已有结果。pNA原子结果与FMO另需同源分析，不把FCHK存在当作全套分析完成。01-molecule-xyz与05-igmh-iri的两取向比较保持原目标；06/17/08中单取向足够的部分不等待另一取向，12-gaussian-log使用pNA优化日志，不依赖DA。困难计算互相独立，在既定单任务12小时、累计72小时、峰值40GiB范围内按证据处理；不新增任意重试次数、不扩大计算或改案例。
