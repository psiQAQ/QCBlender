Triage: ready-for-agent
Status: pending
Blocked by: 01, 02, 03

# 论文图、封面与真实操作采集

按已就绪单元先成图再固化教材。主 Agent 串行使用 Blender；全新采集必要操作及动态片段，不拼接旧素材。记录科学来源、操作事件、原图和实际结果，保存完整工程并冷重开。前置阶段的某单元结果通过后可分批推进。

## Comments

2026-11-12：U00 新 pNA HOMO/LUMO 科研图和同源封面已用隔离候选原生 API 生成，0.15 Å 网格、3.0 Å 边距、±0.035 bohr^-3/2。可编辑工程保留两个场景与原生数据绑定；新进程冷重开数组/体积引用通过，冷渲染像素与当前论文图完全相同。图像已实际观察，单位缺字已修复；字体打包首次误含内置字体的失败日志保留。权威记录为本机 `.local/tutorial-video/00-SOP/records/pna-figure.json`，工程由该记录定位；教程图为 `validation/human/renders/U00-pna-{paper,cover}.png`。

GUI 准备时桌面已有 Python 异常框（0xc06d007f），确认没有存活 Python 进程，但两种实际点击后仍有提示。曾请求用户关闭提示；本批空白 Blender PID 74268 已按身份核对后退出，后台成图继续。现场在本机 `.local/tutorial-video/_shared/records/rewrite-capture/desktop-python-error.json`。

后续恢复：逐个确认两个顺序出现的异常窗口后，窗口列表已无该提示，原失败与恢复记录保留。U13振动三联图、封面、48帧PNG与24fps的2秒MP4已生成；新进程PID61800冷重开源模式、数组与显示参数通过，重渲染像素与论文图一致。光谱双面板由源模式复算核对；两类图件均已实际查看，五个教程图件入口见ARTIFACTS。权威记录为18-vibration与13-spectra各自的 `records/pna-figure.json`。

新GUI会话PID82124正在录制18-vibration，已实际完成新建场景、日志第2计算段导入、对象命名和模式30选择，事件由该专题 `records/rewrite-capture/events.json` 记录。滚轮未滚动列表及文件窗口关闭后的观察失败均保留，后续已分别通过实际拖动和主窗口观察继续。播放、输出与保存重开仍待本轮真实采集。
