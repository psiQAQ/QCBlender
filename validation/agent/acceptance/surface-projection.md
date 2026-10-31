# 表面距离投影适配器验收

2026-10-23。导入真实 Multiwfn 三列距离图、扫描声明和运行日志，生成独立二维 Dataset 与原生 Blender 图表。用户授权定向测试、实际 GUI、保存冷重开及通过后本地提交；AICD 继续阻塞，不推送。

## 条件与结果

产品源码 `368a4ab5cec47dd2514778a2ee7babd4114f96b9`；完整候选为 `outputs/candidates/surface-projection/build-2/qcblender-0.1.0.zip`，50,984,291 字节，SHA-256 `53b412c62fda4503ad3d1054e949ee2b7238b3aaf78978cb7037d0bd6bc4f3bf`。当前材料入口 `validation/shared/install/qcblender-0.1.0.zip` 已核对同一摘要。GUI 在隔离源码配置实际点击，最终包的 111 个 Python 源文件与已验证快照一致；重建后的资产由最终包原生案例、渲染及冷读覆盖，不宣称另做了一轮安装后 GUI 点击。

真实材料为官方 Ru 构型、Multiwfn 2026.9.20 vdW 表面、61×41 网格，负 Z 从 6 Å 扫至 −6 Å、步长 0.05 Å。源 XY 相对扫描起点，偏移为 `(−7,−6) Å`；完整输入及哈希由 `validation/shared/data/local-inputs.json` 中 `ru-vdw-20261023` 前缀定位。原始输出及独立参照的条件、连续/离散误差界见研究记录（仅本机：`docs/research/scientific-data/samples/scientific-display-reference-inventory-20261023.md#本次实际运行及数值验收`）。

| 检查 | 状态 | 范围 |
| --- | --- | --- |
| 定向测试 | Passed | 最终 21 项，零错误、失败及跳过；真实 2,501 点、乱序非方网格、重复/缺失拒绝、偏移一次、三态、CSV、静态参考及界面入口 |
| 原生 Blender 与渲染 | Passed | Blender 5.1.1；1,406 有效点、1,095 未命中；省略掩码时底值为未知。几何逐点坐标/深度/状态、61 原子投影、色表、等值线、错误参数拒绝及 2,501 行导出核对；1280×960 白底实际成图已查看 |
| 实际 GUI | Passed | 中文侧栏导入四个真实路径、属性设置 Cividis 与 −4/−3/−2 Å 等值线、撤销/编辑菜单重做、改动后取消；读取 `(0,0)` 未命中点。只读观察器记录实际操作后的值 |
| GUI 保存冷重开 | Passed | 原生便携保存后退出，新进程核对所有科学数组摘要、显示设置、等值线、点值及 `.qcdata` 内部路径一致 |
| 点值即时刷新修复 | Passed | 首轮 GUI 发现后台点值已变但面板未刷新；增加区域重绘，冷重开后实际选择 `(1,0)`，面板立即显示 X −6.766667、Y −6 Å、深度 −12 Å、未命中。侧栏视图类型中文名称同时复验 |
| 最终完整包、隔离安装及安装后冷读 | Passed | 9 个节点资产完整重建，复用 11 个锁定 wheels；134 个安装成员与精确 ZIP 一致。实际安装模块的真实导入/三态/原子投影/等值线/2,501 行导出/渲染/便携保存通过，新进程冷读两张图的科学数组、显示设置、逐点几何与读取操作一致 |
| 日常配置安装、全量回归、远端 CI | Not Run | 本批未要求；日常配置仍为此前 Mayer 候选 |
| 独立人工/科研验收、发布 | Not Run | Agent 数值核验与 Computer Use 不代替独立签署 |

原生检查脚本为 [verify_surface_projection.py](../../../tools/verify_surface_projection.py)，教程为[表面距离投影](../../human/topics/10-surface-projection.md)。本批机器结果入口为 `validation/agent/reports/2026-10-23/surface-projection/acceptance.json`，原始收据/日志/截图以同目录 `evidence-map.json` 定位；工程及 `.qcdata` 从 [ARTIFACTS](../../../docs/ARTIFACTS.md#surface-projection-20261023) 查找。

## 限制与初轮修复

### 日常配置追加验收

同日按用户追加授权，将上述精确候选安装到日常配置，明确不备份旧插件和偏好。134 个安装成员逐字节一致，日常原生真实案例 Passed；实际 Computer Use 将 Cividis 改为 Viridis、关闭等值线，并读取 `(30,20)`，面板立即显示 X `0 Å`、Y `0.5 Å`、深度 `−4.1 Å`、有效。原始科学数组保持一致。

GUI PID `82996` 操作后通过原生便携保存生成 `outputs/projects/surface-projection/daily/gui/projection-daily.blend` 及同名 `.qcdata`，正常退出；新进程 PID `24620` 使用日常安装冷读，科学数组摘要、显示设置、点值、等值线状态和配套目录内的相对引用全部 Passed。GUI 点击与原生保存分别记录，不宣称点击了保存对话框。证据入口为 `validation/agent/reports/2026-10-23/surface-projection/daily/acceptance.json`，实际截图为同目录 `runs/daily-gui/point-and-palette.png`；当前安装身份已同步。

首次沙箱原生进程无法加载 AppData 扩展，正常日常配置重试成功；GUI 初次输入拼为 `030` 被 Blender 拒绝，完整替换为 `30` 后读值成功。失败及修正记录保留，没有因此修改产品或权限。用户此前确认无需恢复原工程，本批进程均已退出。全量回归、新渲染、独立人工/科研验收和远端 CI 未重跑；不推送。

### 原实现阶段

新增教程的本地网站构建及静态链接/资源核验 Passed：18 页、1,221 个链接/资源、85 步、30 图、87 个 details；没有部署，也未追加网站浏览器验收。原始检查快照保留实际执行时的提交与文件摘要，提交和文档更新不重复运行未变化的产品测试。

本批真实科学参照覆盖上述 vdW 条件。电子密度/自由原子叠加密度声明及日志检查受支持，但未新增对应真实计算验收。任意用户结果与参考分子的同源同朝向关系须由操作者确认；轨迹、优化、IRC 动态参考明确拒绝。仅三列输入的扫描底值保持未知，不推断为未命中；等值线不跨接无效区域，原始数据不平滑或补洞。

初轮原生运行修复 Blender 5.1 字体插口 API 使用，随后增大图中文字并采用平面发光材质，使色图与图例一致。冷读日志中的 Blender `VFont -> Node` 依赖图提示保留；中文标题、轴和色标在冷读 GUI 中仍可见，未据日志提示虚报失败或静默删除记录。首次沙箱 GUI 对 Computer Use 不可见，核对并停止仅本批 PID 后改在交互桌面的隔离配置启动。未修改 ACL；用户已确认无需恢复原工程。
