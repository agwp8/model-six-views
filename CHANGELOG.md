# 更新日志

格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，
版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [1.0.0] - 2026-11-29

### 许可

- 采用 Apache License 2.0，并新增 `NOTICE` 文件列明第三方署名

### 修复

- 贴图表面参与光照计算，不再呈现无明暗的平涂效果
- 透明像素改在深度写入前剔除，修复前景镂空贴图把后方模型"抠穿"的问题
- `.mtl` 路径查找增加规范化与反斜杠兼容
- 贴图采样按 Wrap 处理 UV（`u % 1.0`），支持平铺 UV
- `.obj` 支持多材质：按 `usemtl` 逐面映射贴图，不再只取第一张
- 带 Alpha 通道的贴图按阈值镂空，用于头发、睫毛、叶片等
- Blender 查找新增 Steam 库支持：读取注册表 `HKCU\Software\Valve\Steam` 与 `libraryfolders.vdf`，覆盖装在非系统盘的 Steam 库
- Blender 查找范围过窄导致 `.blend` 报“未找到”：现依次检查 `-blender` 参数、`BLENDER_PATH` 环境变量、`PATH`、`Program Files`、注册表关联及磁盘常见目录；仍失败时- 自动查找 Blender 失败时，改为提示输入完整路径，并写入配置文件供后续复用

### 修复

- Blender 桥接脚本按版本回退：优先 `wm.obj_export`（3.2+），失败则退回 `export_scene.obj`（2.80–3.x），
  解决旧版本 Blender 直接 `AttributeError` 的问题
- 导出前清洗场景：排除非网格对象、视图/渲染隐藏对象、以及 `UCX_` 等碰撞盒与辅助物体
- `.blend` 内打包的贴图导出前落盘到 `textures/`，并通过 `path_mode='COPY'` 一并写出
- 修复贴图渲染路径的参数错误（`render_one` 与 `render` 之间双重包装），此前任何带 UV 的模型都会渲染失败
- 贴图查找支持 `textures/` 子目录与相对路径

### 新增

- `.blend` 分为两条路径：2.79 及更早版本由内置 Assimp 直接读取（无需 Blender），2.80 及以上版本调用本地 Blender 转换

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
