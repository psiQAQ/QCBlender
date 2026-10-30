# 外观与零点色带

Triage: ready-for-agent
Status: pending
Blocked by: 01

## Goal

实现第05组的零点归中/单侧色带、分子和表面材质预设、独立vdW外壳、当前视角一次标签避让。科学参数不被预设覆盖。只做一次性避让，不随视角持续重排。

## Ownership

独占新增 appearance_presets.py、color_mapping.py、blender/appearance.py、blender/label_layout.py 及相应测试；可修改现有 blender/color_ranges.py、blender/scalars.py、blender/assets.py 的色带/图例实现以及 source_browser.py 的color_mapping检查部分。不要修改注册、共享表格、数据导出、worker或动画/叠合模块；新增UI class由auto_load发现。Blender执行由主Agent负责。

## Answer

尚未执行。

## Comments

从05按可分离文件拆分；不扩大已批准范围。
