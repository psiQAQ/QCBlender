Triage: ready-for-agent
Status: pending
Blocked by: 01, 02, 03

# 论文图、封面与真实操作采集

按已就绪单元先成图再固化教材。主 Agent 串行使用 Blender；全新采集必要操作及动态片段，不拼接旧素材。记录科学来源、操作事件、原图和实际结果，保存完整工程并冷重开。前置阶段的某单元结果通过后可分批推进。

## Comments

2026-11-12：U00 新 pNA HOMO/LUMO 科研图和同源封面已用隔离候选原生 API 生成，0.15 Å 网格、3.0 Å 边距、±0.035 bohr^-3/2。可编辑工程保留两个场景与原生数据绑定；新进程冷重开数组/体积引用通过，冷渲染像素与当前论文图完全相同。图像已实际观察，单位缺字已修复；字体打包首次误含内置字体的失败日志保留。权威记录为本机 `.local/tutorial-video/00-SOP/records/pna-figure.json`，工程由该记录定位；教程图为 `validation/human/renders/U00-pna-{paper,cover}.png`。

GUI 准备时桌面已有 Python 异常框（0xc06d007f），确认没有存活 Python 进程，但两种实际点击均未关闭。已请求用户关闭提示；本批空白 Blender PID 74268 已按身份核对后退出，后台成图继续。现场在本机 `.local/tutorial-video/_shared/records/rewrite-capture/desktop-python-error.json`。本段不代表新 UI 采集或视频已完成。
