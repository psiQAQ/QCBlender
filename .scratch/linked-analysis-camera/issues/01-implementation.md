Triage: ready-for-agent
Status: resolved

# 数据联动、相机展示和 IRC 导出

## 阶段

1. 共用选择 / 图表身份与浮层生命周期。
2. 振动及原子属性双向联动。
3. IRC GOTO 与曲线联动。
4. 共用相机布局及显示对象适配。
5. IRC PNG / MP4 导出。
6. 中英文 UI、SOP、定向测试、实际 Blender 验证、完整候选及隔离安装冷读。
7. 更新 `.local/tutorial-video/` 中相关教程的操作组、旁白、字幕和固定成片，记录实际验证范围。

## 验收

以 [规格](../spec.md) 和用户批准的对话计划为准。按静态、实际运行、GUI、渲染、冷读及独立人工验收分别记录 Passed / Failed / Not Run；失败和未执行不能标为完成。

## Comments

- 2026-11-07：主检出干净，仅 main；建立隔离工作树，未提交。只读盘点没有运行中的 Blender 会话。复用主仓库既有 modules 科学 / 构建环境，不安装依赖。
- 同日追加：用户授权相关教程文档及本地视频更新、Blender MCP 与 Computer Use；共用选择数据层和 Blender P02/P04 选择运行已通过，GUI 与视频制作仍待执行。

## Answer

2026-11-07：实施和本地技术交付完成。产品提交 `87dbf96`、`e262949`；完整候选、47 项定向测试、真实 Blender/MCP/Computer Use、代表性渲染和冷读结果见[验收记录](../../../validation/agent/acceptance/linked-analysis-camera.md)。SOP 及专题 07、12、13、14、16 已更新，六部固定视频与字幕已重新编码、检查并替换；本机 `.local/tutorial-video/_shared/records/linked-update.json` 定位 120 个画面状态和逐片收据。

本任务的 resolved 表示实现与技术交付，不包含独立观看、试听或科研签署。当前工具不能向模型传递连续音画，也不能执行物理 Shift+点击；原生多选逻辑已通过。main 合并、日常安装与发布仍待用户确认，工作树及必要材料保留。

同日后续：用户将人工试听要求改为 ASR 与字幕核对。六部成片的 131 个时间窗、958 条字幕已完成一次转写与差异复核；修正专题 13 的目录设置旁白、专题 14 的 Enter 提交旁白，两部固定 MP4/SRT 已重新编码并替换。新成片修订段各追加一次 ASR，全文音轨位置和三幅受影响编码画面检查 Passed。原始转写歧义保留，实际试听仍未执行但不再作为本轮门禁；总记录为本机 `.local/tutorial-video/_shared/records/linked-asr-review.md`，身份和原始清单由同目录 `linked-asr-summary.json` 定位。
