# S05 钌配合物的范德华表面投影

在本目录生成 `reference.xyz`，即可将 61 个原子与投影网格按计算时的朝向叠合。

1. 从 Multiwfn 作者的下载页取得 **2026.9.20 Windows 版**，解压后找到 `examples/excit/Ru(bpy3)2+.gjf`。保留原文件和换行。几何来源为 Multiwfn 随附示例，遵循上游使用条件。[Multiwfn 下载页](https://www.umsyar.com/multiwfn/download.html)
2. 在本目录打开终端，使用 Python 3 运行以下命令，把引号内的路径替换为实际文件路径。转换器只用标准库，保留原子顺序、坐标轴和 Å 单位。

   ```powershell
   python make_reference_xyz.py "解压目录/examples/excit/Ru(bpy3)2+.gjf"
   ```

3. 命令成功会显示 61 个原子并生成 `reference.xyz`。在 QCBlender 中导入 XYZ，选中分子，从外部分析结果的表面投影入口载入 `distmap.txt`、`scan.json`、`mwfn_log.txt` 和 `validity.csv`。保持导入时的分子朝向。61 × 41 网格应有 1,406 点命中、1,095 点未命中，零基网格点 (30, 20) 的有符号扫描深度为 −4.10 Å。`independent-reference.csv` 可逐点核对扫描结果。

原 GJF 的 SHA-256 为 `14301ca8539eec56dd179a153027ba7b14a7f4628714b049d7340af4c3baea06`。教学用 XYZ 的 SHA-256 为 `5e1db3d93b708c6ce2678692e0f927f05f59ae71a61f08dbed00d8756923bebb`。转换时会核对两者；输入身份不符时，请核对下载版本和文件路径。

本目录的项目原创扫描数据与独立数值对照署名 QCBlender contributors，采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。Multiwfn 示例的几何坐标由读者从上游取得。
