# 第三方组件与许可

本项目以 **Apache License 2.0** 发布（见 [LICENSE](LICENSE) 与 [NOTICE](NOTICE)）。
以下为所用组件的许可概览，完整文本见各组件上游仓库。

---

## 一、打包进 exe 的组件

| 组件 | 版本 | 许可 | 说明 |
|---|---|---|---|
| Python | 3.11 | PSF-2.0 | 解释器本身 |
| NumPy | 2.2.6 | BSD-3-Clause | 数值与几何运算 |
| Pillow | 13.0.0 | MIT-CMU | PNG/JPG 读写 |
| assimp_py | 1.1.0 | MIT | Assimp 的 Python 封装 |
| Assimp | 5.x | BSD-3-Clause | FBX/DAE/GLB 等格式解析 |
| PyInstaller bootloader | 6.22.3 | GPL-2.0-or-later WITH Bootloader-exception | 打包器运行时 |

### PyInstaller 说明

PyInstaller 本身为 GPL-2.0-or-later，但附带 **Bootloader Exception**：
允许用其构建并分发**任意许可**（含商业、闭源）的程序。
因此本项目的 exe 按 Apache-2.0 分发，不受 GPL 约束。

---

## 二、仅作为外部工具调用（未打包）

| 组件 | 许可 | 说明 |
|---|---|---|
| Blender | GPL-2.0-or-later | 仅在转换 `.blend` 时以独立进程调用，不构成链接 |
| AssetRipper | GPL-3.0 | 文档中推荐用户自行下载 |
| UnityPy | MIT | 文档中作为示例代码引用 |

---

## 三、CI 使用

| Action | 许可 |
|---|---|
| actions/checkout | MIT |
| actions/setup-python | MIT |
| actions/upload-artifact | MIT |
| softprops/action-gh-release | MIT |

---

## 四、传递依赖（随 wheel 分发，未修改）

**Pillow wheel 内含**：zlib（Zlib）、libjpeg-turbo（IJG/BSD-3）、FreeType（FTL/GPL-2.0）、
libtiff（libtiff）、libwebp（BSD-3）、OpenJPEG（BSD-2）、Little CMS（MIT）、HarfBuzz（MIT）。

**NumPy wheel 内含**：OpenBLAS（BSD-3-Clause）。

---

## 五、分发义务

分发本项目的 exe 或修改版时，须保留本文件与 `LICENSE`，
并可访问上述各组件的上游仓库以获取完整许可文本。
