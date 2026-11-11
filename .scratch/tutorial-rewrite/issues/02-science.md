Triage: ready-for-agent
Status: claimed
Blocked by: none

# 四类自有科学数据

采用 [规格](../spec.md) 的案例、方法和预算。复用已有 Gaussian/Multiwfn，不安装依赖。先完成对硝基苯胺实际链路，再优先确认 DA TS；逐阶段验证源记录和教学输入。私有环境信息及计算原件位于本机忽略目录，公开输入须经过审查。

## Comments

独立分支 `feat/tutorial-science` 负责计算控制器和数据，主Agent维护共享索引。现有RDKit已找到，没有安装依赖；首个对硝基苯胺任务已启动并读回SCF。进程、输入和累计资源记录位于本机 `.local/gaussian/tutorial-rewrite/`。DNS曾失败，保留原记录，同一入口重试后恢复，未改网络或凭据配置。
