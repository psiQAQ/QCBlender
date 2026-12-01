# 数据联动、相机排版与 IRC 媒体验收

日期：2026-11-07。任务见[规格](../../../.scratch/linked-analysis-camera/spec.md)。本批使用 Windows x64、Blender 5.1.1 和现有依赖，按功能实施、实际界面及教程更新分阶段验证。

## 2026-11-07 验收时的候选身份

产品源码为 `e2629497d1ebe8712a4a725b56c66159aabfa3a6`，包含功能提交 `87dbf96` 和图表切换清除旧读数的修复。完整候选为 `outputs/candidates/linked-analysis-camera/qcblender-0.1.0.zip`，51,141,466 bytes，SHA-256 `281ca6c00d669944c7838c05ca9cce88e22c9e38f732bc91279f5b4f9067f2c6`。147 个打包源码文件与当前源码逐字节一致；构建时工作树仍有未提交教程文档，因此构建记录的 `source_dirty` 保持真实值。

候选仅安装到本批隔离配置。公开 Alpha、`current-install.json` 和日常 Blender 安装保持原身份。本地产品、教程文档与验收记录在 `feat/linked-analysis-camera`；合入 main、推送、发布和归档移除工作树均未执行。

原始收据保存在本机 `validation/agent/reports/2026-11-07/linked-analysis-camera/`，`preservation.json` 将执行路径映射到保全文件。下表中的 `execution/` 相对该目录；原报告保留执行时的路径和身份。

## 实际结果

| 检查 | 状态 | 范围与证据 |
| --- | --- | --- |
| 定向自动测试 | Passed | 47 项，0 失败、错误及跳过；选择身份、相机几何、光谱、SVG 与 i18n。`execution/runs/linked-analysis-camera/final-checks/linked-camera-final-tests.json`；已有媒体测试另在 `media-check/` |
| 原生 Blender 联动 | Passed | Gaussian P02 源模式、原子源编号、多选状态、错配拒绝、P04 PREV/GOTO、科学数组不变。图表更新清除旧悬浮值另用修复后的源码实际运行：`execution/lac/hover-source/selection.json` |
| 实际 GUI | Passed | IR/Raman 切换、源峰选择与单位；原子单选/拾取/清除；ORCA 重叠候选；IRC 点击/拖动；缩放/复位/折叠/关闭；编辑器退出清理；相机应用/恢复及撤销重做。真实 Computer Use 事件由各教程 `records/production.json` 定位，准备和断言使用本机 HTTP MCP |
| 相机与渲染 | Passed | 三种画幅、完整振动和 53 个 IRC 源步、固定相机与标签槽位、渲染可见但视口隐藏对象、曲线几何、图例像素尺寸；ESP、MO、切片、AIM、AICD、距离投影代表案例。`execution/lac/camera-regression.result.json`、`final-runtime.result.json`、`adapters-focused.result.json`；图像在 `outputs/renders/linked-analysis-camera/` |
| ORCA 源模式 | Passed | ORCA 6.1 pentane 的 45 个振动模式保留原始编号；ORCA 4 的强度单位缺失时明确拒绝生成强度谱，模式显示仍可用。`execution/lac/orca-runtime.result.json` |
| IRC PNG/MP4 | Passed | 原生三步回归含取消/失败恢复、源场景及数组不变。最终教程实例输出第 26–28 步，1920×1080、24 fps、每步 4 帧，共 3 PNG 和 12 帧 MP4；导出后仍在第 27 步。原片、metadata 和界面事件位于本机视频专题 07 的 `video/linked-irc-output/`、`records/linked-export-delivery/` |
| 完整包与隔离安装 | Passed | 包含节点资产，171 个安装文件；当前安装回执 `execution/lac/isolated-install.json`，安装源码核对 `final-installed.result.json` |
| 保存及新进程冷读 | Passed | 联动选择和配置恢复、科学数组一致、浮层/拾取不自动运行；53 步教程工程单独冷读。`execution/lac/cold-reopen.json`、`tutorial-irc-cold.json` |
| 教程文档与视频 | Passed | 更新 SOP 及 07、12、13、14、16；六部固定 MP4/SRT 完成重新编码、完整解码、字幕绑定、音轨位置和 120 个实际编码画面状态检查。当前身份及逐片证据见本机 `.local/tutorial-video/_shared/records/linked-update.json` |
| ASR 与字幕核对 | Passed | 用户以 ASR 替代本轮人工试听。六部成片一次转写覆盖 131 个时间窗、2816.341375 秒和 958 条字幕；按原 SRT 对应内容，不生成逐词时间戳。修正两处旁白与实际操作／字幕冲突后，两部固定 MP4/SRT 再次替换，两个新编码片段分别转写一次；全片音轨位置与三幅受影响编码画面通过。见本机 `_shared/records/linked-asr-review.md`、`linked-asr-summary.json` |

本轮保留了实际失败及重试：初次 i18n 注册冲突、长路径隔离配置、相机图例/曲线取景、旧悬浮读数和视频时长累计舍入问题均有后续修复与通过证据；早期适配器脚本的对象准备失败也未改写成通过。IRC 首次画面缺少合适灯光，随后用既有 QC 出图方案补齐并重新导出。不能将这些历史失败视为当前候选仍失败，也不能把准备步骤当成已录制的用户操作。

## 未执行的验收与范围

| 项目 | 状态 | 原因及影响 |
| --- | --- | --- |
| 物理 Shift+点击多选 | Not Run | 当前 Computer Use 接口不支持保持修饰键点击；原生多选逻辑已实际通过，视频明确只演示单选。真实键鼠手势仍需用户验证 |
| 修改段连续观看 | Not Run | 当前工具不能向模型传递连续音画。已检查全部新增字幕状态和动态片段首/中/尾，连续节奏没有以自动检查代签 |
| 实际试听 | Not Run | 用户已明确改用上述 ASR 与字幕核对，本轮不再以实际试听为门禁。ASR 转写、内容复核和音轨位置检查不代表已听取音色或韵律 |
| 独立完整观看与科研验收 | Not Run | 需要实际使用者独立判断；Agent 的界面操作、数字核对和渲染检查不代签 |
| 日常安装、main 合并及发布 | Not Run | 不在本批已批准范围；待用户确认后再处理。现有日常安装和线上内容不受影响 |

视频保持待验收候选身份，未将 SOP 的单行字幕试改推广到其他专题。未改动镜头复用有效缓存；教程 12 明确区分取景示例的 `0.5 Å` 与原有导出案例的 `0.35 Å`。二维分析浮层和瞬时高亮仅用于视口；可渲染的物理图例、测量和源标注仍随相机排版输出。

ASR 对照发现两处实际旁白冲突：专题 13 现改为核对并沿用已有输出目录；专题 14 现改为按回车提交筛选。其余术语、缩写、同近音字及四处数词／窗首转写歧义保留原始结果，没有将识别文本自动写回字幕。初次转写绑定修订前成片；两段修订绑定当前成片，其余 55、87 句的 WAV 身份分别与修订前索引一致，最终整片波形检查支持复用。两部当前身份由 `linked-asr-summary.json` 的 `final_delivery` 定位，旧身份记录保留历史含义。

## 本地保留

自包含测试工程现位于主仓库 `outputs/projects/linked-analysis-camera/linked-analysis.blend`，配套数据位于同名 `.qcdata/`。教程 IRC 工程位于本机 `.local/tutorial-video/archive/legacy/07-irc-mayer/projects/linked-irc.blend`，配套目录为同级的 `linked-irc.qcdata/`。

2026-12-01，确认分支尖端 `f2f941f` 已进入 `main`，随后移除工作树和本地任务分支。旧候选安装包与运行缓存已清理。保留的工程在新 Blender 5.1.1 进程中使用 QCBlender 0.1.4 冷重开，联动对象为 `orca6.1-pentane`。全部 5 个数据集均从迁移后的侧车读取，共 55 个数组。迁移核对见本机同批报告目录的 `worktree-cleanup.json`，原始执行记录保留历史路径。

本次 ASR 派生 PCM 切片已按精确清单清理，释放 90,392,312 bytes；两处原冲突音频窗口共 1,472,424 bytes 单独保留为证据。收据为本机 `_shared/records/asr-temp-cleanup.json`。ASR 与 TTS 顺序运行，本次三次启动的服务实例均已按 PID 与实例身份停止。
