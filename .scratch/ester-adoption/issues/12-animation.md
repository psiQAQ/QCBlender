# 构型比较、原始帧播放与图像动画输出

Triage: ready-for-agent
Status: pending
Blocked by: 01

## Goal

实现第05组的显式原子对应刚体显示叠合/RMSD、关键帧静态同屏、XYZ原始帧播放、振动单周期/PNG序列/MP4、三维静态PNG集中导出。原始数据不变；输出后恢复场景配置；XYZ不插值、不推断真实时间。

## Ownership

独占新增 geometry_comparison.py、blender/comparison.py、blender/media_export.py、blender/trajectory_playback.py 和相应测试；可修改 blender/properties.py 的振动/模式源编号部分、blender/trajectory.py（若需）。不修改颜色/材质/标注布局、worker/统一结果表/导出/注册入口。新类auto_load发现，需持久handler时向主Agent提供注册调用。Blender执行由主Agent负责。

## Answer

尚未执行。

## Comments

从05按可分离文件拆分；不扩大已批准范围。
