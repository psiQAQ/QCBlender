# 校验数据集说明 (Validation Datasets)

本文档说明 `validation/shared/data/` 目录下的测试输入数据分类、存放规范与准备方法。版本身份、历史映射及 API 入口见[附录](#appendix)；人工教程读者直接使用包内材料，不需要执行维护命令或填写技术报告。

---

## 目录组织与使用场景

| 目录路径 | 数据集内容与说明 | 权限与分发规范 |
| --- | --- | --- |
| [public/tutorial-series-v1/](public/tutorial-series-v1/README.md) | A、B、S 系列视频使用的同案例公开数据，文件清单记录逐项许可及 SHA-256。 | 项目原创科学数据署名 QCBlender contributors，采用 CC BY 4.0。S05 提供上游参考坐标的取得方法及单独许可的转换脚本。 |
| **`public/gaussian-v2/`** | 当前主要教程（P01–P06）使用的 270 个公开输入文件。包含单点波函数、原生 53 帧 IRC 轨迹以及多帧演示构型。 | 采用 CC BY 4.0 许可，完整打包随教程发布。 |
| **`public/gaussian-v1/`**、**`public/gaussian-native-irc-v1/`** | 分别为早期 69 帧全套算例与原生 53 帧补充原件。 | 保留原字节及历史身份，旧包不作为当前教程入口。 |
| **`local/`** | 包含受限知识产权的 Gaussian 计算日志、本地真实科研输入以及计算原件。 | **Git 忽略**；严禁打包进公开教程或 Releases。 |
| **`local/tutorials/P03-render-pilot/`** | P03 本机教材配套的水二聚体排版工程；`.blend` 与完整同名 `.qcdata/` 一起使用。输入来源仍为公开 `gaussian-v2/P03/water-dimer.fchk`，不是新增计算原件。 | 本轮仅作为本机配套材料提供，源码下载与现有公开教程包不含此工程；操作见 [P03 步骤 16](../../human/topics/03-density-esp.md#step-16)。 |
| **`regression/`** | 针对 cclib、ChemTools、GBasis、IOData 等解析器的小型基准样例与视觉金样。 | 跟踪原始文件字节，用于代码仓库的自动化回归测试。 |

---

## 准备与校验公开数据集

在仓库根目录 PowerShell 中使用已有 Python 3.13。每次指定一个未使用的报告路径；脚本保留已有报告，不覆盖。以下用本次运行时间生成路径；如路径已存在，换一个新名称再运行：

```powershell
$runId = Get-Date -Format yyyyMMdd-HHmmss
$report = "validation/agent/reports/data-preparation/public-$runId.json"
python -B tools/prepare_validation_data.py `
  --dataset current `
  --report $report
```

- `current` 从[活动交付记录](../../agent/acceptance/tutorial-sample-delivery.json)选择当前数据集及包身份，目前为 `gaussian-v2` / v4。脚本核对清单中的 270 个输入文件、许可和 P04 CSV 相对引用及步号，不把目录中任意额外文件当作许可已确认。
- 如果现有文件与基准签名不符，程序会立即报错并停止，确保测试环境的数据确定性。

---

## 本地私有数据复制规范

此流程须显式选择 `legacy-v2`；当前数据模式不接受 `--include-local` 或 `--include-calculations`。`--reference-layout current` 指参考检出的集中存储布局，不改变数据版本。

当需要在新工作树（Worktree）或隔离测试分支中同步本地私有数据时，必须从已知的主检出目录以只读方式复制：

```powershell
$runId = Get-Date -Format yyyyMMdd-HHmmss
$report = "validation/agent/reports/data-preparation/local-$runId.json"
python -B tools/prepare_validation_data.py `
  --dataset legacy-v2 `
  --reference-root D:/workspace/QCBlender `
  --reference-layout current `
  --include-local `
  --include-calculations `
  --report $report
```

> [!CAUTION]
> 任何存放在 `local/` 下的私有数据与计算原件，仅供本机测试验证，切勿将其推送到公开远程仓库或放入打包构件。


<a id="appendix"></a>
## 附录：数据身份与维护入口

详细身份与历史输入通过下列索引定位；目录名或相同案例编号不能替代文件摘要与逐文件许可。

2026-10-22 整理保留的历史原件位于 `local/legacy-v1/`、`local/legacy-runs/`、`local/legacy-archives/`，均保持 Git 忽略及原始字节。来源旧路径、摘要和用途统一由 [ARTIFACTS](../../../docs/ARTIFACTS.md#output-layout-20261022) 指向的迁移映射定位，不授予额外再分发许可。

| 索引 | 用途 |
| --- | --- |
| [local-inputs.json](local-inputs.json) | 稳定 key、当前路径、用途、来源及身份；`original_path` 保留来源定位 |
| [migration-map.json](migration-map.json) | 旧路径到当前位置及摘要；不表示旧文件已经删除 |
| [complex-example-sources.json](complex-example-sources.json)、[local-log-downloads.json](local-log-downloads.json) | 固定获取地址与身份；不授予额外再分发许可 |

### 当前清单与历史数据

v4包根 `tutorial-samples.json` 与仓库的 [当前清单](public/gaussian-v2/tutorial-samples.json) 保持原字节。当前清单的 `archive_path` 为 `gaussian-v2/Pxx/...`，相对于 `public/`；`path` 对应仓库内的版本化输入路径。当前 `P06/source.json` 指向新P03及新P04第1/27/53帧，并记录各源SHA-256。

显式选择 `--dataset gaussian-v1` 恢复旧69帧与v3包，选择 `--dataset legacy-v2` 恢复更早v2包；[冻结清单](../../agent/v1-acceptance/tutorial-samples.json)与v2包的原字节身份保留在活动记录的 `legacy_dataset` 中，schema 1旧记录仍兼容。历史清单的 `archive_path` 用于定位 `public/` 下的旧输入，`path` 仅保留冻结时的来源位置。不要重跑旧finalize流程覆盖冻结原件，也不要用旧GUI或科学验证结论代替当前数据验收。


### 本地复制与原件保护

此处 `--dataset legacy-v2` 保留既有本地迁移流程；当前数据模式不接受 `--include-local` 或 `--include-calculations`。`--reference-layout current` 读取参考检出的集中位置，与数据版本选择是两个不同参数。只有参考检出仍保有未迁移的旧布局时才选择 `--reference-layout legacy`，它只读取迁移清单列出的旧位置。命令不扫描删除、不回退寻找旧目录，也不修改参考检出。历史副本的实际清理结果见 [清理记录](../../agent/CLEANUP.md)。

legacy计算原件按 `local/calculations/public-tutorial/owned/` 与 `irc/` 保存；与历史公开输入字节相同的文件复用旧 `public/` 位置，对应原始位置由迁移映射定位。原始脚本、日志、PySCF checkpoint及计算条件保留，不改写日志中的历史执行路径。需要重跑某个原始计算时，先按映射在新的工作目录恢复它的输入层级；不要直接运行归档脚本覆盖原件。当前Gaussian-v1的私有计算证据另按本批记录保存，不由此历史迁移命令复制。工程内部 `.blend + .qcdata` 保持成套，不迁入此目录。


### 当前读取入口

- `tools.tutorial_dataset.load_dataset(root, dataset='current')` 选择并核对当前manifest与包身份；`dataset='legacy-v2'` 显式选择历史数据。默认教程、样本包校验与便携复制使用当前选择；读取输入时按所选清单的 `archive_path` 定位。
- `tools.local_inputs.input_path(key, root)` 继续按本地/历史索引核对单文件或目录key，必需文件缺失、变化或越界时直接失败。`public-tutorial/P03/igmh` 等旧稳定key保留其legacy-v2文件与旧SHA，不重定向为新Gaussian数据。
- `QCBLENDER_REFERENCE_ROOT` 可指向已经准备好资料的参考检出，供本地/历史索引解析使用；它不改变 `load_dataset` 的数据版本选择。
- 当前公开 P02 为 `public/gaussian-v2/P02/water_neutral_nbo_opt_freq.out`，是自有计算日志，按当前逐文件许可清单纳入 v4 包。历史 `local/log-examples/water_neutral_nbo_opt_freq.out` 及其字节相同的 `.log` 别名仍为再分发许可未确认的原输入，保持本地限定，均不进入当前公开包。分发依据文件身份与许可判断，不能仅按P02案例编号一概允许或排除。
- `scientific-displays/ru-vdw-20261023` 指向真实 Multiwfn 距离投影的八文件参照包及三份适配器输入（`reference.xyz`、`scan.json`、`validity.csv`），共十一文件；含固定构型、扫描日志/设置、原始三列及独立球面求交点表。条件和误差界见研究记录（仅本机：`docs/research/scientific-data/samples/scientific-display-reference-inventory-20261023.md#本次实际运行及数值验收`）。原件及派生数据限本地使用，不进入公开教程包。
- 人工教程不要求读者执行身份核对、填写技术报告或记录实际结果；这些步骤属于 Agent 的准备与维护工作。
- `scientific-displays/aicd-benzene` 指向同源全电子/π 的八个 Gaussian 原件及两份 `source.json` 导入声明；各原件和声明由 `local-inputs.json` 核对。基准条件及原始点契约见研究记录（仅本机：`docs/research/scientific-data/samples/scientific-display-reference-inventory-20261023.md#aicd-本次实际运行及数值契约`），操作见[AICD 专题](../../human/topics/11-aicd.md)。原件限本地使用，不进入公开教程包。

以上两个 `scientific-displays/...` 稳定 key 指向历史本地参照包。当前专题另使用自有公开水二聚体和苯案例，分别见 [water-dimer-vdw-v1/NOTICE.md](public/scientific-displays/water-dimer-vdw-v1/NOTICE.md) 与 [benzene-aicd-v1/NOTICE.md](public/scientific-displays/benzene-aicd-v1/NOTICE.md)，不能将本地参照包的分发限制套用到不同身份的公开输入。
