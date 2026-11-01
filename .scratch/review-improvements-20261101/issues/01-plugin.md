# 插件 P0 与现有功能 P1

Triage: ready-for-agent
Status: claimed
Blocked by: none

## Goal

修复着色恢复/材质复用、轨道参数交接、能级单位、图例字体；完成切表重置、能力按钮、窄栏元数据、统一零锚定着色、FMO 预填、科学阈值输入、能级标签/峰棒、旧视图升级、标签对齐、振动取景及关键帧信息。导入按钮与翻译统一。

## 验收

定向测试复现并锁定原缺陷；P01/P03、光谱、IRC、振动和旧视图实际案例复验；最终候选完整构建、隔离安装及必要冷读在阶段 03 绑定实际包。新增 UI 通过真实操作复验。原数据、源编号、单位、原场景与有效域不被显示操作改变。

## Comments

- 规划期实际适配器复现轨道 SVG 缺单位；受控 Blender 调用中的真实 invoke/accept 复现 beta MO9 请求被交接为仅 memory_mb。字体和着色仍需 Blender 原场景回归。
- 许可清单在 Python 3.13 当前可通过，但旧验证忽略显式 license_file，应按声明验证而非声称当前必然打包失败。

## Answer

进行中；源码已整合，实际 CLI 回归继续验证，新增 UI 验收尚未完成。

- Passed（定向测试）：`qualification/`、`display/`、`i18n/` 与 `runtime-followup/`，证据位于本工作树 `.tmp/runs/review-improvements-20261101/`。这些结果对应实际源码，以下候选检查另绑定 ZIP 身份。
- Passed（Blender 5.1.1 实际 CLI）：P03 同会话 4 轮结果着色/恢复/原生电荷着色，材质、节点和对象数量稳定，求值后几何颜色属性有效，源数组不变；切表清理筛选及能量列默认值；零锚定与自由中心数值/图例；外观和标签排列；振动横竖幅、透视/正交相机复制与失败清理。见 `runtime/report.json`。
- Passed（旧工程实际运行）：当前 P03 教程工程副本的旧电荷节点清理，3 个标量视图独立升级且保留旧图，保存自包含工程；见 `legacy/report.json`。沙箱内冷读验证了迁移后数据与图例/材质绑定，见 `gui/cold-read.json`。
- 实际纠正：Blender 5.1 字体是 `Font` 输入 socket，没有报告所建议的 `text.font` 属性；替换为打包 CJK 字体仍不能消除警告，且实际渲染改变文字尺寸，因此撤去该无效替换，保留原字体。上述字体升级尝试为历史证据，不代表当前源码仍实施它。图例不再占用 `qc_annotation` 的 JSON 契约，避免标签布局解析失败。
- Failed / 上游限制：保存重开仍有 `VFont -> Node` 警告，不能声称指定字体已消除它。Blender 上游修复 `7632c28e88d52ed837881ad359d693ae04da8fc2` 将依赖节点从不存在的 `GENERIC_DATABLOCK` 改为 `PARAMETERS`；实际查阅来源为 https://projects.staging.blender.org/blender/blender/commit/7632c28e88d52ed837881ad359d693ae04da8fc2 。本批不升级 Blender 或修改其二进制，继续核对图例实际输出。
- Not Run（当前阻塞）：GUI 窗口未绘制，桌面 `python.exe - 应用程序错误` 弹窗仍存在；Computer Use 对系统错误窗口访问授权超时，已请用户手动关闭。最小场景已执行到 `GUI_READY`（PID 23132），仍未绘制；本批 GUI 均经身份核对后结束，未关闭用户工程。没有把 CLI 检查记为点击验收。

- Passed（实际渲染与 Agent 图像审阅）：`render-colors/visual-check.json` 绑定 P03 的着色/恢复/再着色三幅图，首尾 RGB 像素差为 0；原子图例默认长度 3 避免数字重叠，保留原数值小数精度。撤去字体替换后重新渲染通过。

- Passed（完整构建、隔离安装及候选实际运行/冷读）：源码提交 `d1295351f52419a74e24d86817aa9fd83bf440f9`，候选 `outputs/candidates/review-improvements-20261101/1/qcblender-0.1.0.zip`（主仓库路径），SHA-256 `4cca37a5f3511857280498c2aa2701fb72a825758a17d2202545639e4e1d2bd0`。证据为 `build/candidate.json`、`candidate/isolated-install.json`、`candidate/smoke/report.json` 和 `candidate/smoke/cold-read.json`；最后一项在新进程核对 3 个绑定视图的全部科学数组及图例/材质。阶段 03 在源码不变时复用本候选，不重复构建。
- 插件代码本地提交 `d56863d`，建议与证据记录提交 `d129535`。GUI 验收尚受阻，阶段 01 仍 claimed；阶段 02–04 按既定依赖保持 pending。本批未合入 main、未推送、未发布或修改日常安装；所有本批 Blender PID 已退出。保留集成及子任务工作树，待整体任务结束再统一归档。
