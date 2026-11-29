# 更新日志

格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，
版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [1.0.0] - 2026-11-29

### 许可

- 采用 Apache License 2.0，并新增 `NOTICE` 文件列明第三方署名

### 修复

- Blender 查找范围过窄导致 `.blend` 报“未找到”：现依次检查 `-blender` 参数、`BLENDER_PATH` 环境变量、`PATH`、`Program Files`、注册表关联及磁盘常见目录；仍失败时- 自动查找 Blender 失败时，改为提示输入完整路径，并写入配置文件供后续复用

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
