# B、A、S 系列影片的跟做数据

按集数找到输入，解压时保持目录结构。IRC 的 CSV 和 AICD 的 `source.json` 都按相对路径读取相邻文件。

| 影片 | 从这里开始 | 跟影片核对 |
| --- | --- | --- |
| A01、A03、A07、B03 | [对硝基苯胺 FCHK](p-nitroaniline/p-nitroaniline.fchk)、[频率计算输出](p-nitroaniline/p-nitroaniline.log)、[科学参数](p-nitroaniline/manifest.json) | 16 个原子、72 个电子。A01 使用闭壳层 Alpha HOMO 36 与 LUMO 37。两份 ESP 网格位于 `esp/grids/`。 |
| A02 | [规范单点 FCHK](p-nitroaniline/canonical/p-nitroaniline-sp.fchk)、[配套 SCF 输出](p-nitroaniline/canonical/p-nitroaniline-sp.log)、[轨道组成](p-nitroaniline/analysis/frontier-composition/stdout.log)、[对应的运行记录](p-nitroaniline/analysis/frontier-composition/run.json) | 导入四份配套文件后，冻结前线轨道分析会给出 7 个全局指标和 16 行原子结果。双描述符 Δf 在氨基 N7 为 −0.22327，在硝基 N8 为 +0.20691。电荷和键级的源文件在 `analysis/`。 |
| A04、A05 | [氢键构型](phenol-dimer-hbond/optimized.xyz)、[第二个独立优化构型](phenol-dimer-stacked/optimized.xyz)、[氢键构型的 NBO 输出](phenol-dimer-hbond/output.log) | H8···O14 距离约 1.842 Å，O1–H8···O14 夹角约 166.509°。两种取向的 IGMH 和 IRI 文件各在对应的 `-analysis/` 目录。 |
| A06、B03 | [反应路径表](da-endo-irc/steps.csv)、[逐步 Mayer 键级表](da-endo-irc/mayer.csv) | 同一条 Diels–Alder 内型路径有 42 个源步，过渡态位于第 23 步。两张表旁的 42 对源文件都要保留。 |
| A08 | [萘的参考 FCHK](naphthalene-aicd/all/naphthalene.fchk)、[全电子响应](naphthalene-aicd/all/source.json)、[π 响应](naphthalene-aicd/pi/source.json) | 分别从两套 `source.json` 导入，保持各自的张量、Gaussian 输出和输入文件相邻。 |
| S05 | [取得同一钌配合物的参考构型](ru-vdw/README.md)、[扫描参数](ru-vdw/scan.json)、[距离图](ru-vdw/distmap.txt) | 使用三(2,2′-联吡啶)合钌(II)离子的原始朝向。61 × 41 个网格点中有 1,406 个命中。 |

对硝基苯胺、苯酚二聚体、Diels–Alder 反应路径和萘来自 QCBlender 教程团队的计算。S05 中的距离图、命中掩码与独立几何参照也是项目计算的结果。公开副本清除了计算主机和本地执行环境信息，保留几何、科学读数、源步编号和单位。[逐文件清单](manifest.json)记录可分发文件的身份与处理方式。

以上自制数据采用 CC BY 4.0。引用时请署名 **QCBlender contributors**，并说明自己的修改。S05 使用的第三方原始构型由 Multiwfn 作者提供，获取步骤及其使用条款见本集说明。[数据许可](LICENSE) · [S05 来源与准备](ru-vdw/README.md)

多项波函数分析使用 Tian Lu 和 Feiwu Chen 开发的 Multiwfn。使用这些结果时请引用软件论文 Tian Lu、Feiwu Chen，*Journal of Computational Chemistry* **33**，580–592（2012），以及 Tian Lu，*Journal of Chemical Physics* **161**，082503（2024）。[Multiwfn 作者的下载与引用说明](https://www.umsyar.com/multiwfn/download.html)
