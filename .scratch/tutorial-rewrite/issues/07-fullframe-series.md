Triage: ready-for-agent
Status: claimed
Blocked by: none

# 18 集教程整屏重剪与续录

本轮按 B01、A01，A04、A06，再到其余各集的顺序交付。每集开头展示本集最终成图、动态片段或安装成功界面，使用[逐集定稿的片头](../../../.local/tutorial-video/OPENINGS.md)。将片头与正文合并送 Neon high 审阅，再录制该集新增操作。按[视频制作 Skill](../../../.agents/skills/qcblender-tutorial-video/SKILL.md)使用真实整屏、真实点击和云扬男声，两版 MP4 与 SRT 共用时间线。全部通过后由最终无字幕版更新文字教程插图、时间码和网站入口。

## 交付依据

- 技术和内容验收分别记录在各集目录。保留旧公开版直到相应新版通过；B01 已认可的 93 秒安装样片单列。
- 暂停前后的原片尺寸已核对。B01 安装和诊断原片可以整屏复用；原官网镜头显示旧版本，需补录。A06、A07、S03 有原生 1080p 动态结果片段，其余可复用的终图在单集 `images/figures/`。缺少完整父窗、选择器或渲染窗口的操作重新录制。
- 截至启动时，本轮完整成片验收为 0/18。验收后在此记录各批交付，既有 18 集公开版的结论见[上轮媒体验收](05-media.md)。

## Comments

- B01 完整旁白 35 句已与两版共用的剪辑清单逐句核对。安装、启用、版本号与七项诊断已有整屏实录。0.1.4 公开下载与扩展仓库入口仍待合适的真实整屏原片。
- A01 第三轮整集审稿通过，90 句配音已落实到剪辑清单。FCHK 导入与 HOMO 设置两卷原片已完整解码，导入段十次保留的鼠标点击已按实录画面定位。排版所用起始工程已处理私有路径，待在实际排版镜头中验证刚导出的两张 PNG。
- 18 集整稿现已逐集获 Neon high 确认可录。全部 916 句云扬配音已核对音频样本数及字幕字形。A01 按实际选中的 FCHK 原子层修订到第五轮审稿，同一批口播的第六份字幕清单已避开过宽文字。各集使用版本见[配音版本表](../../../.local/tutorial-video/_shared/scripts/fullframe-voice-versions.md)。
- A01 已用同一相机实际导出白底 HOMO、LUMO，换入起始排版模板并渲染出[本轮并排图](../../../.local/tutorial-video/A01/images/figures/fullframe-complete/A01-frontier-comparison.png)。已核实两图的四个环氢位置逐像素一致。该成图的图注位于原图第 987–1021 行，结合实际字幕墨迹检查后，将此图的字幕底距设为 120 像素。科学工程、两张 PNG、打包图像的排版工程及完整配套数据已在单集目录独立保全。
- 本轮 A01 已在搬移后的单集目录完成双版导出。成片 10 分 23 秒，18,690 帧，108 个镜头、108 个真实点击圆圈、10 章、95 条字幕。两版逐帧时间和解码音轨一致；81 对同屏点击和字幕均可分辨。已从无字幕版取得 19 张带时间码的插图，逐句波形对时并从最终音轨抽查五段 ASR，连续观看及人耳试听记为未执行。科学工程在新进程打开后复核了两相阈值及相机，搬移后的排版工程重新渲染与本片科研图像素一致。[播放 A01](../../../.local/tutorial-video/A01/exports/fullframe-complete/a01.mp4) · [验收记录](../../../.local/tutorial-video/A01/exports/fullframe-complete/a01-output-qa.json)
- 当前播放入口为 [A01 修订 07](../../../.local/tutorial-video/A01/exports/fullframe-complete-07/a01.mp4)。两句新口播明确应展开「创建视图与工具」和「工程与维护」。已完成 Neon 针对性复审、两句最终音轨转写、双版重新导出，以及搬移前后时间线核对。清版画面、点击与章节时码同上一段。 [修订 07 回执](../../../.local/tutorial-video/A01/exports/fullframe-complete-07/a01-output-qa.json)
- B03 已剪入同源 FCHK 的真实导入、原子层来源、轨道预检，以及片尾的七类文件对照表。后续仍需录制点击取消及本集其他输入。
- 12 月 2 日 07:40（北京时间），Terra 在 Blender 中关闭启动画面并切入全屏。先前报告的 Windows SDK 提示来自较早的 Codex 画面。A04 [第一卷实录](../../../.local/tutorial-video/A04/video/fullframe-preview/01-import-measure.mp4)长 10 分钟，覆盖 XYZ 导入、26 个原子、三个源编号的标签和角度、距离测量。原片 07:46 的同一画面可读出 H8···O14 为 1.842 Å、O1–H8···O14 为 166.509°。源编号通过标注条目的自定义前缀添加。07:52 已开始录制成对场的导入与显示。
- [A04 中文字幕成片](../../../.local/tutorial-video/A04/exports/fullframe-complete/a04.mp4)已通过本地验收。7 分 54.8 秒，14,244 帧、130 个镜头、95 个点击、71 条字幕。两版逐帧时码和音轨一致，正式音轨波形与逐句源录音对时，实际转写 8 段；86 次点击与字幕同屏时均可辨认，14 张插图按清版原帧核对。两份随集实操工程独立冷开后复现两项测量、等值与配色。连续观看及人耳试听按约定记为未执行。[成片验收](../../../.local/tutorial-video/A04/records/fullframe-preview/final-editorial-qa.json) · [工程及科研图](../../../.local/tutorial-video/A04/ASSETS.md)
- A06 实录版 0.1.4 的 IRC 面板用「上一步」「下一步」读 1、23、42 步。连续播放使用同 42 份 FCHK 派生的多帧 XYZ，在独立场景的「XYZ 原始帧播放」中以 4 显示帧/秒播放、停止，并切回原场景读取 Mayer。原科研动画保留为独立的 12 秒结果镜头。新段已过 Neon 审稿 04。公开课程更新时，将 [XYZ 与生成脚本](../../../.local/tutorial-video/A06/inputs/fullframe-complete/)随 A06 的 `da-endo-irc/` 分发，并更新数据清单、GPL 脚本清单和课程目录的 A06 跟做入口。[42 帧来源与误差核验](../../../.local/tutorial-video/A06/records/fullframe-preview/irc-xyz-playback-input.json)
- A06 的[第一卷](../../../.local/tutorial-video/A06/records/fullframe-preview/01-editor-events.json)已录到两对 2.200 Å 的距离、同一步的 Mayer 读数和真实连续播放，停止在 25/42。[第二卷](../../../.local/tutorial-video/A06/records/fullframe-preview/02-editor-events.json)展示了自包含另存和两组 CSV、元数据。新 Blender 进程打开随集 `A06-path-playback.blend` 后，两个场景中的六个对象都能从相邻的四份科学数据读取。[便携工程与导出核验](../../../.local/tutorial-video/A06/records/fullframe-preview/capture-project-exports.json)
- B03 的 IRC 专用入口已接入 12 个本轮整屏镜头，覆盖选择清单、返回父窗补录路径和确认源步 1/42。两集的清单与 42 份波函数均逐文件相同，单集保留原片硬链接。目前 B03 已绑定 25 个镜头，另有九段仍需录制。[B03 实录清单](../../../.local/tutorial-video/B03/records/capture-map.md)
- [A06 中文字幕成片](../../../.local/tutorial-video/A06/exports/fullframe-complete-08/a06.mp4)通过本地验收，11 分 02.87 秒、19,886 帧、120 次真实点击、86 条字幕。05:00 可核对第 42 步的 Mayer 键级 0.994184，07:05 三个关键构型已分别显示。双版完整解码，22 张清版插图与时间码对应，13 段来自成片音轨的 ASR 已审阅。连续观看与人耳试听按约定记为未执行。搬移导出后逐一比对并清理了 789 个测试副本文件，独占内容 401,914,226 字节。当前通过的新版为 A01、A04、A06，共 3/18。[A06 成片验收](../../../.local/tutorial-video/A06/records/fullframe-preview/final-editorial-qa.json)
- B02 初剪发现字幕遮住弹窗「确定」，已记录失败位置，待换入完整渲染结果后复验。B04 已实录 PNG、CSV、SVG、参数摘要，以及工程在「练习」「迁移」两次自包含另存的成功提示。[B02 初剪检查](../../../.local/tutorial-video/B02/records/fullframe-preview/editorial-qa-03.json) · [B04 保存实录](../../../.local/tutorial-video/B04/records/fullframe-preview/01-editor-events.json)
- B02 修正了两个来源弹窗的字幕位置，并加入渲染完成后的眼睛和相机对照。新版 7,828 帧、4 分 20.93 秒、39 个真实点击、13 张清版插图，九段成片音轨 ASR 已核对。[B02 中文字幕版](../../../.local/tutorial-video/B02/exports/fullframe-complete-05/b02.mp4) · [验收](../../../.local/tutorial-video/B02/records/fullframe-preview/final-editorial-qa.json)
- B04 以新进程打开迁移工程，分别读回 36、37 及联动阈值，再核对实际 ZIP 中的工程和 130 个配套文件。新版 13,814 帧、7 分 40.47 秒、105 个真实点击、20 张清版插图，十二段成片音轨 ASR 已核对。两集均从搬移后的目录重编、导出，连续观看与人耳试听按约定记为未执行。通过的新整屏教程共 5/18。[B04 中文字幕版](../../../.local/tutorial-video/B04/exports/fullframe-complete-06/b04.mp4) · [验收](../../../.local/tutorial-video/B04/records/fullframe-preview/final-editorial-qa.json)
- 两个通过验收的搬移测试副本与单集目录逐文件相同，已仅清理测试目录内的 345 和 519 个文件，合计独占 146,019,468 字节。原始录屏、正式成片、工程及抽查记录仍在各自目录。
- B03 的 102 个镜头涵盖水二聚体 XYZ、FCHK 预估与真实取消、电子数密度声明、配对 HESS/OUT、IRC 和分析入口。A03 的 116 个镜头包括两份 Cube 的物理量声明、对称电势色域、斜切片与实际导出的 200 点剖面。两集都已取得第六轮 Neon 定稿回执。密度菜单中相隔两帧的两次点击已用真实源帧局部慢放，并核对两处红圈只在各自控件可见时出现。[B03 审稿](../../../.local/tutorial-video/B03/review/neon-fullframe-06.md) · [A03 审稿](../../../.local/tutorial-video/A03/review/neon-fullframe-06.md)
- A03、B03、S06 和 S04 共六份工程已分别复制到另一位置，并在独立的 Blender 进程中实开。A03 的切片和 200 点线剖面、B03 的三种分子输入、S06 的振动与红外表、S04 的节点场景均能读取相邻科学数据。[A03](../../../.local/tutorial-video/A03/records/fullframe-preview/relocated-projects.json) · [B03](../../../.local/tutorial-video/B03/records/fullframe-preview/relocated-projects.json) · [S06](../../../.local/tutorial-video/S06/records/fullframe-preview/relocated-projects.json) · [S04](../../../.local/tutorial-video/S04/records/fullframe-preview/relocated-projects.json)
- S06 已用另一个中性教学输出目录补录了实选「筛选后的结果表」和读取 HESS／OUT 来源字段。S04 已实录三条新接线、组输出重接、氧筛选与恢复；新进程重开后在副本上再次读出 8、1、0.550 和左右两种结构。两集的新版配音、双版导出和成片验收仍待完成。[S06 导出补镜](../../../.local/tutorial-video/S06/records/fullframe-preview/03-editor-events.json) · [S04 节点实录](../../../.local/tutorial-video/S04/records/fullframe-preview/01-editor-events.json) · [S04 重开](../../../.local/tutorial-video/S04/records/fullframe-preview/02-editor-events.json)
- A02 和 S02 已完成整屏实录、独立工程搬移与冷开。A02 在两种电荷方法中都保留了 N7、N8 的选取与读数，并核对同一对碳的三种键级。S02 区分输入的密度截断、生成后设定的无量纲等值，以及图例上实际读出的端点。两集均获 Neon 第四轮确认。待新配音分别为 19 句与 7 句。[A02 定稿与实录](../../../.local/tutorial-video/A02/copywriting/shot-cuts-fullframe-complete-04.json) · [S02 定稿与实录](../../../.local/tutorial-video/S02/copywriting/shot-cuts-fullframe-complete-04.json)
- B01 整屏安装镜头使用了公开的 0.1.4 包。录制目录中的 ZIP 已与公开包和当时的清理收据核对，单集现附同一份文件供跟做。B01 的官网下载及索引操作仍需补录。[B01 跟做资料](../../../.local/tutorial-video/B01/ASSETS.md)
- [A07《一个谱峰对应怎样的振动》](../../../.local/tutorial-video/A07/exports/fullframe-complete-06/a07.mp4)已在搬移后的单集导出并通过验收。6 分 16.6 秒，11,298 帧，55 句云扬旁白、67 个真实点击、19 张清版插图。两版完整解码一致，71 个字幕版实际取样帧、七段最终 AAC 的 ASR 和全句对时均已核对。实际连续观看与人耳试听仍按约定记为未执行。工程独立重开后能读取源模式 30，红外与拉曼峰表均可定位到 1413.6158 倒厘米。[成片验收](../../../.local/tutorial-video/A07/exports/fullframe-complete-06/a07-output-qa.json) · [跟做工程和两组峰表](../../../.local/tutorial-video/A07/ASSETS.md)
- A05 已录到 NBO 相互作用表第 203 行、相应的两条源轨道和 12.39 kcal/mol。A08 已实录两种张量在原始点 12345 的响应，取得第三轮 Neon 审稿确认。两集的完整工程均已在搬移目录用独立 Blender 进程打开。[A05 剪辑](../../../.local/tutorial-video/A05/copywriting/shot-cuts-fullframe-complete-07.json) · [A08 剪辑](../../../.local/tutorial-video/A08/copywriting/shot-cuts-fullframe-complete-03.json)
- B01 官网操作依用户最新决定保留 Microsoft Edge。录制连接恢复后，从官网实际进入安装与下载、取得公开 ZIP 并显示扩展索引。
- [S01《开壳层与自旋密度》](../../../.local/tutorial-video/S01/exports/fullframe-complete-02/s01.mp4)与 [S03《多帧结构》](../../../.local/tutorial-video/S03/exports/fullframe-complete-04/s03.mp4)均已通过本地独立导出与成片验收。S01 有 6,746 帧、41 句、12 张清版插图，包含源轨道 8、9、10 的实际占据情况及两种场的阈值。S03 有 5,672 帧、36 句、15 张清版插图，保留两次真实交换、H3–O1–O2–H4 三帧读数和 12 秒离散回放。两集分别抽查 66 和 96 个实际画面，并各对最终 AAC 的六段进行本机 ASR。[S01 验收](../../../.local/tutorial-video/S01/exports/fullframe-complete-02/s01-output-qa.json) · [S03 验收](../../../.local/tutorial-video/S03/exports/fullframe-complete-04/s03-output-qa.json)
- S05 录完两卷，补镜在新进程中重新取景，使完整钌配合物、同向投影、选点和面板同屏。独立核对全部 2,501 个网格值与命中状态。参考构型按课程指引在本机由上游示例生成；公开材料仍遵循既有许可。[S05 跟做材料](../../../.local/tutorial-video/S05/ASSETS.md) · [剪辑表](../../../.local/tutorial-video/S05/copywriting/shot-cuts-fullframe-complete-03.json)
- 12 月 2 日下午按最终审稿逐句检查现有云扬 WAV。九集共 456 句，其中 378 句已有可验证的同文录音；S02 的密度单位说明已将 S01 同文整句带入单集。仍需合成 B03 8 句、A02 19 句、A03 3 句、A05 18 句、A08 2 句、S02 6 句、S04 10 句、S05 2 句、S06 10 句，共 78 句。Edge TTS 外发曾被自动审批拒绝，等待用户对这些拟公开的定稿文字给出明确许可。[本地播放目录](../../../.local/tutorial-video/series.md)
- 最近一次 B01 复试中，Edge 能列出官网标签并创建空白教学标签，指定新标签的页面导航超时，后续重新选取返回 `Debugger unattached`。官网操作仍待录制。三集新版晋升后，已删除 8 个确认只有一份文件链接的临时试编码 MP4，计 172,299,802 字节；原始录屏和正式成片均保留。
