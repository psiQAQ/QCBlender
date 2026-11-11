<a id="12-gaussian-日志优化振动与-nbo"></a>
# 12. Gaussian 日志与几何优化

[返回教程目录](../SOP.md#topics)

对比同一优化任务的初始构型和收敛构型，并用电子能量、力和位移的源记录说明优化是否达到阈值。把构型对照图与收敛表一起保存。反应路径和沿路径的 Mayer 键级接续 [IRC 专题](07-irc-mayer.md)。

先完成[安装](../SOP.md#install)并[准备新工程](../SOP.md#new-scene)。路径均相对于教程材料根目录。每次换对象后重新打开其对象属性。

## 目录

- [导入优化计算段](#step-01)
- [创建优化轨迹视图](#step-02)
- [切步并比较收敛记录](#step-03)
- [出图与重开](#figure-output)
- [附录：参数、原理与输入规范](#appendix)
- [振动、NBO 对应步骤](#vibration)

<a id="optimization"></a>
## 选择计算段并浏览优化

<a id="step-01"></a>
### 1. 导入优化计算段

详细说明见[附录 A1：理解计算段、静态构型与优化轨迹](#appendix-step-01)。

1. 点击 **N 侧栏 → 导入与导出 → 导入 → 导入 Gaussian / ORCA / Cube / XYZ**。
2. 选择文件 `shared/data/public/gaussian-v2/P02/water_neutral_nbo_opt_freq.out`。
3. 在 **选择 Gaussian 计算段（Choose Gaussian Calculation）** 弹窗中：
   - **计算段（Calculation）**：设为第 `1` 段（包含 Opt 任务）
4. 确认后生成原子对象并命名为 **P02-opt-source**。截图保存至 `human/screenshots/P02-gaussian-job-selection.png`。

![Gaussian日志第1计算段的Opt任务、正常结束状态与ambiguous静态能量选择](../screenshots/P02-gaussian-job-selection.png)

<a id="step-02"></a>
### 2. 创建优化轨迹视图

详细说明见[附录 A2：区分优化步与动画帧](#appendix-step-02)。

1. 选中 **P02-opt-source** 并打开对象属性。
2. 展开 **优化轨迹（Optimization Trajectory）**，点击 **创建优化轨迹视图（Create Optimization View）**。
3. 将生成的轨迹对象命名为 **P02-optimization**。隐藏原静态分子，确认轨迹共包含 5 步弛豫。

<a id="step-03"></a>
### 3. 切换优化步并比较收敛记录

详细说明见[附录 A3：理解优化能量与收敛条件](#appendix-step-03)。

1. 保持 **P02-optimization** 活动，在 **优化轨迹** 面板中点击 **下一步（Next）** 依次浏览各步。
2. 切换至第 5 步（最终收敛构型）：
   - 能量回显：`-74.9659012171 hartree`
   - 力与位移收敛项全部显示收敛达标。
3. 截图保存至 `human/screenshots/P02-optimization-step.png`。

![第5优化步的水分子、电子能量和源收敛记录](../screenshots/P02-optimization-step.png)

4. 点击 **导出数据与参数摘要**，选择 `optimization`，导出 `optimization_steps.csv`、`optimization_convergence.csv` 与 `metadata.json`。两份 CSV 包含能量、状态和收敛记录，不含完整原子坐标。

<a id="figure-output"></a>
## 出图与重开

把初始步和末步分别停在原始构型上出图。两幅图沿用同一观察方向和分子样式，在图注注明各自的源优化步。旁附能量与收敛导出表，力和位移的阈值沿用源日志。按[共同保存方法](../SOP.md#save)退出重开，用 **优化轨迹** 切回两步，复核构型、能量、收敛记录和步数。

<a id="appendix"></a>
## 附录：参数、原理与输入规范

<a id="appendix-step-01"></a>
### A1. 理解计算段、静态构型与优化轨迹

> 计算段是日志中具有明确方法、基组、任务和状态的一次计算上下文。这里第 1 段优化构型，第 2 段在优化后的构型上计算频率和 NBO。

导入第 1 段先得到它的静态原子视图。优化的逐步数据仍保留在该数据集中，下一步另建轨迹视图浏览；选择计算段时不会从另一段继承缺失构型。

<a id="appendix-step-02"></a>
### A2. 区分优化步与动画帧

> 优化步记录程序寻找较低能量构型的过程，步号不是物理时间，也不是 Blender 时间轴帧号。

轨迹视图按当前优化步读取源构型。创建它不会删除静态来源对象；再次选静态对象时，重新打开对象属性，避免误把固定的属性面板当成当前对象。

<a id="appendix-step-03"></a>
### A3. 理解优化能量与收敛条件

> 电子总能量对应当前方法和构型；零点能与热校正是其他记录，不能作为本表电子能量的替代值。

每项收敛记录给出实际值、阈值和是否达到标准，按源日志解释。只看到能量降低不能代替完整的优化收敛判断。导出保留全部源步；在界面中切到第 5 步不会把导出范围缩成一行。

## 振动与 NBO 步骤入口

<a id="vibration"></a>
<a id="选择振动并导出-ir-数据"></a>

- [选择振动并导出 IR 数据](18-vibration.md#vibration)

<a id="step-04"></a>
<a id="4-导入频率计算段"></a>

- [4. 导入频率计算段](18-vibration.md#step-01)

<a id="step-05"></a>
<a id="5-选择振动模式并播放"></a>

- [5. 选择振动模式并播放](18-vibration.md#step-02)

<a id="step-06"></a>
<a id="6-查看位移矢量并导出-ir"></a>

- [6. 查看位移矢量并导出 IR](18-vibration.md#step-03)

<a id="nbo"></a>
<a id="查看-nbo-与-e2"></a>

- [查看 NBO 与 E(2)](08-ets-nocv.md#nbo)

<a id="step-07"></a>
<a id="7-导入指定计算段的-nbo-块"></a>

- [7. 导入指定计算段的 NBO 块](08-ets-nocv.md#step-06)

<a id="step-08"></a>
<a id="8-浏览和筛选-nbo-记录"></a>

- [8. 浏览和筛选 NBO 记录](08-ets-nocv.md#step-07)

<a id="vibration-output"></a>
<a id="单周期与振动输出"></a>

- [单周期与振动输出](18-vibration.md#vibration-output)

<a id="step-09"></a>
<a id="9-设置一个显示周期并导出-png-序列或-mp4"></a>

- [9. 设置一个显示周期并导出 PNG 序列或 MP4](18-vibration.md#step-04)

<a id="appendix-step-04"></a>
<a id="a4-理解谐振动频率与-ir-强度"></a>

- [A4. 理解谐振动频率与 IR 强度](18-vibration.md#appendix-step-01)

<a id="appendix-step-05"></a>
<a id="a5-区分源模式与显示振幅"></a>

- [A5. 区分源模式与显示振幅](18-vibration.md#appendix-step-02)

<a id="appendix-step-07"></a>
<a id="a6-理解-nbo块编号与参考构型"></a>

- [A6. 理解 NBO、块编号与参考构型](08-ets-nocv.md#appendix-nbo-source)

<a id="appendix-step-08"></a>
<a id="a7-区分行位置源轨道号与-e2-单位"></a>

- [A7. 区分行位置、源轨道号与 E(2) 单位](08-ets-nocv.md#appendix-nbo-records)

<a id="appendix-step-09"></a>
<a id="a8-显示周期取景与媒体恢复"></a>

- [A8. 显示周期、取景与媒体恢复](18-vibration.md#appendix-step-03)
