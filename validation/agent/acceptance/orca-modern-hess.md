# ORCA 6.1.0 真实 OUT/HESS 配对验收

日期：2026-10-31。范围：pentane TT 的真实现代配对、必要读取修复、隔离候选及原生 Blender 验证。任务：[规格](../../../.scratch/orca-modern-hess/spec.md)。

## 当前交付身份

- 源码：`6b4d734d3543e873dee487dfb41e771ed8ac98f3`；随后合入的 main 文档整理及本次收尾未改变产品实现。
- 完整候选：`outputs/candidates/orca-modern-hess/1/qcblender-0.1.0.zip`，51,093,827 bytes，SHA-256 `eaed1407d3070c6a902b0fca4151dd4eb4a0308801cf2fdc2ff95cb7a34d0ac7`。
- 可编辑工程：`outputs/projects/orca-modern-hess/pentane.blend` 与同名 `.qcdata/`。当前配对输入位于 `validation/shared/data/public/orca-v1/orca6.1-pentane.{out,hess}`。
- 原始证据位于 `validation/agent/reports/2026-10-31/orca-modern-hess/evidence/`；`preservation.json` 为保全映射。收据保留执行时路径，按映射定位当前文件。

## 来源与兼容范围

[Kinisot 固定提交](https://github.com/patonlab/Kinisot/tree/b1969d5164b1ef69a5a51d46c60bea8b952925a2/tests/data/orca)的 pentane_TT.out/hess。上游 README 明确为 Bobby Paton 的真实同次计算，OUT 实际版本 6.1.0、方法 r2SCAN-3c OPT FREQ；MIT 许可及 README 原件、原始字节 SHA-256 均随样例保存于 [sources.json](../../shared/data/public/orca-v1/sources.json)。未使用同库的合成 Claisen 数据。

OUT 已有证据版本：4.0.1.2、5.0.0、6.0.1、6.1.0。HESS 配对已验版本：4.0.1.2 和 6.1.0；独立旧 3.0.2 Raman 布局保留原证据。本组无 Raman，不宣称现代 HESS 全版本兼容或 6.1.0 Raman 已验证。

读取修复：识别明确表头的六列 `wavenumber eps Int TX TY TZ`；允许同一有序构型的整体平移，保存原点差异；校验质量和所有现有模式。现代 IR 经配对 OUT 的数值及单位核对后，保留 HESS 高精度 Int，例如首个振动 `0.00005399 km/mol`，不被 OUT 的 `0.00` 覆盖。无配套 OUT 时单位保持 `unknown`。

## 实际结果

| 检查 | 结果与证据 |
| --- | --- |
| 真实源与完整原始值 | **Passed**：17 个原子；2,601 个 Hessian 元素、2,601 个模式分量、51 个频率、306 个 IR 值独立从原始文本解码逐值核对；Hessian 对称差为 0。`science.json`；可复用脚本 `tools/verify_orca_modern_hess.py` |
| 坐标及 OUT 配对 | **Passed**：允许共同平移；OUT 打印精度内残差最大约 5.35e-7 Å，频率差最大约 0.0049012 cm⁻¹，正常模式差最大约 5e-7。独立 bohr 常数换算差约 2.33e-9 Å，验证容差 3e-9 Å，未改产品换算常数 |
| 定向回归与负例 | **Passed**：20 项、0 failures/errors/skips；包含旧样例、现代配对、无 OUT、错误 IR/质量/内部几何及未知六列表头。`green2/checks-tests.json`。仅模块说明文字后来调整，测试与实现不变，复用原结果 |
| 完整构建、隔离安装 | **Passed**：`final/build.json`、`candidate.json`、`isolated-install.json`。复用已有锁定 wheels，完整生成节点资产，无新依赖 |
| Blender 导入与振动 | **Passed**：Blender 5.1.1，原生后台 CLI，实际安装模块；位移数组与显示属性一致，3,010 个求值顶点，改变相位后的最大坐标差 0.3627839 Å。`product.json`、`native/` |
| 渲染与保存冷重开 | **Passed**：`pentane.png` 已由 Agent 查看；PID 25636 保存、PID 39020 新进程重开，全部数组摘要、源身份、单位、模式 6 一致。`cold/` 与 `product.json` |
| 保全 | **Passed**：工程、报告和脚本 38 文件逐字节核对；相对 `.qcdata` 绑定保持不变。`preservation.json` |
| 本次 GUI 点击 | **Not Run**：交互代码无变化；复用 [Ester 验收](ester-adoption.md)的 ORCA HESS 导入入口。本次实际数据和显示由上述原生 CLI 验证 |
| 独立人工/科研验收、日常安装、公开发布 | **Not Run**：不在本任务范围 |

历史失败保留在 `baseline.json`、`red/`、`green/`（若有）及构建重试收据中。原缺陷为六列 IR 布局拒绝；初次科学校验脚本的函数名及换算常数容差已修正，未作为产品缺陷。首次候选输出目录受沙箱写入限制，获自动审查允许后重试成功，未改变 ACL。

复现使用仓库开发入口及现有 Blender Python/science 环境；独立原始值核对使用 `tools/verify_orca_modern_hess.py --site <已有 science 目录> --report <报告路径>`。Blender 案例脚本见证据中的 `blender_verify.py`，其执行目录路径按保全映射调整。本地归档标签为 `archive/2026-10-31/test/orca-modern-hess`。

## 本地收尾

本任务已快进合入 main。依赖副本清理先被自动审批拒绝；补充全部文件创建时间窗口、无链接父目录、候选逐字节副本及隔离安装 PID 的证据后获准执行，4,270 文件、269,660,571 bytes 已删除，见 `cleanup-copies.json`；主共享环境和候选未动。

此前标准 `finish` **Failed**：旧临时 `.qcdata/datasets/06631c83939c04b6f310f93de811e390691284533286db6216476745a32646eb/` 返回 `Permission denied`。2026-10-31 经用户明确授权排查并修复 ACL 后解决：管理员读取的原 ACL 禁止继承，仅授予所有者、SYSTEM 和 Administrators 完全访问；所有者为沙箱离线账户，普通执行账户不在允许范围内。原 ACL 及管理员 PID 保存于 `finish-retry/acl-repair-result.json`；无法据此确定是哪一步设置了该 ACL。先核对 38 个保全文件，再仅对该目录执行 `icacls /reset` 恢复继承成功，没有更改所有者。

最终标准 `finish` **Passed**：74 个剩余文件（878,613 bytes）已归档并逐成员验证，工作树正常移除，已合并分支 `test/orca-modern-hess` 经 `branch -d` 删除，原注释归档标签保持提交 `357d61180ae8bb1e359ea7277ca5c9e03bfdecc8`。收据为 `finish-final/orca-modern-hess-archive.json`，同目录 ZIP 保留剩余临时证据。主目录 `outputs/projects/orca-modern-hess/` 的完整工程和最终候选保留。当前仅余 main 工作树与分支；本次未重复运行未受影响的产品测试。
