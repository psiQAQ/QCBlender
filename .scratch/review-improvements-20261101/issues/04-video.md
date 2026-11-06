# 17 部视频增量修订与交付

Triage: ready-for-agent
Status: resolved
Blocked by: 03

## Goal

先专题 03 后其他受影响专题；合并未合组碎片口播，补齐九部说明卡可编辑文字及重绘，双轨字幕/读音、三位有效数字、固定取景与页脚避让。补录功能修复影响镜头，完善当前编译/覆盖/媒体检查入口，核对全部 17 部。

## 验收

完整解码、SRT、操作组音轨波形、逐修改画面及严格步骤覆盖；连续观看、实际试听与独立科研验收分别记录，未执行不标 Passed。固定路径仅验证后替换，无新日期目录或备份。更新当前 delivery、索引和既有入口，按授权清理被替代素材。本地提交整合、归档及工作树核对完成。

## Answer

技术修订与交付已完成：17 部固定候选共 2007 镜头、474 组讲解，合计 6872.58425 秒。当前 MP4/SRT、分镜、字幕与逐片证据由 `.local/tutorial-video/delivery.json` 绑定；`_shared/records/review-promotion.json` 记录全部替换结果。

- Passed（实际编码与静态/抽帧审阅）：完整解码、每条字幕绑定、全部有声镜头波形、严格步骤覆盖及受影响编码画面。两段有前文说明的观察静音保留。
- Passed（GUI 与内容修订）：补齐源轨道 4 按钮交接、同会话恢复/再次着色、质量参数、标签、光谱和 FMO 等受影响画面；修正字幕遮挡、结果时序、制作措辞和错误弹窗截图。旧失败、未演示范围及来源保持原身份。
- Passed（交付与清理）：固定目录当前入口与索引更新；仅清理无当前引用的 `current/build` 编码缓存 9593 文件、2976387515 字节，零失败。科学输入、完整工程、当前素材和画面审阅证据保留，收据为 `_shared/records/review-render-cache-cleanup.json`。
- Not Run：连续观看、实际试听（宿主无法接收音频）、节奏、独立完整观看与科研接受。技术检查不能代替这些验收，视频仍为待人工接受候选。
- 本地改动已分阶段提交并快进合入 main，未 push、发布、安装依赖或改变日常 Blender。三个子任务已归档；集成工作树部分历史 `.qcdata/datasets` 目录返回 Permission denied，`finish --apply` 未完成全量保全，因此保留工作树与分支，不改 ACL 或强制删除。具体阻塞见 `validation/agent/reports/2026-11-01/review-improvements/archive/integration-blocker.json`。当时 Status 保持 claimed，仅集成工作树归档清理尚未完成；最终结果见下方收尾记录。

## Comments

2026-11-06：按新增授权复核，技术制作与后续字幕／旁白任务均已有交付，不增加产品回归或代签人工验收。分支与已有归档标签同指 `05967bc`，该提交已在 main；正常归档计划再次遇到 12 个 `.qcdata/datasets` 目录权限拒绝，保持 claimed。最新阻塞范围及只读权限核对见 `validation/agent/reports/2026-11-06/format-support/branch-archive/blocker.json`；未删除文件、分支或工作树，未修改 ACL／所有权。

2026-11-06 最终归档 **Passed**：经用户授权恢复 12 个目录的权限继承，并按确认的精简清单保全必要内容；残留目录及已合并分支已正常清理，Status 改为 resolved。原注释归档标签保留，当前候选、教程和视频入口不变；连续观看、实际试听和独立科研接受仍为 Not Run。

归档与删除收据为 `validation/agent/reports/2026-11-06/format-support/branch-archive/completion.json`，精简包为同目录 `review-improvements-20261101-preserved.zip`；逐项保留／退役和删除前身份分别见 `storage-review-files.jsonl.gz`、`residual-cleanup-plan.jsonl.gz`。原权限拒绝、管理员启动取消及 Git 移除失败均保留历史记录。
