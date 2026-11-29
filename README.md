# 六视图 / Model Six Views

[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](https://www.apache.org/licenses/LICENSE-2.0)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)
[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)

为 3D 模型生成正交六视图的命令行工具。将模型文件拖放至可执行文件即可输出
`front / back / left / right / top / bottom` 六张正交投影图。

下图为程序生成的示例模型（`docs/demo_knot.obj`，可由 `docs/make_demo.py` 重建）的六视图输出：

![六视图示例](docs/screenshot.png)

```
模型.obj  ->  模型_六视图\
                  front.png
                  back.png
                  left.png
                  right.png
                  top.png
                  bottom.png
```

渲染器基于 numpy 与 Pillow 实现，采用 CPU 软件光栅化，不依赖 GPU 或 OpenGL。

默认仅输出六视图，其余功能均需通过参数显式启用。

---

## 适用场景

从游戏资源或第三方工程中提取的模型，通常只需快速确认外观比例，而不必启动完整的
建模软件。本工具面向此类需求，提供批量化、无交互的六视图输出。

此类模型常见两个问题：一是每件服装、配件均为独立对象，叠合渲染后无法辨识；
二是携带多级 LOD，导致同一造型重复输出。工具针对这两点提供了部件筛选与 LOD
过滤参数。

---

## 快速开始

### 使用发行版

从 [Releases](https://github.com/agwp8/model-six-views/releases) 下载 `six-views.exe`，将模型文件拖放至该程序。

首次运行时会列出参数表并等待输入；直接回车表示仅输出六视图，也可在此时键入参数。

### 从源码运行

```bash
pip install -r requirements.txt
python views.py 模型.obj
```

---

## 支持的格式

| 扩展名 | 读取方式 | 额外依赖 |
|---|---|---|
| `.obj` | 内置解析器 | 无 |
| `.fbx` `.dae` `.glb` `.gltf` `.stl` `.ply` `.3ds` | 内置 Assimp | 无 |
| `.blend` | Blender 2.79 及以下：内置 Assimp 直接读取<br>Blender 2.80 及以上：调用本地 Blender | 2.79 以下不需要；2.80 以上需安装 Blender |

`.blend` 需要区分版本：Blender 2.80 调整了文件内部结构，Assimp 无法解析，
因此 2.80 及以上版本的 `.blend` 必须通过本地 Blender 转换（后台 `-b` 模式，不占用显卡），支持 Blender 2.80 起的各版本，转换脚本会在新旧导出 API 之间自动回退；
2.79 及更早版本可由内置解析器直接读取，无需安装任何外部程序。

Assimp 无法处理含非 ASCII 字符的路径，因此程序会先将输入复制至纯英文临时目录再解析。
源文件路径包含中文不受影响。


---

## 参数

在命令行中提供参数时不会出现交互提示。

### 输出

| 参数 | 说明 |
|---|---|
| `-size 1080` | 单图边长（像素），默认 720 |
| `-format png` | 输出格式：`png` / `jpg` / `webp` |
| `-quality 92` | jpg / webp 质量 |
| `-out D:\输出\%name%` | 指定输出目录，`%name%` 替换为模型名 |
| `-zip` | 输出后打包为 zip |
| `-open` | 完成后打开输出目录 |

### 外观

| 参数 | 说明 |
|---|---|
| `-bg 26,26,30` | 背景色（RGB） |
| `-fg 220,190,180` | 表面基色（RGB） |
| `-edge 70,200,255` | 线框颜色（配合 `-wire`） |
| `-margin 0.94` | 取景比例，取值范围 0.5–1.0 |
| `-light 0.35,0.45,0.82` | 光照方向向量 |
| `-ambient 0.15` | 最暗面亮度，取值越大阴影越平 |
| `-alpha` | 透明背景 |
| `-wire` | 叠加线框 |
| `-persp` | 轻微透视（默认正交） |

### 视角与转台

| 参数 | 说明 |
|---|---|
| `-turntable 24` | 额外输出 24 张环视图（每 15°） |
| `-gif` | 将环视图合成为 `turntable.gif` |
| `-gif-duration 80` | GIF 每帧时长（毫秒），0 表示自动 |
| `-sheet` | 额外输出 2×3 拼图 |
| `-grid 10` | 背景参考网格，10 格 |
| `-grid-step 0.5` | 网格间距（模型单位），优先于 `-grid` |

### 几何修正

| 参数 | 说明 |
|---|---|
| `-up z` | 模型上轴：`z`（默认）或 `y` |
| `-flip x,y` | 镜像指定轴 |
| `-scale 1.0` | 显示缩放 |

### 多部件

| 参数 | 说明 |
|---|---|
| `-split` | 每个部件单独输出至 `parts/01_Belt/` 等目录 |
| `-only Body,Hair` | 仅渲染名称匹配的部件（模糊匹配，不区分大小写） |
| `-hide Jacket,Boots` | 排除名称匹配的部件 |
| `-skip-lod` | 跳过 LOD1 / LOD2 / LOD3 |

### 其他

| 参数 | 说明 |
|---|---|
| `-enc auto` | obj / mtl 文本编码：`auto` / `utf8` / `gbk` |
| `-quiet` | 仅输出错误信息 |
| `-help` | 显示帮助 |
| `-blender PATH` | 指定 blender.exe 路径（仅 `.blend` 需要） |

---

### 参考网格（可选）

默认不绘制，启用后会在背景上画等距网格，用于判断尺寸与比例。

- `-grid N`：按格数划分，间距 = 模型最长边 / N
- `-grid-step X`：按模型单位直接指定间距，优先于 `-grid`

单位来源：`.blend` 读取场景单位设置（米制标 `m`、英制标 `ft`、未设置标模型单位）；
`.obj` / `.fbx` / `.glb` 等格式没有可靠的单位信息，一律标注为**模型单位**。

![参考网格](docs/grid.jpg)

`.blend` 例子：场景里一个 1 m 立方、一个 0.5 m 立方，网格间距 0.5 m。

```
> six-views.exe blocks.blend -grid-step 0.5 -up y
  网格：间距 0.5 m
  顶点数 16，面数 24
```

大立方占两格、小立方占一格，可以直接读出尺寸：

![米制网格示例](docs/grid-units.png)


## 配置文件

在可执行文件同目录放置 `config.cfg`，其中的参数将自动生效，拖放时不再提示输入。

```ini
# 常用组合
-split -skip-lod -size 1080
```

保持全部注释状态时，每次拖放均会显示参数表。可参考
[config.example.cfg](config.example.cfg)。

---

## 常见问题

**部件名称显示为乱码，`-only` / `-hide` 无法匹配**

源文件通常为 GBK 编码，添加 `-enc gbk`。

**提示“未找到 Blender”**

程序会按以下顺序查找 `blender.exe`：`-blender` 参数 → `BLENDER_PATH` 环境变量 →
`PATH` → `Program Files` 下的安装 → **Steam 库**（含非系统盘的库）→ 注册表中 `.blend` 的打开命令 → 各磁盘常见目录。

若均未找到，程序会**提示输入完整路径**，输入一次即写入 `config.cfg`，后续无需重复输入。
直接回车则表示放弃，此时可改用 `.obj`：在 Blender 中导出后重新运行。

**模型呈现躺倒或侧翻**

模型并非 Z 轴朝上，添加 `-up y`，或使用 `-flip` 调整。

**Windows Defender 报告威胁**

PyInstaller 单文件打包的常见误报。可从源码运行，或自行构建。

**能否输出带贴图的图像**

`.obj` 会自动加载同名 `.mtl` 及贴图。其他格式目前仅输出灰模。

**是否需要显卡**

不需要，全部为 CPU 软件光栅化。

---

## 从源码构建

```bat
pip install -r requirements.txt
build.bat
```

产物为 `dist\six-views.exe`（单文件）。

---

## 与同类工具的对比

| 工具 | 能力 | 与本工具的差异 |
|---|---|---|
| Blender | 完整的建模与渲染能力 | 体积大，需手动设置正交相机；批量输出需自行编写脚本 |
| AssetStudio / AssetRipper | 资源预览与导出 | 预览为透视视图，不输出规范六视图；批量出图需另写脚本 |
| trimesh / pyrender | 脚本化渲染 | 需自行实现相机、光照、坐标轴；pyrender 依赖 OpenGL |
| 在线 3D 查看器 | 浏览器内查看 | 需联网上传文件，无批量输出与部件筛选 |
| 本工具 | 六视图、环视、部件筛选 | 单文件，无外部依赖，纯 CPU，支持批处理与 GBK 模型 |

本工具的定位是补充而非替代：适用于“快速确认外观”与“批量出图”两类需求。

---

## 相关工具与致谢

本项目的实现与使用流程依赖以下开源项目：

| 项目 | 用途 | 许可 |
|---|---|---|
| [Assimp](https://github.com/assimp/assimp) | 解析 FBX / DAE / GLB 等格式 | BSD-3（已打包） |
| [Blender](https://www.blender.org/) | `.blend` 转换后端（可选） | GPL（外部调用，未打包） |
| [AssetRipper](https://github.com/AssetRipper/AssetRipper) | 从 Unity 资源中还原模型与贴图 | GPL-3（外部工具，未打包） |
| [UnityPy](https://github.com/K0lb3/UnityPy) | 直接读取 Unity 资源包 | MIT（文档引用，未打包） |

典型的完整流程：

```
游戏资源  --AssetRipper / UnityPy-->  .obj / .fbx  --本工具-->  六视图 PNG
```

模型提取的具体步骤见 [docs/提取模型.md](docs/提取模型.md)。

---

## 开发方式

本项目在 AI 辅助下完成。代码结构、渲染实现、参数设计与文档均经过与 AI 编程助手的
多轮协作产出，由维护者负责审阅、测试与最终决定。

- 全部代码在发布前经过实际运行验证
- 第三方依赖及其许可条款已逐一核对，见 [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md)
- 本仓库不包含由 AI 生成的模型、图片或其他素材

如对某段实现有疑问，欢迎通过 issue 讨论。

## 许可

Copyright 2026 agwp8

本项目采用 [Apache License 2.0](LICENSE) 发布。

简要说明：

- 允许商用、修改、分发、再许可，也可用于闭源项目
- 需保留版权声明、许可文本及 [NOTICE](NOTICE) 文件
- 修改过的文件需注明已修改
- 贡献者就其贡献授予专利许可，使用者不会因专利被追溯起诉
- 不授予本项目名称与商标的使用权

所打包的第三方组件、许可条款及全文见 [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md)。

## 声明

本工具为中立的技术工具，仅对用户本地已有的模型文件执行几何投影与光栅化。
与任何游戏、引擎或软件厂商均无关联，未获其授权、赞助或认可。

- **结果为近似预览**：光照为简化模型，不含 PBR 材质、阴影烘焙与后期处理，
  不适用于工程测量、尺寸复核等精度要求
- **不保证物理尺寸**：网格与单位标注依赖源文件自带信息（仅 `.blend` 可靠），
  其余格式一律标注为模型单位，工具不对实际尺寸作任何保证
- **不附带任何资源**：仓库与发行包不含模型、贴图或游戏内容，
  也不包含任何解密、破解或绕过技术保护措施的代码
- **使用者自负责任**：不针对任何特定内容或用途设计，使用者应自行确认所处理资源的
  来源与授权合法，并自行承担使用后果
- **无担保**：软件按「原样」提供，不附带任何明示或默示担保（详见 [LICENSE](LICENSE) 第 7 条）
