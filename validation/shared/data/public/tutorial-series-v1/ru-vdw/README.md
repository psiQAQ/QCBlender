# S05 钌配合物的范德华表面投影

在本目录生成 `reference.xyz`，即可将 61 个原子与投影网格按计算时的朝向叠合。

1. 从 Multiwfn 作者的下载页选择含示例的二进制包，解压其中的 `examples/excit/Ru(bpy3)2+.gjf`。Windows 也可以直接解压 Linux ZIP 中的这个文件。**2026.11.29 Linux ZIP** 中的示例与录制时使用的 **2026.9.20 Windows 版** 逐字节相同。保留文件原有的换行，坐标按 Multiwfn 上游使用条件取得。[作者下载页](http://sobereva.com/multiwfn/download.html) · [已核对示例的 2026.11.29 ZIP](http://sobereva.com/multiwfn/misc/Multiwfn_2026.11.29_bin_Linux.zip)
2. 在本目录打开终端，使用 Python 3 运行以下命令，把引号内的路径替换为实际文件路径。转换器只用标准库，保留原子顺序、坐标轴和 Å 单位。

   ```powershell
   python make_reference_xyz.py "解压目录/examples/excit/Ru(bpy3)2+.gjf"
   ```

3. 命令成功会显示 61 个原子并生成 `reference.xyz`。在 QCBlender 中导入 XYZ，选中分子，从外部分析结果的表面投影入口载入 `distmap.txt`、`scan.json`、`mwfn_log.txt` 和 `validity.csv`。保持导入时的分子朝向。61 × 41 网格应有 1,406 点命中、1,095 点未命中，零基网格点 (30, 20) 的有符号扫描深度为 −4.10 Å。`independent-reference.csv` 可逐点核对扫描结果。

原 GJF 的 SHA-256 为 `14301ca8539eec56dd179a153027ba7b14a7f4628714b049d7340af4c3baea06`。教学用 XYZ 的 SHA-256 为 `5e1db3d93b708c6ce2678692e0f927f05f59ae71a61f08dbed00d8756923bebb`。转换时会核对两者；输入身份不符时，请核对下载版本和文件路径。

本目录的项目原创扫描数据与独立数值对照署名 QCBlender contributors，采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。Multiwfn 示例的几何坐标由读者从上游取得。
