# 构型比较、原始帧播放与图像动画输出

Triage: ready-for-agent
Status: resolved
Blocked by: 01

## Goal

实现第05组的显式原子对应刚体显示叠合/RMSD、关键帧静态同屏、XYZ原始帧播放、振动单周期/PNG序列/MP4、三维静态PNG集中导出。原始数据不变；输出后恢复场景配置；XYZ不插值、不推断真实时间。

## Ownership

独占新增 geometry_comparison.py、blender/comparison.py、blender/media_export.py、blender/trajectory_playback.py 和相应测试；可修改 blender/properties.py 的振动/模式源编号部分、blender/trajectory.py（若需）。不修改颜色/材质/标注布局、worker/统一结果表/导出/注册入口。新类auto_load发现，需持久handler时向主Agent提供注册调用。Blender执行由主Agent负责。

## Answer

当前整合与产品验收已完成，见[本批验收](../../../../validation/agent/acceptance/ester-adoption.md)。下列独立开发阶段的范围和 Not Run 保留当时身份，最终结论以上述记录为准。

### 独立开发阶段记录

2026-10-31 implement_spectra 领取：独立实现科学刚体比较、带来源的关键帧显示副本、离散 XYZ 播放与独立媒体输出；不启动 Blender，由主 Agent 串行产品验证。

已完成独立实现与纯 Python 验证，实际 Blender 验收待主 Agent，Status 保持 claimed：
- `geometry_comparison.rigid_fit`：显式完整同序或 0-based 原子对映射、proper Kabsch、无镜像、按所选原子均匀权重 RMSD（Å），线性/单原子情形明确 rotation_unique=False；只返回显示变换，不改变科学关联。
- `keyframe_plan` / `display_path_dataset`＋`blender.comparison`：原始帧及源 SHA-256/计算段/源记录保留；关键帧分别创建独立 atom mesh，几何/外观统一，显示平移/叠合不写源坐标。geometry-only Dataset 保留路径类型和原帧身份，剥离终点电荷、模式、轨道及场。副本标记 `qc_display_only=True`、`qc_comparison_snapshot`；Dataset 标记 `metadata.display_only=True`，不得作新的静态科学参考。
- `blender.trajectory_playback`：modal timer 按配置显示 fps 逐个播放原始 XYZ 帧；无插值/物理时间。停止、Escape、保存、加载及禁用清除本功能 timer，当前源帧保留；重开状态明确 stopped，不自动恢复运行。
- `blender.media_export`：复用现有相机、灯光、render engine 与 output_settings 的配置快照；集中静态 3D PNG、单周期振动 PNG 序列、原生 H.264/MP4。单周期含 N 个不同相位，无重复端帧。独立导出结束或异常后恢复尺寸、透明背景、路径、格式/编码、fps、帧范围/当前帧、注释可见性和振动控制。可选 caption；MP4 透明背景和奇数尺寸明确失败，不新增编码工具。
- `blender.properties`：`qc_mode_index` 与 `qc_mode_source_number` 分离，ORCA source_number=0 可用；列表保留原生模式号，IR 使用真实单位。

Passed（实际纯 Python 运行）：Blender 5.1.1 附带 Python 3.13＋主仓库 `modules/science`；`python -m tools.dev_workflow ... check --module test_geometry_comparison --module test_media_export` 最终 13 项，0 failure/error/skip。真实 P04 完整 53 帧 IRC 的 1/27/53 坐标与 P06 代表帧逐值核对；镜像拒绝、指定原子对应、源数组不变、源帧记录、单周期不同端相位、ORCA 模式 0、渲染失败恢复、保存/重开停止逻辑均已核对。Blender 边界的恢复/回调测试使用受控替身，不是原生 Blender 实测。新增/修改文件和 Blender 验证脚本编译检查 Passed。

证据入口（Git 忽略，整合/移除工作树前保全）：`validation/agent/reports/2026-10-31/ester-animation/`；最终 `animation.json` / `animation-tests.json` / `animation.log`；`P04-1-27-53.json`、`P06-1-2-3.json` 为真实输入的来源/坐标/显示拟合计划；`sha256.json` 为全部保全文件摘要。原 `.tmp/runs/ester-animation` 保留。

Not Run：真实 Blender 类注册、Geometry Nodes/静态副本/叠合、modal timer、PNG 渲染、原生 MP4 编码、GUI 输入/视觉、portable 保存/冷重开及独立科研人工验收；本子 Agent 按分工未启动 Blender/GUI。`tools/verify_ester_animation.py` 已提供主 Agent 的安装候选脚本（`--reference-root`、`--output-dir`、可选 `--module`；`--reopen` 核对冷重开）；脚本也明确不代替 GUI timer 与人工验收。

主 Agent 接入：注册时调用 `trajectory_playback.register_playback_handlers()`，注销前调用 `unregister_playback_handlers()`；新 classes 由 auto_load 发现。共享静态参考入口须拒绝 `metadata.display_only` / `qc_display_only`，IRC/optimization 导航须禁止修改该类固定副本；trajectory.set_frame 已阻止 `qc_comparison_snapshot`。不从叠合 RMSD 推断科研性质兼容，不新增 qc_association。

## Comments

从05按可分离文件拆分；不扩大已批准范围。

2026-10-31 主 Agent 最终验收：Passed：显示叠合/原始坐标保护、关键帧、XYZ 播放、三维 PNG 和振动 PNG/MP4 已接入；真实 P04/P06/P02、原设置恢复、GUI 和冷重开完成。MP4 完整解码 8 帧与抽帧画面复核通过。 证据统一见[本批验收](../../../../validation/agent/acceptance/ester-adoption.md)。独立人工科研签署与发布未执行。
