# 审阅建议改进与本地候选

更新：2026-11-06。实施范围为四份审阅报告中的现有功能 P0/P1、文档、图文教程和视频；五类 P2 科学能力只完成评估登记，见[任务规格](../../../.scratch/review-improvements-20261101/spec.md)。

## 当前候选

本地候选 5 位于 `outputs/candidates/review-improvements-20261101/5/qcblender-0.1.0.zip`，51,110,235 字节，SHA-256 `4d5a1b407e56111153ccf472ed99445d64e7180a09e377e26c05132e4b2f1c15`，产品源码为 `76e244d1f9df16a34c31fbd60f20b7dd8f39007e`。后续文档和截图提交未改变产品源码。本批只使用隔离安装，公开 Alpha 和日常 Blender 安装保持各自原身份。

原始证据已按相对目录保全到本机 `validation/agent/reports/2026-11-01/review-improvements/`，下表路径均相对此目录。`preservation/copy-mapping.json` 记录原路径、现路径和逐文件 SHA-256；原始收据中的历史路径及候选身份保持不变。

| 检查类型 | 状态与实际范围 | 证据 |
| --- | --- | --- |
| 定向测试 | **Passed**：轨道参数与资源重试、范围、结果显示、翻译、绘图、FMO 输入来源及外观/媒体逻辑 | `runs/qualification/`、`runs/display/`、`runs/i18n/`、`runs/runtime-followup/`、`subtasks/` |
| 实际 Blender 与渲染 | **Passed**：同会话着色/恢复/再着色、材质复用、源数组不变、旧节点升级、零锚定/自由中心、标签失败回滚、相机隔离；着色首尾渲染 RGB 相同 | `runs/runtime/report.json`、`runs/legacy/report.json`、`runs/render-colors/visual-check.json` |
| 完整候选与隔离安装 | **Passed**：最终候选 5 完整构建与安装；候选 3 的科学数组和布局回归保留原身份，后续改动只涉及对话框宽度和面板重绘 | `runs/build-refresh/candidate.json`、`runs/candidate5/isolated-install.json`、`runs/candidate3/smoke/report.json` |
| GUI 实际操作及观察 | **Passed（所列入口）**：着色恢复、源 MO4 参数交接、能级默认轴、FMO 编辑路径反馈、ALIE `1e-08`、标签选项、窄栏 Bader 信息、振动越框提示、关键帧和峰棒选项；最终候选 ZERO/FREE 切换立即刷新 | `runs/candidate/gui/`、`runs/candidate2/gui/`、`runs/candidate3/gui/`、`runs/candidate5/gui/` |
| 保存与新进程冷读 | **Passed**：候选 3 核对科学数组及图例/材质；候选 5 核对本批媒体工程的 5 个 QC 对象、Raman 与 IRC 显示副本绑定 | `runs/candidate3/smoke/cold-read.json`、`runs/candidate5/cold-read.json` |
| 图文教程与材料包 | **Passed**：主 SOP 与 16 专题共 126 步，10 张本轮截图；包内 493 个成员逐项核对源字节、CRC、引用与所需图片 | `runs/tutorial/captures.json`、`runs/tutorial-bundle-final.json` |
| 网站离线构建 | **Passed**：24 页、97 张教程图片、273 个许可样本成员；类型检查、2599 个内部链接/资源和 399 个公开文件摘要核对；复用既有依赖，无安装 | `runs/website/offline/build-receipt.json` |

## 交付物与限制

- 当前图文教程：`validation/human/`；本地教程包为 `outputs/tutorial/review-improvements/qcblender-tutorial-0.1.0.zip`，63,811,841 字节，SHA-256 `6a4283b6cf3f11566aa23c9c311ce382f54574d88f200aa18798b00f9ba574ae`，来源提交 `da7bca84261b680b80dc394042eb4af03a1bd22b`。最后修正了 ESP 正值色域、ALIE 零点锚定截图及教程中的可选练习；493 成员、源字节、引用与 CRC 检查 Passed。证据为报告根目录的 `final/tutorial/report.json`；上表原教程包记录保持历史身份。
- 离线网站：`outputs/website/review-improvements/`，来源提交 `da7bca8`。更新文档与截图后构建并复验 Passed，见 `final/website/final-verification.json`。首次检查发现离线输出混入旧在线缓存的扩展索引，已移除并复验；原缓存与失败记录保留，未发布本地候选。此静态产物绑定当时文档，后续 Agent 验收记录更新不会自动进入它。
- 本批自包含媒体工程：`.local/tutorial-video/_shared/projects/review-media-capture.blend` 及同名 `.qcdata`；来源与冷读见上述候选 5 记录。其他必要科学输入继续沿用原权威目录。
- 17 部视频已在 `.local/tutorial-video/` 固定目录更新为本轮修订候选；入口为 `README.md`，当前 MP4、SRT、分镜及逐片证据由 `delivery.json` 绑定。完整解码、每条字幕绑定、全部有声镜头波形、严格步骤覆盖、受影响编码画面审阅 Passed。主 SOP 补齐源轨道 4 的真实按钮交接及同会话恢复／再次着色；其他专题修正字幕遮挡、结果出现顺序、讲稿措辞与错误弹窗画面。旧失败与未演示范围保留原身份，不能据此推断本轮插件仍有同一缺陷。
- 视频替换收据为 `.local/tutorial-video/_shared/records/review-promotion.json`；本轮只清理已交付视频的可重建编码缓存，逐文件记录在同目录 `review-render-cache-cleanup.json`。必要素材、工程、科学输入和画面审阅证据保留。连续播放、实际试听、节奏及独立科研接受仍为 Not Run，技术检查通过不等于最终人工接受。

**Failed／已处理或保留限制**：GUI 验收中发现 FMO 反馈未刷新、ALIE 数值/标题和标签控件截断、ZERO/FREE 切换后面板未刷新，均已修复并复验。早期 GUI 环境与工程权限差异、首次普通保存的外部绑定失败保留原记录；改为可读输入和自包含保存后冷读通过，未更改 ACL。Blender `VFont → Node` 依赖图警告仍存在，字体替换未消除它，已撤去无效替换；实际图例输出通过不等于日志零警告。

**Failed／外部服务**：网站在线核验先遇沙箱权限限制，获准重试后 GitHub 附件读取超时。保留 `runs/website/build-receipt.json` 和 `runs/website/online-retry/build-receipt.json`，本地离线构建通过不代替真实 Release 附件核验。

**Not Run**：浏览器中文搜索与网站交互、部署、公开发布、日常安装、独立人工与科研验收。视频连续观看和实际试听另行记录，静态抽帧、字幕及波形检查不能替代它们。没有新增依赖或重新计算未变化的科学输入。

## 本地收尾

交付记录已提交并快进合入 main；三个子任务已按流程归档。集成任务工作树 `.worktrees/review-improvements-20261101` 的归档为 **Failed／权限阻塞**：`finish --apply` 枚举 `candidate/smoke`、`candidate3/smoke`、`legacy` 和 `render-colors` 中部分 `.qcdata/datasets/` 时返回 `Permission denied`，未完成全量保全。工作树和 `review/improvements-20261101` 分支原位保留，未更改 ACL、取得所有权或强制删除；当前可用交付物与 main 不受影响。具体入口见报告根目录 `archive/integration-blocker.json`。本轮 Blender 和临时 TTS 实例已退出。

2026-11-06 首次复核：技术任务已交付；当前源码已推送，格式网站已完成线上验收。集成工作树归档仍因 12 个数据目录权限拒绝而失败，继续原位保留。最新证据为 `validation/agent/reports/2026-11-06/format-support/branch-archive/blocker.json`，不覆盖上述历史失败记录或独立人工验收状态。

2026-11-06 最终归档 **Passed**：经用户授权，仅恢复 12 个目录的 ACL 继承，未更改所有者。全量 ZIP 保全通过后，普通 `git worktree remove` 返回 255，移除登记但留下目录；该失败的具体原因未确认。随后按确认清单生成并逐成员校验 62,417,406 bytes 精简包，保留 1,043 项；残留文件全部核对身份后，以不带 Force 的 PowerShell `Remove-Item` 清理，再执行 `git branch -d` 并删除被替代的全量 ZIP。现仅余 main；原注释标签仍指向 `05967bc`，当前交付物与独立人工验收状态不变。

归档与删除收据为 `validation/agent/reports/2026-11-06/format-support/branch-archive/completion.json`，精简包为同目录 `review-improvements-20261101-preserved.zip`；逐项保留／退役和删除前身份分别见 `storage-review-files.jsonl.gz`、`residual-cleanup-plan.jsonl.gz`。原权限拒绝、管理员启动取消及 Git 移除失败均保留历史记录。
