# 结果界面、导出和持久化整合

Triage: ready-for-agent
Status: claimed
Blocked by: 01, 02, 03, 04

## Goal

统一浏览/轨道/摘要/恢复界面，接入worker、保存、CSV/SVG和来源资产保全，定向实际验证。

## Spec

遵循 [实施规格](../spec.md)，只改领取时约定文件；验收以真实输入、定向测试及适用产品验证为准，不将部分实现标为完成。

## Answer

2026-10-31 主 Agent 领取已有科学模块的共享接入。05/06完成后再接入对应功能；本卡必须在其产品接线全部验证后才能 resolved。

已接入统一Gaussian/ORCA读取、HESS配对、Gaussian原始Raman、外部结果/ALIE/RDG worker、完整筛选CSV/SVG及参数快照、结果浏览/原子着色/定位固定、来源分组恢复。首轮31项定向测试Passed（`.tmp/runs/ester-integration/1/integration.json`，含真实P02/P03与ORCA）；产品GUI尚未执行，不据此标记完成。修正分析样例清单与重建脚本中的P03方法声明为原生RHF/6-31G(d)，数值原件未改。

## Comments

2026-10-31 用户已批准实施及本地分阶段并行提交/快进整合/归档；不新增依赖，不远端发布。

