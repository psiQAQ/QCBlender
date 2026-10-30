# 规格与共享接口

Triage: ready-for-agent
Status: resolved
Blocked by: none

## Goal

固化已批准范围、接口和文件归属；实现通用结果表与数据保全基础，定向验证。

## Spec

遵循 [实施规格](../spec.md)，只改领取时约定文件；验收以真实输入、定向测试及适用产品验证为准，不将部分实现标为完成。

## Answer

Passed：实现通用 result_sets 契约、全量筛选/稳定排序和原值显示分离；适配已有轨道、电荷、模式、能量/热化学/偶极、ESP/AIM、NBO/NOCV和IRC/Mayer记录。新增证据资产的摘要校验、工程复制和ZIP保全，worker保存新来源原件。

2026-10-31 定向实际运行：test_result_tables 与 test_science_project 共6项通过，证据为工作树 .tmp/runs/ester-contracts/3/checks.json。覆盖原值精度、缺值排序、错误原子目标、非有限值、原件移动保全与损坏检测、长路径与归档。首次调用误选不存在的test_project已纠正；第二次额外运行的Windows路径测试含POSIX预期skip，统一入口据此报Failed，非产品断言失败，保留原记录。

Not Run：本批新增UI、最终整包和GUI由07/10处理，本任务不代签。

## Comments

2026-10-31 用户已批准实施及本地分阶段并行提交/快进整合/归档；不新增依赖，不远端发布。

