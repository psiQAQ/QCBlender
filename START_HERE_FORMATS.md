# QCBlender 格式能力表交付包

本地集成已于 2026-11-06 完成，当前维护入口为[格式数据说明](docs/formats/README.md)与[网站说明](website/README.md)，结果见[集成任务](.scratch/format-support-20261106/spec.md)。以下为原始交付说明，保留其旧审阅基线与当时检查身份；不要用其中“四个入口”或 79 项能力替代当前数据，也不要再次覆盖本地集成结果。原 ZIP 与研究报告继续本机保留，未推送或部署。

本包用于复制到 QCBlender 本地仓库后交给 Codex 集成，不是插件安装包。远程仓库与线上网站没有被修改。

## 直接使用

将本文件所在目录的**内容**复制到 QCBlender 仓库根目录，保持 `docs/`、`tools/`、`tests/`、`website/` 的相对路径。不要再嵌套一层 `QCBlender-format-support/`。本包只新增文件，没有现有 README、AGENTS、package.json 或 Actions 的整份替换文件。若本地已有同名文件，先比较再合并。

向 Codex 提交下面的任务：

```text
请先读取仓库 AGENTS.md，再读取 docs/agents/FORMAT_SUPPORT_INTEGRATION.md，
按该任务书在当前本地分支集成双语格式能力表。
先核对当前代码相对 ff7e32499fe3073d0d7ff1ab35078dc9ab01e164 的相关差异；
以 docs/formats/formats.json 为唯一业务数据源，修正有新证据的支持状态。
将英文矩阵嵌入 README.md、中文矩阵嵌入 README_zh.md，
接入现有 Astro 网站的两种语言页面、导航及已有 Pages 检查流程。
保留已有科学实现、教程与样本许可/哈希检查，不升级依赖，不改域名，
不覆盖我的其他修改，不提交或推送远程，不触发 Release。
运行本地文档测试及实际可用的网站验收，明确列出未运行项和剩余问题。
```

## 先看这些文件

| 文件 | 用途 |
| --- | --- |
| `docs/research/file-format-support-audit.zh.md` | 调研结论、科学边界、来源选择与路线建议 |
| `docs/agents/FORMAT_SUPPORT_INTEGRATION.md` | 具体集成位置、命令、CI 接线与验收标准 |
| `docs/formats/formats.json` | 33 个格式／协议条目与 79 项能力的单一数据源 |
| `docs/formats/generated/README.en.md` | 英文 README 可用片段 |
| `docs/formats/generated/README.zh.md` | 中文 README 可用片段 |
| `docs/formats/generated/FORMATS.en.md` | 英文详细表格与证据 |
| `docs/formats/generated/FORMATS.zh.md` | 中文详细表格与证据 |
| `format-support-preview/index.html` | 独立中文预览，页首可切换英文；不需要 npm |
| `docs/formats/validation-report.json` | 本包实际检查记录及 Not Run 项 |

表内加粗表示已实现的解析／派生计算／输出，具体取决于记录类型；不表示所有阶段和科研验收均通过。候选格式是建议，不是项目承诺。审阅基线固定为 2026-10-27 的提交，数据审阅日期为 2026-11-06。

本包使用 JSON 与 Python 标准库，不需要 PyYAML。JSON Schema 另附，但生成器本身不依赖第三方 jsonschema 包。

## 在交付目录内即可运行的检查

```powershell
python tools/generate_format_docs.py --check
python -m unittest discover -s tests -p test_format_docs.py -v
```

这里没有原仓库的 README，因此先不要在交付目录里运行 `--sync-readmes`。复制到仓库并添加标记后，再按集成任务书更新 README。Astro 页面需要原仓库的主题、页脚和锁定依赖，独立预览通过不代表 Astro 集成构建已通过。
