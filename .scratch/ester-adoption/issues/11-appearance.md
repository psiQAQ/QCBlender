# 外观与零点色带

Triage: ready-for-agent
Status: resolved
Blocked by: 01

## Goal

实现第05组的零点归中/单侧色带、分子和表面材质预设、独立vdW外壳、当前视角一次标签避让。科学参数不被预设覆盖。只做一次性避让，不随视角持续重排。

## Ownership

独占新增 appearance_presets.py、color_mapping.py、blender/appearance.py、blender/label_layout.py 及相应测试；可修改现有 blender/color_ranges.py、blender/scalars.py、blender/assets.py 的色带/图例实现以及 source_browser.py 的color_mapping检查部分。不要修改注册、共享表格、数据导出、worker或动画/叠合模块；新增UI class由auto_load发现。Blender执行由主Agent负责。

## Answer

当前整合与产品验收已完成，见[本批验收](../../../../validation/agent/acceptance/ester-adoption.md)。下列独立开发阶段的范围和 Not Run 保留当时身份，最终结论以上述记录为准。

### 独立开发阶段记录

独立实现及纯逻辑验证已完成，待主 Agent 串行 Blender/实际图像验证和共享层入口整合。

- 新增 `qcblender/color_mapping.py`：FREE 保持内部中心约束；ZERO 保留上下限、中心为零，单侧仅用对应半边。纯逻辑材质/图例共用同一数值映射。
- `blender/scalars.py` 为新图例采样实际物理区间，再使用原有两段映射；中心刻度按实际位置移动，区间外中心刻度隐藏。新增外层实际区间裁剪，不改既有 `qc.color_scalar.v2` 资产。`source_browser.color_mapping` 定向验证新裁剪链。
- 旧保存图不自动迁移；`upgrade_zero_color_mapping` 显式复制已识别图，只升级图例/裁剪分支，保持材料及原图；原图带 fake user 以便保存重开后仍可恢复。自定义/不认识的受影响连接明确拒绝。
- `appearance_presets.py` / `blender/appearance.py`：自主设计 SOFT/GLOSS/ILLUSTRATION 三个少量预设，只改粗糙度、金属度、高光/涂层参数，保留颜色/透明度/色域/等值面和源数组；对应材质仍可手动编辑。确认弹窗注明共享材料的所有视图一起变化。
- 独立 `vdw_shell` 子对象共享父原生 atom mesh，读取现有 `qc_vdw_radius`，单独 GN 球面、透明度/可见性/质量控制；不读取父已求值球面顶点，不改半径或源坐标。缺任一原子半径明确失败。该壳不包含仅显示的振动位移，来源记录写明。
- `blender/label_layout.py`：按当前场景相机实际投影/标签包围盒一次排布；无相机明确失败，无法容纳则在变更前失败；保留原子来源锚点、原有引线起点及样式，更新可编辑 offset 和引线终点，不加持续 handler。
- 新增自动发现的 Appearance and Labels 面板；未改共享注册或 ui.py。

验证：
- Passed（实际 Python 运行）：`test_appearance` + `test_color_presets` 共 14 项，0 failure/error/skip；证据 `.tmp/runs/ester-appearance/3/appearance.json`、`appearance-tests.json`。Blender 5.1 自带 Python + 主仓库 modules/science，无新增依赖。覆盖单侧正负范围、零端点、非对称 FREE、材质/图例共用映射、错误范围、预设参数边界、拥挤/已分离标签、确定性及无法容纳明确失败。
- Passed（静态）：受影响 Blender 模块与验证脚本 AST 解析，git diff --check。
- Not Run（由 root 串行）：`tests/blender_appearance_smoke.py` 提供 check_node_mapping(context)、check_atom_appearance(context,atom)、check_saved_zero_upgrade(mapped_view)、check_label_layout(context,atom)，分别检查求值 GN/图例数值、真实原子视图预设/vdW、旧保存映射、实际相机包围盒与引线。P01/P03 图像、GUI、候选安装、保存/冷重开、独立人工科研验收尚未执行，不宣称产品全 Passed。

主 Agent 接入：
- operator：appearance_preset、vdw_shell、zero_color_center、free_color_center、upgrade_zero_color_mapping、layout_labels_once；均在 qcblender 命名空间。
- 共享层列表若要显示独立壳，需把 `vdw_shell` 加入 layers.display_layers 的白名单；本任务未改归属外 layers.py。
- 共享 copy_display._check_range 的数值复制尚是 FREE 约束；复制 ZERO 范围时需主 Agent 同步 validate_range 与 qc_color_range_mode，避免把单侧 ZERO 按 FREE 拒绝。
- 任务继续 claimed，实际 Blender 与整合验收后由 root 更新 resolved。

## Comments

从05按可分离文件拆分；不扩大已批准范围。

2026-10-31 独立外观实现与14项纯逻辑/既有色带回归 Passed；未启动 Blender，未修改依赖或发布。

2026-10-31 主 Agent 最终验收：Passed：外观预设、透明 vdW 壳、零点/单侧色带和标签布局已接入；真实 P03 原生运行、GUI 与保存冷重开完成。 证据统一见[本批验收](../../../../validation/agent/acceptance/ester-adoption.md)。独立人工科研签署与发布未执行。
