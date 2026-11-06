# QCBlender 格式能力表：Codex 本地集成任务书

## 任务与边界

将本交付包的单一 JSON 数据源、英文／中文 README 简表，以及英文／中文 Astro 详细页集成到当前本地 QCBlender 仓库。不修改量化解析器，不新增科学算法，不升级锁定依赖，不创建 Release，不推送远程，不修改 Pages 域名。先读取仓库当前 `AGENTS.md`；本文件不能覆盖它。

审阅基线为 `ff7e32499fe3073d0d7ff1ab35078dc9ab01e164`，审阅日期为 2026-11-06。所有格式状态以该提交为界。当前本地分支与它不同，不代表错误，但需先核对相关差异。不要把本包的数据当成永不过期的自动真值。

## 1. 集成前检查

1. 运行 `git status --short`，保留用户尚未提交的工作；不得 reset、clean 或覆盖整份 README。按仓库规则读取 `docs/agents/issue-tracker.md` 和开发工作流说明，决定是否创建本地任务记录。
2. 对比当前解析路径与基线，重点检查 `qcblender/readers.py`、`cube.py`、`xyz.py`、`gaussian_log.py`、`evaluate.py`、`external_results.py`、`aicd.py`、`data_export.py`、`docs/VALIDATION.md`。如新增支持或更改限制，先修改 `docs/formats/formats.json` 的记录与证据，再重新生成。
3. 核对 `website/astro.config.mjs`、`website/package.json`、`website/src/components/ThemeInit.astro`、`SiteFooter.astro`、`.github/workflows/pages.yml` 是否仍与本说明兼容。不要把旧配置整份覆盖到新版本。
4. 确认中文 README 文件确为 `README_zh.md`。生成器使用这一名称；若本地项目已改名，先统一入口与脚本，而不是维护两份中文矩阵。

可用的只读对比命令（在仓库根运行）：

```powershell
# 基线不存在时先说明该限制；不要擅自改动分支或强制 fetch。
git diff ff7e32499fe3073d0d7ff1ab35078dc9ab01e164 -- qcblender/readers.py qcblender/cube.py qcblender/xyz.py qcblender/gaussian_log.py qcblender/evaluate.py qcblender/external_results.py qcblender/aicd.py qcblender/data_export.py docs/VALIDATION.md website/astro.config.mjs website/package.json .github/workflows/pages.yml
```

## 2. 文件位置与职责

| 路径 | 职责 | 是否手工维护 |
| --- | --- | --- |
| `docs/formats/formats.json` | 格式、物理量、条件、双语标签、规范来源、代码证据 | 是，唯一业务数据源 |
| `docs/formats/formats.schema.json` | JSON Schema；结构验证 | 仅数据结构变化时 |
| `tools/generate_format_docs.py` | 标准库生成器、语义校验、README 标记区块更新 | 仅生成规则变化时 |
| `tests/test_format_docs.py` | 文档生成与科学语义边界的回归检查 | 随规则更新 |
| `docs/formats/generated/*` | 两种语言的 README 片段与详细 Markdown | 否，生成产物 |
| `website/src/data/formats.*.html` | Astro 编译时导入的双语正文 | 否，生成产物 |
| `website/src/components/FormatsPage.astro` | 页面框架、SEO、切换语言、复用页脚和主题 | 是 |
| `website/src/pages/formats/index.astro` | 中文静态路由 | 是 |
| `website/src/pages/en/formats/index.astro` | 英文静态路由 | 是 |
| `website/src/styles/formats.css` | 响应式表格与详细说明样式 | 是 |
| `format-support-preview/` | 可直接打开的独立双语 HTML 预览 | 否，生成产物，不是站点部署目录 |

本包没有 `README.md`、`README_zh.md`、`AGENTS.md`、`package.json` 或现有 Actions 的替换版本，因此复制文件本身不会覆盖这些文件。若未来目标分支已存在同名新增文件，先做差异合并。

## 3. README 集成

在两份 README 中选择“功能／Capabilities”之后、安装说明之前的合适位置，加入下面两个独占一行的标记。需要替换已有支持表时，只移动／删除对应旧表，不删除相邻说明。

```markdown
<!-- QCB_FORMATS:BEGIN -->
<!-- QCB_FORMATS:END -->
```

然后在仓库根运行：

```powershell
# 生成所有文档，并仅替换两份 README 的标记区块。
python tools/generate_format_docs.py --sync-readmes

# 校验生成结果与两份 README 是否与数据源一致；不写文件。
python tools/generate_format_docs.py --check --check-readmes

# 仅在确认希望将表追加到 README 末尾时使用此显式命令。
# 此命令不会覆盖文件其他内容，也不会创建不存在的 README。
# python tools/generate_format_docs.py --init-readme-blocks
```

生成器会在修改任一 README 前检查两份文件和标记。缺少标记、标记重复、顺序错误或只存在一个标记时拒绝更新。支持保留 README 原有 CRLF/LF 换行风格。

必须复核并修正 README 的旧文字：若仍把“振动／IR”入口描述为“Gaussian 日志或富性质 FCHK”，将当前已支持入口限定为日志；FCHK 振动性质仍是潜在文件能力，不是当前 `read_fchk()` 已实现功能。修改应基于最新本地源码，不能仅依赖本报告。

README 中页面链接只有站点实际构建、部署后才可在线访问。本地验收报告需将“生成了链接”与“线上链接已可用”分开记录。

## 4. Astro / GitHub Pages 集成

### 页面路线

现有站点不是纯 Starlight 文档站：它使用双语 Astro 宣传页，Starlight 教程目前主要为中文。本任务只增加格式参考的双语页面，不要求把全部中文教程翻译成英文。

新增路由：

- 中文：`/QCBlender/formats/`
- 英文：`/QCBlender/en/formats/`

页面按 `import.meta.env.BASE_URL` 生成内部链接，按 `Astro.site` 生成 canonical 和 hreflang，不写死根路径。现有域名 `https://notes.psiqaq.cn`、项目路径 `/QCBlender` 与原教程链接全部保留。

为什么没有直接使用 `SiteLayout.astro`：基线布局只接受 `home | downloads`，并据此计算 canonical 与语言切换链接。直接传入格式页会生成错误 SEO 或跳到首页。本包采用独立 `FormatsPage.astro`，复用 `ThemeInit`、`SiteFooter` 和 `site.css`；后续可在充分测试后统一通用布局，但这不是本任务必需重构。

### 导航入口

在现有两种语言的首页或页眉中增加“文件格式 / File formats”入口，分别指向对应路由。不要把英文入口链接到中文正文。可在 Starlight 中文侧栏增加到中文格式页的链接；无需为此修改整个教程 locale 结构。

新增页内的语言切换在本包中已实现；需要 Codex 补的是现有网站到新页面的入口。

### 本地 npm 脚本

在 `website/package.json` 的现有 `scripts` 对象内合并以下条目，不替换整个对象：

```json
{
  "prepare:formats": "python ../tools/generate_format_docs.py",
  "check:formats": "python ../tools/generate_format_docs.py --check --check-readmes",
  "test:formats": "python -m unittest discover -s ../tests -p test_format_docs.py",
  "predev": "npm run prepare:formats && npm run prepare:docs",
  "prebuild": "npm run prepare:formats && npm run prepare:docs"
}
```

其他脚本、依赖和锁文件保持不变。新 JSON 数据源位于仓库根的 `docs/formats/`，开发服务器不保证监视这一外部目录：编辑数据后显式运行 `npm run prepare:formats`，必要时刷新页面；不得假定 Astro 自动重新生成。

### Actions 接线：不能只改 prebuild

基线 `.github/workflows/pages.yml` 的 CI 使用 `npm exec --no -- astro build`，刻意绕过重复的 `prebuild`。因此，只添加 npm 的 prebuild 钩子不够。

在原有 `push.paths` 和 `pull_request.paths` 中都合并：

```yaml
# 保留原有所有路径，再追加以下条目。
- 'docs/formats/**'
- 'tools/generate_format_docs.py'
- 'tests/test_format_docs.py'
- 'README.md'
- 'README_zh.md'
```

在原有 **Prepare and check the website** 步骤的 `run` 内容中，在 `npm run prepare:docs` 之前加入格式检查；原 workflow 的默认工作目录已经是 `website`：

```yaml
# 这里替换的是该步骤的 run 内容，不是整个 workflow。
run: |
  npm run check:formats
  npm run test:formats
  npm run prepare:docs
  npm run check
  npm test
  npm exec --no -- astro build
  npm run verify
```

采用“生成文件入库 + CI 检查是否过期”的策略。CI 不自动重写 README 或提交文件；开发者在本地运行生成器后一起提交源数据与生成产物。这样无需新增写仓库权限或自动提交机器人。

不要更改现有固定 Action SHA、Node 版本、Python 版本、样本许可白名单、制品哈希校验、发布许可边界、Pages 环境或权限设置。只上传 `website/dist/`，不得上传整个仓库或独立预览目录。

### 现有站点校验器

阅读 `website/scripts/verify-site.mjs` 以及相关测试，必要时把两个新页面加入页面清单与内部链接检查。不得为让构建通过而关闭原来的样本、下载、许可、404 或路径检查。

## 5. 验收顺序与可衡量条件

先在仓库根执行文档范围检查：

```powershell
python tools/generate_format_docs.py --sync-readmes
python tools/generate_format_docs.py --check --check-readmes
python -m unittest discover -s tests -p test_format_docs.py -v
```

再进入网站目录，沿用项目锁定环境：

```powershell
cd website
$env:ASTRO_TELEMETRY_DISABLED = '1'
npm ci --no-audit
npm run check:formats
npm run test:formats
npm run prepare:docs
npm run check
npm test
npm exec --no -- astro build
npm run verify
npm run preview
```

验收标准：两份 README 标记区块与生成器结果完全一致；中英文页面包含相同的格式与能力 ID；每个条目有可用来源、限制与阶段状态；候选能力不加粗；所有代码证据固定到明确提交；页面无横向溢出整个视口，宽表仅在自身区域滚动；桌面与约 390 px 手机宽度可阅读；深浅主题均可辨认；语言切换、canonical、hreflang 和 `/QCBlender/` 路径正确；已有站点测试不回归。

任务完成后报告实际运行命令、通过／失败数量、未运行项、修改文件列表与任何未解决的源码／文档矛盾。未实际执行的 Astro 构建、浏览器检查、Blender GUI、科学验算和线上部署必须写 `Not Run`，不能复用本包测试结果冒充现场验收。

## 6. 数据维护规则

新增格式先列入 `proposed`，注明建议优先级；不能因为 IOData/cclib 有读取器就升级为 QCBlender 已支持。升级某个物理量时，逐阶段更新状态、条件、证据路径和审阅提交，补充最小实际样例与关联测试，再重新生成两种语言。源代码改变后，不要只改审阅日期而保留过期判断。

`native` 表示文件直接存储，`derived` 表示经计算得到，`output` 表示输出协议。电子密度网格、轨道系数、原子坐标、每原子位移和连续空间矢量场不得相互替代。未知物理量保持未知；单位声明不能被描述成隐式换算。

新增参考资料优先生成器／维护者／原始论文。对于事实标准、生产者变体、旧版原厂镜像和不可获取原件，继续保留其身份；不得使用“官方规范”笼统覆盖它们。原件如需本地归档，按仓库规定放到允许的 `submodules/<software>/` 路径，记录 URL、版本、章节、取得日期和真实摘要，不将受限制资料直接随网站发布。
