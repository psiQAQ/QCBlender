Triage: ready-for-agent
Status: claimed
Blocked by: none

# 四类自有科学数据

采用 [规格](../spec.md) 的案例、方法和预算。先验收苯酚第二取向，再补齐DA双向IRC、端点及逐步Mayer、萘全电子／π磁响应和必要后处理；全部必需数据通过后进入作品预览。复用已有Gaussian/Multiwfn和有效结果，不安装依赖。私有环境信息及计算原件保留在本机忽略目录。

## Comments

2026-11-16 DA全链路通过：42个原生IRC源点单点/FCHK全部正常结束，逐点几何和能量与原路径对应；插件实际导入42步、190对原子Mayer表通过，能量最高点为第23步TS。两条成键Mayer值从约0.033，经TS约0.454，增至约0.994；端点稳定性及连接关系一并通过。权威清单为本机 `validation/shared/data/local/tutorial-rewrite/da-endo-irc/manifest.json`，同目录 `steps.csv`、`mayer.csv`、`path.xyz` 保留全部离散源点。原生Gaussian累计11133.434秒（不含刚启动的萘任务）；原始日志、checkpoint和首次失败均保留。当前串行进行萘优化/频率，之后才计算全电子及π CSGT。

2026-11-16 端点验收通过：预反应复合物和endo产物各有54个正频，最低分别为14.6814及66.6985 cm^-1；前者保留两组完整反应物，后者形成两条约1.575 Å的目标C–C键并符合endo朝向。原始日志及验收分别保存在本机 `.local/gaussian/tutorial-rewrite/da-precomplex/`、`da-cycloadduct/`。42个原生源点的串行单点/FCHK仍在运行，逐点Mayer及整条路径导入尚未验收，不将端点通过等同于DA数据完成。氢键取向已有IGMH的inter/intra/total原生场均已通过相同网格及构型关联核对，并收齐到既有 `phenol-dimer-hbond-analysis/igmh/`；复用原运行，没有重算。

2026-11-16 双向LQA续算通过：正向23点、反向20点（各含TS），均正常结束并检测到PES极小值；去除重复TS后共42个原生点，TS为第23步。目标成键距离由约3.098 Å降至1.575 Å。路径坐标、能量、反应坐标、源方向和点号保存在本机 `.local/gaussian/tutorial-rewrite/da-path-followup/native-path.json`；两端优化/频率及42点单点/FCHK输入已由该记录生成。当前进行反应物侧端点优化，尚不把IRC极小值检测当作端点频率验收。首次HPC失败与后续TS平移核对失败均保留；后者已证实是原点平移，比较时仅扣除一致平移、不改变原生坐标，原容差不变；实际复验及两项回归检查通过，工具修复在科学分支 `a282e0e`。

2026-11-16 实际续算：已取回并验收第二取向，72个频率均为正，最低6.6493 cm^-1；环面夹角38.584°、环心距4.8215 Å，与氢键取向82.853°／5.7283 Å不同。以“第二取向”表述最终结构，不沿用初始堆叠构型的名称作结论。权威清单为本机 `validation/shared/data/local/tutorial-rewrite/phenol-dimer-stacked/manifest.json`。原生Gaussian累计6925.425秒；当前已启动正向LQA，进程与命令由原控制器收据记录。科学验收使用现有my_base Python，并在sys.path末尾追加仓库modules/science；不安装依赖。

2026-11-16 批准更新：以当前规格的“先补计算、再整套预览认可、最后制作教程”为准；下方旧批次记录保留其历史身份。

独立分支 `feat/tutorial-science` 负责计算控制器和数据，主Agent维护共享索引。现有RDKit已找到，没有安装依赖；首个对硝基苯胺任务已启动并读回SCF。进程、输入和累计资源记录位于本机 `.local/gaussian/tutorial-rewrite/`。DNS曾失败，保留原记录，同一入口重试后恢复，未改网络或凭据配置。

2026-11-16 计划复核：本轮只读核对本机已有材料，不恢复远端计算。pNA 已有源数据、频率与图谱清单；氢键取向苯酚二聚体已有分析材料。第二取向尚无最终验收，DA首次IRC失败后的双向路径/端点/逐步Mayer和萘AICD仍待完成；这些是历史记录状态，不代表本轮重新检查了远端作业。

按 [逐视频输入交接](../curriculum-readiness.md) 放行已有结果。pNA原子结果与FMO另需同源分析，不把FCHK存在当作全套分析完成。01-molecule-xyz与05-igmh-iri的两取向比较保持原目标；06/17/08中单取向足够的部分不等待另一取向，12-gaussian-log使用pNA优化日志，不依赖DA。困难计算互相独立，在既定单任务12小时、累计72小时、峰值40GiB范围内按证据处理；不新增任意重试次数、不扩大计算或改案例。
