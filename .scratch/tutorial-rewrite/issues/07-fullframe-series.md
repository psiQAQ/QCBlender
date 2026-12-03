Triage: ready-for-agent
Status: resolved
Blocked by: none

# 18 集教程整屏重剪与续录

本轮按 B01、A01，A04、A06，再到其余各集的顺序交付。每集开头展示本集最终成图、动态片段或安装成功界面，使用[逐集定稿的片头](../../../.local/tutorial-video/OPENINGS.md)。将片头与正文合并送 Neon high 审阅，再录制该集新增操作。按[视频制作 Skill](../../../.agents/skills/qcblender-tutorial-video/SKILL.md)使用真实整屏、真实点击和云扬男声，两版 MP4 与 SRT 共用时间线。全部通过后由最终无字幕版更新文字教程插图、时间码和网站入口。

## 本地成片与图文交付

12 月 3 日，18 集整屏新版均通过本地验收。B01 时长 3 分 05.1 秒，独立搬移后重建了同一条 5,553 帧时间线。两版完整解码，17 个点击圈通过检查，35 句最终音轨与冻结旁白对时一致。B01 片中网页版本为 0.1.4，下载点击后展示标为「此前下载的同版文件」的核验示例；在 Blender 中安装的候选为 0.1.5。连续观看和人工试听按维护者接受的替代验收记为 `Not Run`。[本地课程入口](../../../.local/tutorial-video/series.html) · [B01 成片验收](../../../.local/tutorial-video/B01/exports/fullframe-complete-03/b01-output-qa.json)

新版 18 篇图文使用各集最终无字幕版的 160 张插图，逐图核对了时间码和实际像素。12 月 3 日课程随 0.1.5 Alpha Preview 公开，网站和扩展索引已部署复核。CI 课程包移到含中文和空格的路径后，2,570 个成员、36 部 MP4 和 18 份 SRT 通过程序检查，A01、A06、A08 工程通过新进程冷开。[候选身份](../../../validation/agent/acceptance/releases/v0.1.5/candidate-verification.json) · [工程冷开](../../../validation/agent/acceptance/releases/v0.1.5/cold-reopen.json)

公开复装用实际官网下载目标的 HTTPS 字节和已部署的 Blender 索引，两路全新配置均显示 0.1.5 已启用、七项诊断通过，171 个成员与 CI ZIP 一致。Edge 点击官网下载后返回 `ERR_BLOCKED_BY_CLIENT`，实际文件由程序从同一公开链接取得。独立人工试装按发布决定记为 `Not Run`。[发布后复验](../../../validation/agent/acceptance/releases/v0.1.5/publication.json)

## 交付依据

- 12 月 2 日，课程负责人选定将新版教程与插件同发 **0.1.5 Alpha Preview**。B01 官网镜头如实保留拍摄当时的公开版本 0.1.4，Blender 实操用 0.1.5 候选 ZIP。全套成片验收后更新图文与网站，公开后再从网站取得确切附件并安装核对。

- 技术和内容验收分别记录在各集目录。保留旧公开版直到相应新版通过；B01 已认可的 93 秒安装样片单列。
- 暂停前后的原片尺寸已核对。B01 安装和诊断原片可以整屏复用；原官网镜头显示旧版本，需补录。A06、A07、S03 有原生 1080p 动态结果片段，其余可复用的终图在单集 `images/figures/`。缺少完整父窗、选择器或渲染窗口的操作重新录制。
- 截至启动时，本轮完整成片验收为 0/18。验收后在此记录各批交付，既有 18 集公开版的结论见[上轮媒体验收](05-media.md)。

## Comments

- B01 的新版整稿已通过 Neon high 审阅。课程负责人另行授权把改动的 5 句发给微软 Edge TTS，35 句定稿中其余 30 句复用原录音。5 句的源 WAV 已用本机 ASR 核对。Edge 现可录制教学窗口，已录到公开下载页、两个 ZIP 的用途和在线索引地址复制。[审稿](../../../.local/tutorial-video/B01/review/neon-fullframe-03.json) · [旁白收据](../../../.local/tutorial-video/B01/records/fullframe-voice-03.json)
- B01 已在隔离 Blender 5.1.1 里实录从磁盘选择 0.1.5、安装和启用、通过 N 侧栏检查科学运行环境、重开偏好设置读取版本及七项 Passed。已绑定 36 镜。官网 0.1.4 点击下载已录到，实际下载完成仍缺镜头。离线段按 Neon 复审通过的分镜，在解压目录中选中顶层 `index.html`。Windows 确认课程负责人已把课程窗口切到前台；Terra 使用 `@oai/sky` 等到原生读取完成，截图属于另一个应用，已排除。Edge 的官网下载标签仍未能读出完成状态。[安装与两次诊断](../../../.local/tutorial-video/B01/records/recording-015.json) · [目录分镜](../../../.local/tutorial-video/B01/copywriting/shot-notes-fullframe-015-course-index.md) · [连接核验](../../../.local/tutorial-video/B01/records/fullframe-preview/edge-connection-status.md)
- B01 的 35 句旁白已按现行剪辑表排出 185.100 秒整轨及独立 SRT，逐句与冻结 WAV 核对了实际样本。缺少的两段实录共占 448 帧，整集导出后再比对正式 SRT 和 AAC。[配音和字幕](../../../.local/tutorial-video/B01/records/fullframe-preview/015-editorial-progress.json)
- 其余 17 集的公开媒体审查已绑定各自的整屏成片，打包程序逐文件核对了 1,702 项。17 篇待上线图文中的 147 张图均已核实时间码和清版帧。B01 完整成片与 18 集统一上线仍待验收。[逐集媒体审查](../../../.tmp/runs/q15/media-review/summary.json) · [图文预检](../../../.tmp/runs/q15/site-verification/preflight-staged.json)

- 12 月 2 日课程负责人已授权将余下 78 句定稿旁白交给微软 Edge TTS 合成云扬男声。九集各自的配音收据均已通过，共 456 句，含原样复用的 378 句。B01 官网实录按约定等待 Edge 录制连接恢复。

- B03、A02、A03、A05、A08、S02、S04、S05、S06 的整屏新版均已交付。九集共 101,619 帧（56 分 27.3 秒），包括 18 个 1080p30 MP4、9 份 SRT、186 张带时间码的清版插图。两版整片解码、逐句波形和字幕对时、实际 AAC 的 81 段本机 ASR 均已验证。连续观看与人耳试听按约定记为未执行。17/18 集整屏新版可从[本地课程目录](../../../.local/tutorial-video/series.md)播放。B01 暂列上一版，全套文字教程与公开网站待 B01 补齐后同步。
- A02 终版在讲解同一 C1–C2 原子对的三种键级时回看实际数据行，三处依次可读到 1.28006、1.33665、1.3277。S02 的白色中心、蓝色上限和红色下限也已对齐三处对应的真实字段。初版两处画面与数字错位均在正式交付前修正。[A02 逐集验收](../../../.local/tutorial-video/A02/exports/fullframe-complete-04/a02-output-qa.json) · [S02 逐集验收](../../../.local/tutorial-video/S02/exports/fullframe-complete-04/s02-output-qa.json)
- 逐文件核对后，从七集单独新建的搬移测试目录清理 807 个副本。605 个与正本共用硬链接，三个清理窗口中 D 盘空闲空间实测累计增加 16,441,344 字节。失败版抽帧、ASR 和早期冷重开现场仍用于追溯。[逐文件核对收据](../../../.tmp/runs/tutorial-moved-cleanup-final-nine/cleanup.jsonl)
- 已将 17 集文字教程的 88 个旧图位置和 60 处补图对应到 147 张不同的最终清版帧。S06 的 OUT 表头和模式 6 的强度可在一帧读到，出版时合并旧版的两个图位。124 张可复用已验收 PNG，另 23 张已按成片播放时间戳解码并核对像素。单集 `copywriting/written-frame-plan.json` 保存图注、旧图或小节位置、镜头、帧号及时间码。[B03 配图方案](../../../.local/tutorial-video/B03/copywriting/written-frame-plan.json) · [S06 合并图位](../../../.local/tutorial-video/S06/copywriting/written-frame-plan.json)
- 本地选帧和教程包工具支持指定已验收的成片目录。新版公开打包时校验该版本的公开审查回执、发布标签和成片验收摘要；工程及其数据沿用各自获审的来源。已用 B03 的旧版、S04 与 S06 的新版核对实际清版帧。[选帧脚本](../../../.local/tutorial-video/_shared/scripts/verify_tutorial_stills.py) · [本地打包脚本](../../../.local/tutorial-video/_shared/scripts/prepare_public_media.py)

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
- B01 官网操作依用户决定保留 Microsoft Edge。12 月 2 日实测，服务能列出 Edge 标签，新教学标签导航到官网时 `Page.navigate` 等待 10 秒超时。随后从已有官网标签只读获取页面也超时，未取得页面快照。六处官网、下载、索引及课程入口镜头待连接恢复后补录。
- [S01《开壳层与自旋密度》](../../../.local/tutorial-video/S01/exports/fullframe-complete-02/s01.mp4)与 [S03《多帧结构》](../../../.local/tutorial-video/S03/exports/fullframe-complete-04/s03.mp4)均已通过本地独立导出与成片验收。S01 有 6,746 帧、41 句、12 张清版插图，包含源轨道 8、9、10 的实际占据情况及两种场的阈值。S03 有 5,672 帧、36 句、15 张清版插图，保留两次真实交换、H3–O1–O2–H4 三帧读数和 12 秒离散回放。两集分别抽查 66 和 96 个实际画面，并各对最终 AAC 的六段进行本机 ASR。[S01 验收](../../../.local/tutorial-video/S01/exports/fullframe-complete-02/s01-output-qa.json) · [S03 验收](../../../.local/tutorial-video/S03/exports/fullframe-complete-04/s03-output-qa.json)
- S05 录完两卷，补镜在新进程中重新取景，使完整钌配合物、同向投影、选点和面板同屏。独立核对全部 2,501 个网格值与命中状态。参考构型按课程指引在本机由上游示例生成；公开材料仍遵循既有许可。[S05 跟做材料](../../../.local/tutorial-video/S05/ASSETS.md) · [剪辑表](../../../.local/tutorial-video/S05/copywriting/shot-cuts-fullframe-complete-03.json)
- 12 月 2 日下午按最终审稿逐句检查现有云扬 WAV。九集共 456 句，其中 378 句已有可验证的同文录音；S02 的密度单位说明已将 S01 同文整句带入单集。仍需合成 B03 8 句、A02 19 句、A03 3 句、A05 18 句、A08 2 句、S02 6 句、S04 10 句、S05 2 句、S06 10 句，共 78 句。Edge TTS 外发曾被自动审批拒绝，等待用户对这些拟公开的定稿文字给出明确许可。[本地播放目录](../../../.local/tutorial-video/series.md)
- 最近一次 B01 复试中，Edge 能列出官网标签并创建空白教学标签，指定新标签的页面导航超时，后续重新选取返回 `Debugger unattached`。官网操作仍待录制。三集新版晋升后，已删除 8 个确认只有一份文件链接的临时试编码 MP4，计 172,299,802 字节；原始录屏和正式成片均保留。
- 九集可复用的 378 句云扬旁白已按本集定稿放进对应版本目录，逐句与原录音为同一物理文件，另有 78 句仍待合成。每集的配音收据列出具体编号。[B03 收据示例](../../../.local/tutorial-video/B03/records/fullframe-voice-06.json) · [离线复用与续作说明](../../../.local/tutorial-video/_shared/scripts/fullframe-voice-versions.md)
- 对照实录，将 B03 两次关闭来源弹窗和 A03 确认电势色域时的字幕上移，保留按钮、红圈和正负端点。九集 456 条字幕按成片字体均能显示为单行。A07、S01、S03 的验收副本中有 1,054 个文件与正式目录相同，已逐项清理。清理前后 D 盘可用空间净增 427,044,864 字节，三份内容不同的旧重建说明保留原位。[逐文件清理回执](../../../.local/tutorial-video/_shared/records/fullframe-moved-cleanup-a07-s01-s03.jsonl)
- A05 用同源苯酚二聚体重录了原片里曾被提示框遮住的两次导入确认。新卷可读出 NOCV 表 35 条、Pair 1 为 −5.37 kcal/mol，以及 Bader 表 27/27 条。整卷 3 分 35.47 秒、6,123 个源帧已完整解码。九集按已就绪的真实 WAV 做剪辑预检，211 个旁白全部就位的段落时长足够，375 句可确定时刻的字幕中有 234 次与红圈同屏，均已避开点击点和圈线。缺句取得后的正式编译和双版成片验收仍待完成。[A05 补录原片](../../../.local/tutorial-video/A05/video/fullframe-preview/04-nocv-bader-confirm.mp4) · [两个按钮与可见结果](../../../.local/tutorial-video/A05/records/fullframe-preview/04-editor-events.json)
- B01 的定稿开篇先展示插件版本与七项诊断，随后用原片完整主窗口右下角的 5.1.1 交代跟做环境。开场 3 镜、623 帧已经编码，搬移后均能复用。整集仍有 6 处等待网页或课程目录实录。[B01 剪辑表](../../../.local/tutorial-video/B01/copywriting/shot-cuts-fullframe-complete.json)
- 其余九集的 211 个录音齐备段落均已编码成无字幕与带中文字幕的单镜头画面，共 570 镜、73,487 帧（40 分 49.57 秒）。搬移复验命中 570 镜。A03 的实际双版导出试验复用一镜并重编一镜，两版 712 帧的解码、逐帧时码、AAC 和字幕均一致。主剪在 A03、A05、A08 中后段各取三个实际编码帧，确认两版都显示红圈，字幕版显示字形。待补齐 78 句口播和 B01 的真实下载镜头后再做整集成片与图文更新。[九集逐集帧数与复用核验](../../../.tmp/runs/tutorial-ready-prefixes/ready-cache-summary.json) · [制作与续作说明](../../../.local/tutorial-video/_shared/scripts/fullframe-voice-versions.md)
