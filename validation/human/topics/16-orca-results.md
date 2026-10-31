# 16. ORCA OUT 与 HESS 结果

[返回教程目录](../SOP.md#topics)

路径均相对教程材料根目录。先完成[安装](../SOP.md#install)。本专题读取现成结果，不需要安装或运行 ORCA。

> OUT 是 ORCA 的文本输出；HESS 包含 Hessian、原子、频率及正常模式等原生数据。OUT 与 HESS 的能量和模式各有来源，配对后仍分别保留。

## 1. 导入已验证的现代 OUT

1. 用主线的导入入口打开 `shared/data/public/orca-v1/orca6-dvb-ir.out`。在计算段弹窗核对 ORCA **6.0.1** 和结束状态，选择该段后完成导入。
2. 选中原子对象，在 **科学结果（Scientific Results）** 点击 **刷新（Refresh）**。查看 **Vibrational modes** 及 **ORCA IR raw values**，区分 IR 原生 `eps`、`Int`、`T²` 和 T 分量。
3. 在模式列表选择源模式 `6`，核对约 `43.87 cm^-1` 的原生频率；再显示该模式的位移。截图保存至 `human/screenshots/ORCA06-native-modes.png`。

![ORCA 6.0.1 的原生模式号、频率及分列保留的 IR 物理量](../screenshots/ORCA06-native-modes.png)

原生模式号可能从 0 开始，不能把列表第几行当作源模式编号。只有原文明确打印 `km/mol` 的 `Int` 列用于本轮普通 IR 展宽；未知单位或缺失强度保留为缺失，不由 eps/T² 猜算，也不补成 0。

## 2. 读取现代 Raman 活性

1. 分别导入 `shared/data/public/orca-v1/orca5-dvb-raman.out` 或 `shared/data/public/orca-v1/orca6-dvb-raman.out`。
2. 在计算段与科学记录中核对版本分别为 **5.0.0**、**6.0.1**；在 **科学结果（Scientific Results）** 查看 **ORCA RAMAN raw values**。
3. 对静态极化率响应依据完整的结果，按[专题 13](13-spectra.md#3-按激光与温度换算非共振-raman)设置 **532 nm、298.15 K、Gaussian、FWHM 16 cm^-1、频率缩放 1** 后导出 Raman。

Raman 活性采用 `angstrom^4/amu`，去偏振比无量纲；它们与换算后的 Stokes 权重分别保存。静态响应未知时，仅保留原始表，不能假定适用非共振换算。6.0.1 例的原始输入 `shared/data/public/orca-v1/orca6-dvb-raman.inp` 随材料保留，可用于核对计算设置，不要求重新计算。

## 3. 导入真实 OUT/HESS 配对

1. 打开 `shared/data/public/orca-v1/orca4-ts.hess`。
2. 在导入对话框的 **HESS 配套 OUT（可选）（HESS paired OUT (optional)）** 选择 `shared/data/public/orca-v1/orca4-ts.out`，使用第 1 计算段。截图保存至 `human/screenshots/ORCA04-hess-pair.png`。

![ORCA 4.0.1.2 的真实 HESS 与配对 OUT 选择](../screenshots/ORCA04-hess-pair.png)

3. 完成导入，核对版本 **4.0.1.2**，查看约 `-503.235928 cm^-1` 的虚频模式。位移的显示归一化只调节观看尺度，不再次把原生模式做质量加权。
4. 在结果表核对能量、电荷、偶极等 OUT 记录与 HESS 模式各自的来源。若原子顺序、坐标或频率不一致，停止配对并找回对应结果，不用不同计算的文件凑成一对。

这份旧版 IR 表的 T² 单位未明确，因而不能把它标成 `km/mol` 或生成普通 IR 强度谱。HESS 单独读取时保留其原生模式；缺少 OUT 伴随信息不会从别的作业继承。

## 4. 读取 ORCA 6.1.0 的现代配对

沿用上一节入口，打开 `shared/data/public/orca-v1/orca6.1-pentane.hess`，配套 OUT 选择同目录 `orca6.1-pentane.out`。这是 pentane TT 的真实 r2SCAN-3c OPT FREQ 结果：17 个原子、45 个振动模式，源模式 6 约为 `111.887579 cm^-1`。

现代 HESS 的 IR 表为 `wavenumber eps Int TX TY TZ` 六列。成功配对并核对数值后，`Int` 的单位依据 OUT 的明确标注为 `km/mol`；保留 HESS 原始精度，例如首个振动的强度为 `0.00005399`，不能用 OUT 舍入后的 `0.00` 覆盖。单独打开 HESS 时单位仍为 `unknown`。这组文件不含 Raman，不能用于验证 6.1.0 Raman。

ORCA 可平移 HESS 的坐标原点。配对允许所有原子共同平移，记录两个原点的差异，仍拒绝原子顺序、质量、内部几何、频率或正常模式不符的文件。

## 适用范围与保存

本轮有真实证据的范围是 **OUT 4.0.1.2/5.0.0/6.0.1/6.1.0**，以及 **4.0.1.2 和 6.1.0 的 OUT/HESS 配对**。其他版本仍未验证，不宣称所有 5/6 版本 HESS 都兼容。这里不提供 ORCA NEB 或 Molden 轨道求值。

多作业文件按当前选定计算段读取，不跨作业补几何；失败或中断计算保留状态及已打印记录，不标为收敛的成功结果。输入来源和许可见 [sources.json](../../shared/data/public/orca-v1/sources.json)，分发样例时保留同目录 cclib、RMG-Py 和 Kinisot 许可证。

表格与二维图按[统一结果与 CSV/SVG](../SOP.md#scientific-results)导出。工程保存与缺失来源处理沿用[共同保存方法](../SOP.md#save)和[工程来源恢复](../SOP.md#source-recovery)。
