# 格式能力数据维护说明

唯一业务源为 `formats.json`。`generated/`、`website/src/data/formats.*.html` 和独立预览由生成器生成，不手工修改。双语业务事实位于同一记录的 `en`／`zh` 字段，不以复制两份 JSON 实现翻译。

## 记录含义

| 字段 | 定义 |
| --- | --- |
| `audit` | 审阅日期、提交、产品标识、站点与验收边界 |
| `sources` | 文件格式规范／论文／实现文档／项目协议的来源索引 |
| `evidence` | 固定提交的代码或文档证据；测试是否本次执行独立记录 |
| `formats[].group` | current、specialized、conversion、output、project 或 proposed |
| `patterns` | 文件后缀／文件名／多文件输入模式；不是可直接注册的通配符列表 |
| `standardization` | 事实标准、生成器格式、二进制、项目协议等身份 |
| `capabilities[].domain` | 原子结构、波函数、标量场、矢量／张量场、振动、性质、轨迹等 |
| `storage` | native=直接存储，derived=计算派生，output=输出数据 |
| `stages` | 导入、解析、计算、可视化和结果导出，互不替代 |
| `conditions` | 与支持状态一起显示的适用条件，两种语言均必填 |
| `units` | 单位或单位约定；不得把声明解释成隐式数值转换 |
| `summary` | 是否进入 README 的摘要矩阵；false 不会隐藏 Pages 详细记录 |
| `export_targets` | 指定结果导出路径，不代表回写原始输入格式 |
| `source_format_export` | 原输入格式的写出能力，与上一字段分离 |
| `roadmap` | proposed 条目的建议优先级；没有已批准发布日期 |

`native` 也包括明确标注的生成器专用协议：例如 QTAIM PDB 保存的是临界点，不应理解成普通 PDB 原子记录的完整语义。Generic TXT、CSV、JSON 不是独立的科学格式；必须给出实际 schema／列名／生产者约定。

## 加粗规则

直接存储记录看 `parse`，派生记录看 `compute`，输出记录看 `export`；该阶段为 supported 或 conditional 时才加粗。其余阶段分别展示，不能从粗体推导其全部已实现。

`unverified` 表示本次资料不足，区别于已有明确入口拒绝或未适配证据的 `unsupported`。`not_applicable` 表示该阶段在此记录中没有定义，例如派生密度并非直接从 FCHK 读取的网格。

## 维护流程

修改 JSON → 运行生成器 → 运行文档测试 → 核验支持状态与当前代码 → 更新 README 标记区块 → 按站点既有流程构建。来源内容变化或解释不确定时，先收窄条件，不能凭扩展名或第三方库能力升级支持。

文档范围测试不替代数值、单位、自旋、波函数约定、Blender GUI 或独立科学参考验收。真正新增格式入口时，应同时更新本数据源与基线回归测试中明确绑定当前四入口的检查。
