# 更新日志

格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，
版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [1.0.2] - 2026-11-29

### 新增

- 参考网格：`-grid N` 按格数、`-grid-step X` 按模型单位指定间距；`.blend` 会读取场景单位（米制/英制），其余格式标注为模型单位

  ![参考网格](docs/grid.jpg)

  上图：`-grid 8 -sheet`，八个格子对应模型最长边的八等分。

### 修复

- `-sheet` 拼图背景未跟随 `-bg`，始终使用默认深色

## [1.0.1] - 2026-11-29

### 修复

**Blender 桥接**

- 导出 API 按版本回退：优先 `wm.obj_export`（3.2+），失败则退回
  `export_scene.obj`（2.80–3.x），解决旧版本直接 `AttributeError` 的问题
- 转换前清洗场景：排除非网格对象（灯光、相机、Empty）、视图或渲染隐藏的对象，
  以及 `UCX_` / `UBX_` / `collision` 等碰撞盒与辅助物体
- `.blend` 内打包的贴图在导出前落盘到 `textures/`，并以 `path_mode='COPY'` 一并写出
- 查找范围扩展：`-blender` 参数 → `BLENDER_PATH` → `PATH` → `Program Files` →
  **Steam 库（含非系统盘）** → 注册表 `.blend` 关联 → 各磁盘常见目录
- 全部未命中时改为提示输入路径，并写入配置文件供后续复用

**贴图渲染**

- 修复 `render_one` 与 `render` 之间参数重复包装导致的崩溃，
  此前任何带 UV 的模型都会渲染失败
- 支持多材质：按 `usemtl` 逐面映射贴图，不再只取 `.mtl` 中的第一张
- UV 采样按取模处理，支持平铺 UV（超出 0–1 的坐标）
- 带 Alpha 通道的贴图按阈值镂空，用于头发、睫毛、叶片等
- 透明像素改在深度写入前剔除，修复前景镂空贴图把后方模型"抠穿"的问题
- 贴图表面参与光照计算，不再呈现无明暗的平涂效果

**其他**

- `.blend` 分为两条路径：2.79 及更早版本尝试由内置 Assimp 读取（未实测），2.80 及以上调用本地 Blender 转换
- `.mtl` 路径查找增加规范化与反斜杠兼容，支持文件名含空格

**完整变更**：https://github.com/agwp8/model-six-views/compare/v1.0.0...v1.0.1

## [1.0.0] - 2026-11-29

### 新增

- 正交六视图输出（front / back / left / right / top / bottom）
- 内置 Assimp，支持 `.fbx` `.dae` `.glb` `.gltf` `.stl` `.ply` `.3ds`
- `.blend` 通过本地 Blender 后台模式转换
- 转台环视（`-turntable`）与 GIF 合成（`-gif`）
- 多部件处理：`-split`、`-only`、`-hide`、`-skip-lod`
- 外观控制：背景色、表面色、线框色、取景比例、光照方向、环境光
- 输出控制：尺寸、格式（png/jpg/webp）、质量、输出目录、zip 打包
- 几何修正：上轴、镜像、缩放
- 文本编码控制（`-enc`），解决 GBK 编码模型部件名乱码
- 交互式参数表：拖放后可直接输入参数
- 配置文件支持，可固定常用参数

### 许可

- 采用 Apache License 2.0，并新增 `NOTICE` 文件列明第三方署名
