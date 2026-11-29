# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
#
# views.py — 六视图出图工具
# 将 3D 模型渲染为正交六视图（front / back / left / right / top / bottom），
# 并支持环视图、多部件分离、外观与输出参数控制。
#
# Copyright 2026 agwp8
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""
模型六视图输出工具

用法：将模型文件拖放至可执行文件，或在命令行中指定。
    six-views.exe model.obj                       仅输出六视图
    six-views.exe model.obj -turntable 24         附加 24 张环视图
    six-views.exe model.obj -turntable 24 -gif    环视图与 GIF
    six-views.exe -size 1080 -alpha model.obj     1080 像素与透明背景
    six-views.exe -wire -sheet model.obj          线框与拼图


支持格式：
    .obj                                  内置解析器
    .fbx/.dae/.glb/.gltf/.stl/.ply/.3ds   内置 Assimp
    .blend                                需本地安装 Blender
"""
import os
import re
import sys
import math
import glob
import shutil
import subprocess
import tempfile

import numpy as np
from PIL import Image

# ---------------------------------------------------------------- 参数
CFG = {
    'turntable': 0,
    'gif': False,
    'wire': False,
    'alpha': False,
    'persp': False,
    'size': 720,
    'sheet': False,
    'blender': None,
    'split': False,
    'only': None,
    'hide': None,
    'skiplod': False,
    'enc': 'auto',
    'bg': [26, 26, 30],        # 背景色
    'fg': [220, 190, 180],     # 表面基色
    'edge': [70, 200, 255],    # 线框颜色
    'margin': 0.94,            # 取景留白（0.5~1.0）
    'light': [0.35, 0.45, 0.82],  # 光照方向
    'ambient': 0.15,           # 最暗面亮度（环境光）
    'up': 'z',                 # 模型上轴：z 或 y
    'flip': '',                # 轴向镜像，如 x / y / x,z
    'scale': 1.0,              # 坐标缩放
    'format': 'png',           # png / jpg / webp
    'quality': 92,             # jpg/webp 质量
    'out': None,               # 自定义输出目录
    'zip': False,              # 输出后打包 zip
    'open': False,             # 完成后打开目录
    'gif_duration': 0,         # GIF 每帧毫秒，0=自动
    'quiet': False,            # 安静模式
    'help': False,             # 打印帮助后退出
    'grid': 0,                 # 参考网格帧数（0=关闭）
    'grid_step': 0.0,          # 网格间距（模型单位，0=按 grid 自动）
    'grid_alpha': False,       # 网格是否画在透明背景上
    '_unit': '',               # 源文件单位说明（如 m / 单位）
}

DEFAULT_CFG = dict(CFG)

PARAM_TABLE = '''可用参数（留空并回车 = 仅输出六视图）
  -split                 每个部件分别输出
  -only Body,Hair        仅渲染名称匹配的部件
  -hide Jacket,Boots     排除名称匹配的部件（如服装、配件）
  -skip-lod              跳过 LOD1/2/3，仅保留最高精度
  -turntable 24          额外输出 24 张环视图（每 15 度）
  -gif                   将环视图合成为 GIF
  -wire                  叠加线框
  -alpha                 透明背景
  -persp                 轻微透视（默认正交）
  -size 1080             单图边长（像素），默认 720
  -sheet                 额外输出 2x3 拼图
  -grid 10               背景参考网格，10 格
  -grid-step 0.5         网格间距（模型单位），优先于 -grid
  -enc gbk               文本编码：auto / utf8 / gbk，默认 auto

  ── 外观 ──
  -bg 26,26,30           背景色（RGB）
  -fg 220,190,180        模型表面基色（RGB）
  -edge 70,200,255       线框颜色（配合 -wire）
  -margin 0.94           取景比例，取值 0.5-1.0
  -light 0.35,0.45,0.82  光照方向
  -ambient 0.15          最暗面亮度（环境光）

  ── 几何 ──
  -up z                  模型上轴：z（默认）或 y
  -flip x                镜像指定轴：x / y / z / x,z
  -scale 1.0             显示缩放

  ── 输出 ──
  -out D:\输出\%name%    指定输出目录
  -format jpg            输出格式：png / jpg / webp
  -quality 92            jpg/webp 质量
  -gif-duration 80       GIF 每帧时长（毫秒），0 为自动
  -zip                   输出后生成 zip 压缩包
  -open                  完成后打开输出目录
  -quiet                 仅输出错误信息

示例：  -split -skip-lod -size 1080
'''

FLAGS = {'-gif', '-wire', '-alpha', '-persp', '-sheet', '-split', '-skip-lod',
         '-zip', '-open', '-quiet', '-help', '-h'}
VALUED = {'-turntable', '-size', '-blender', '-only', '-hide', '-enc', '-grid', '-grid-step',
          '-bg', '-fg', '-edge', '-margin', '-light', '-ambient', '-up',
          '-flip', '-scale', '-format', '-quality', '-out', '-gif-duration'}


def _config_tokens():
    """读取 exe 同目录的 六视图.cfg（每行一个参数，支持 # 注释）"""
    base = os.path.dirname(os.path.abspath(
        sys.executable if getattr(sys, 'frozen', False) else __file__))
    for fn in ('六视图.cfg', 'views.cfg'):
        p = os.path.join(base, fn)
        if os.path.exists(p):
            toks = []
            try:
                for line in open(p, encoding='utf-8-sig'):
                    line = line.split('#')[0].strip()
                    if line:
                        toks += line.split()
                if toks:
                    print('  已加载配置文件 %s：%s' % (fn, ' '.join(toks)))
            except Exception as e:
                print('  配置文件读取失败：', e)
            return toks
    return []


def parse_args(argv):
    argv = _config_tokens() + list(argv)
    files, i = [], 0
    while i < len(argv):
        a = argv[i]
        if a in FLAGS:
            CFG[a[1:].replace('-', '')] = True
        elif a in VALUED:
            key = a[1:]
            if i + 1 < len(argv):
                raw = argv[i + 1]
                try:
                    if key in ('turntable', 'size', 'quality', 'gif-duration', 'grid'):
                        CFG[key] = int(raw)
                    elif key == 'grid-step':
                        CFG['grid_step'] = float(raw)
                        CFG[key.replace('-', '_')] = int(raw)
                    elif key in ('margin', 'scale'):
                        CFG[key] = float(raw)
                    elif key in ('bg', 'fg', 'edge'):
                        CFG[key] = [int(x) for x in raw.split(',')][:3]
                    elif key == 'light':
                        CFG[key] = [float(x) for x in raw.split(',')][:3]
                    elif key == 'ambient':
                        CFG[key] = float(raw)
                    else:
                        CFG[key] = raw
                except Exception as e:
                    print('  参数 %s 的值无效：%s（%s）' % (key, raw, e))
                i += 1
        elif not a.startswith('-'):
            files.append(a)
        i += 1
    return files


# ---------------------------------------------------------------- Blender 桥
def find_blender():
    """按优先级查找 blender.exe"""
    # 1) 命令行 / 配置文件指定
    if CFG.get('blender') and os.path.exists(CFG['blender']):
        return CFG['blender']

    # 2) 环境变量
    for env in ('BLENDER_PATH', 'BLENDER'):
        v = os.environ.get(env)
        if v and os.path.exists(v):
            return v

    # 3) PATH
    try:
        w = shutil.which('blender')
        if w:
            return w
    except Exception:
        pass

    cands = []

    # 4) Program Files 下的任意版本
    for base in (os.environ.get('ProgramFiles'),
                 os.environ.get('ProgramFiles(x86)'),
                 os.environ.get('LOCALAPPDATA', '') + r'\Programs'):
        if not base or not os.path.isdir(base):
            continue
        cands += glob.glob(os.path.join(base, 'Blender Foundation', '*', 'blender.exe'))
        cands += glob.glob(os.path.join(base, 'Blender*', 'blender.exe'))
        cands += glob.glob(os.path.join(base, 'Steam', 'steamapps', 'common', 'Blender', 'blender.exe'))

    # 4b) Steam 安装的 Blender（含其他盘的库）
    steam_roots = []
    try:
        import winreg
        for val in ('SteamPath', 'SteamExe'):
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\\Valve\\Steam') as k:
                    v = winreg.QueryValueEx(k, val)[0]
                steam_roots.append(v)
            except OSError:
                pass
    except Exception:
        pass

    libs = []
    for sr in steam_roots:
        sr = sr.replace('/', '\\')
        if sr.lower().endswith('.exe'):
            sr = os.path.dirname(sr)
        libs.append(sr)
        for vdf in (os.path.join(sr, 'steamapps', 'libraryfolders.vdf'),
                    os.path.join(sr, 'config', 'libraryfolders.vdf')):
            try:
                txt = open(vdf, encoding='utf-8', errors='ignore').read()
            except Exception:
                continue
            for m in re.finditer(r'"path"\s*"([^"]+)"', txt):
                libs.append(m.group(1).replace('\\\\', '\\'))
            break

    for lib in libs:
        cands.append(os.path.join(lib, 'steamapps', 'common', 'Blender', 'blender.exe'))

    # 各盘的常见 Steam 库位置
    try:
        import string
        for letter in string.ascii_uppercase:
            for sub in ('SteamLibrary', 'Steam', 'Games\\SteamLibrary',
                        'Steam\\steamapps'):
                cands.append(os.path.join(letter + ':' + os.sep, sub,
                                          'steamapps', 'common', 'Blender', 'blender.exe'))
    except Exception:
        pass

    # 5) 注册表里 .blend 的打开命令（可能指向旧路径，需校验）
    try:
        import winreg
        for root_key, sub in ((winreg.HKEY_CLASSES_ROOT, r'blendfile\shell\open\command'),
                              (winreg.HKEY_CURRENT_USER, r'Software\Classes\blendfile\shell\open\command')):
            try:
                with winreg.OpenKey(root_key, sub) as k:
                    cmd = winreg.QueryValueEx(k, '')[0]
            except OSError:
                continue
            m = re.search(r'"([^"]+\.exe)"|([A-Za-z]:\\[^"]*?\.exe)', cmd)
            if not m:
                continue
            path = m.group(1) or m.group(2)
            if os.path.exists(path):
                cands.append(path)
            else:
                # 关联可能指向旧路径，尝试同目录下的 blender\blender.exe
                d = os.path.dirname(path)
                cands.append(os.path.join(d, 'blender', 'blender.exe'))
                cands.append(os.path.join(d, 'Blender', 'blender.exe'))
    except Exception:
        pass

    # 6) 各盘符常见位置（只查固定盘，深度有限）
    try:
        import string
        for letter in string.ascii_uppercase:
            drive = letter + ':' + os.sep
            if not os.path.exists(drive):
                continue
            cands += [os.path.join(drive, 'blender', 'blender.exe'),
                      os.path.join(drive, 'Blender', 'blender.exe'),
                      os.path.join(drive, 'Program Files', 'Blender Foundation', 'Blender', 'blender.exe')]
            try:
                for sub in os.listdir(drive)[:400]:
                    low = sub.lower()
                    if 'blender' in low:
                        cands.append(os.path.join(drive, sub, 'blender.exe'))
            except OSError:
                pass
    except Exception:
        pass

    for c in cands:
        if c and os.path.exists(c):
            return c
    return None


BLENDER_SCRIPT = r'''
import sys, os, bpy

argv = sys.argv[sys.argv.index("--") + 1:]
src, dst = argv[0], argv[1]
outdir = os.path.dirname(dst)

print("[views] Blender", bpy.app.version_string)
try:
    us = bpy.context.scene.unit_settings
    print("[views] units %s %.9g" % (us.system, us.scale_length))
except Exception:
    pass

# ---------- 1. 载入 ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
ext = src.lower().rsplit(".", 1)[-1]
if ext == "blend":
    bpy.ops.wm.open_mainfile(filepath=src)
elif ext == "fbx":
    bpy.ops.import_scene.fbx(filepath=src)
elif ext in ("glb", "gltf"):
    bpy.ops.import_scene.gltf(filepath=src)
elif ext == "dae":
    bpy.ops.wm.collada_import(filepath=src)
elif ext == "stl":
    bpy.ops.import_mesh.stl(filepath=src)
elif ext == "ply":
    bpy.ops.import_mesh.ply(filepath=src)
elif ext == "3ds":
    bpy.ops.import_scene.autodesk_3ds(filepath=src)
else:
    raise SystemExit("unsupported format: " + ext)

# ---------- 2. 清洗：只留可见网格 ----------
# 排除：非网格（灯光/相机/空物体）、视图或渲染隐藏、碰撞盒/布尔块/辅助物体、空网格
SKIP_PREFIX = ("ucx_", "ubx_", "usp_", "ucp_", "collision", "collider",
               "boolean", "cutter", "helper", "proxy", "bounds",
               "lattice", "armature", "rig_proxy")
removed = []
for ob in list(bpy.data.objects):
    name = ob.name.lower()
    drop = ob.type != 'MESH' or bool(ob.hide_viewport) or bool(ob.hide_render) \
        or name.startswith(SKIP_PREFIX)
    if not drop:
        me = ob.data
        if me is None or len(me.polygons) == 0:
            drop = True
    if drop:
        removed.append(ob.name)
        try:
            bpy.data.objects.remove(ob, do_unlink=True)
        except Exception:
            pass
if removed:
    head = ", ".join(removed[:8])
    more = "" if len(removed) <= 8 else " ..."
    print("[views] 已排除 %d 个对象: %s%s" % (len(removed), head, more))

if not any(o.type == 'MESH' for o in bpy.data.objects):
    raise SystemExit("cleanup left no mesh")

# ---------- 3. 贴图：打包的/内存里的先落到磁盘 ----------
texdir = os.path.join(outdir, "textures")
try:
    os.makedirs(texdir, exist_ok=True)
except Exception:
    pass

saved = 0
for img in list(bpy.data.images):
    if img.name in ("Render Result", "Viewer Node"):
        continue
    try:
        fn = os.path.basename(img.filepath) if img.filepath else ""
        if not fn:
            fn = img.name.replace(" ", "_") + ".png"
        if "." not in fn:
            fn += ".png"
        tpath = os.path.join(texdir, fn)
        need = bool(img.packed_file) or not img.filepath
        if not need:
            try:
                need = not os.path.exists(bpy.path.abspath(img.filepath))
            except Exception:
                need = True
        if need:
            img.file_format = "PNG"
            img.filepath_raw = tpath
            img.save()
            saved += 1
        else:
            img.filepath = bpy.path.abspath(img.filepath)
    except Exception as e:
        print("[views] 贴图跳过 %s: %s" % (img.name, e))
if saved:
    print("[views] 已导出贴图 %d 张 -> textures/" % saved)

# ---------- 4. 导出 OBJ（多版本回退） ----------
base_kw = dict(filepath=dst, export_uv=True, export_normals=True,
               export_selected_objects=False)
attempts = []

# Blender 3.2+ / 4.x：C++ 导出器
attempts.append(("wm.obj_export(materials=bool)",
                 lambda: bpy.ops.wm.obj_export(**dict(base_kw, export_materials=True, path_mode='COPY'))))
attempts.append(("wm.obj_export(materials=enum)",
                 lambda: bpy.ops.wm.obj_export(**dict(base_kw, export_materials='EXPORT', path_mode='COPY'))))
attempts.append(("wm.obj_export(minimal)",
                 lambda: bpy.ops.wm.obj_export(**base_kw)))

# Blender 2.80 - 3.x：旧版 Python 导出器
attempts.append(("export_scene.obj(legacy)",
                 lambda: bpy.ops.export_scene.obj(
                     filepath=dst, use_materials=True, use_uvs=True,
                     use_normals=True, use_selection=False, path_mode='COPY')))
attempts.append(("export_scene.obj(legacy,minimal)",
                 lambda: bpy.ops.export_scene.obj(filepath=dst, use_materials=True)))

last_err = None
for label, call in attempts:
    try:
        call()
        if os.path.exists(dst) and os.path.getsize(dst) > 0:
            print("[views] 导出方式: %s" % label)
            break
    except (AttributeError, TypeError, RuntimeError) as e:
        last_err = "%s -> %s" % (label, e)
        continue
else:
    raise SystemExit("obj export failed; last error: %s" % last_err)

if not os.path.exists(dst):
    raise SystemExit("obj export produced no file")
'''


def _cfg_path():
    """返回可执行文件同目录下应当写入的配置文件路径"""
    base = os.path.dirname(os.path.abspath(
        sys.executable if getattr(sys, 'frozen', False) else __file__))
    return os.path.join(base, '六视图.cfg')


def _remember_blender(path):
    """把 blender 路径写进配置文件，下次直接使用"""
    target = _cfg_path()
    line = '-blender %s' % path
    try:
        existing = ''
        if os.path.exists(target):
            existing = open(target, encoding='utf-8-sig').read()
        if line in existing:
            return
        with open(target, 'a', encoding='utf-8', newline='\n') as f:
            if existing and not existing.endswith('\n'):
                f.write('\n')
            f.write('\n# 以下由程序自动添加\n')
            f.write(line + '\n')
        print('  已写入配置：%s' % target)
    except Exception as e:
        print('  写入配置失败：%s' % e)


def ask_blender_path():
    """交互询问 blender.exe 路径"""
    print()
    print('  需要 Blender 才能读取 .blend 文件，但未能自动找到。')
    print('  请输入 blender.exe 的完整路径（直接回车则放弃）：')
    try:
        ans = input('  > ').strip().strip('"').strip("'")
    except EOFError:
        return None
    if not ans:
        return None
    if not os.path.exists(ans):
        print('  路径不存在：%s' % ans)
        return None
    if os.path.isdir(ans):
        cand = os.path.join(ans, 'blender.exe')
        if os.path.exists(cand):
            ans = cand
        else:
            print('  该目录下没有 blender.exe')
            return None
    _remember_blender(ans)
    return ans


def convert_with_blender(src):
    """用 Blender 把任意格式转成 OBJ，返回 (obj_path, cleanup_fn)"""
    bl = find_blender()
    if not bl:
        bl = ask_blender_path()
    if not bl:
        raise RuntimeError(
            '未找到 Blender，无法读取 .blend 文件。可任选一种方式：\n'
            '  1) 在配置文件中加入：-blender D:\\blender\\blender.exe\n'
            '  2) 设置环境变量 BLENDER_PATH 指向 blender.exe\n'
            '  3) 在 Blender 中导出为 .obj 后再运行本工具')
    tmpdir = tempfile.mkdtemp(prefix='views_')
    dst = os.path.join(tmpdir, 'converted.obj')
    script = os.path.join(tmpdir, 'conv.py')
    with open(script, 'w', encoding='utf-8') as f:
        f.write(BLENDER_SCRIPT)
    print('  正在通过 Blender 转换，首次执行耗时较长')
    r = subprocess.run([bl, '-b', '--factory-startup', '--python', script, '--', src, dst],
                       capture_output=True, timeout=600)
    out = (r.stdout or b'').decode('utf-8', 'replace')
    for line in out.splitlines():
        if '[views]' not in line:
            continue
        info = line.split('[views]', 1)[1].strip()
        if info.startswith('units '):
            parts = info.split()
            if len(parts) >= 3:
                system, scale = parts[1], parts[2]
                if system == 'METRIC' and abs(float(scale) - 1.0) < 1e-9:
                    CFG['_unit'] = 'm'
                elif system == 'METRIC':
                    CFG['_unit'] = 'm（1 单位 = %s 米）' % scale
                elif system == 'IMPERIAL':
                    CFG['_unit'] = 'ft'
            continue
        print('  ' + info)

    if not os.path.exists(dst):
        raw = (r.stderr or r.stdout or b'')
        msg = raw.decode('utf-8', 'replace')[-800:]
        raise RuntimeError('Blender 转换失败：\n' + msg)
    return dst, tmpdir


# ---------------------------------------------------------------- 编码
ENC_MAP = {'utf8': 'utf-8', 'utf-8': 'utf-8', 'gbk': 'gbk',
           'gb18030': 'gb18030', 'ansi': 'gbk', 'latin1': 'latin-1'}


def _detect_encoding(path):
    raw = open(path, 'rb').read(262144)
    for enc in ('utf-8-sig', 'utf-8', 'gbk', 'gb18030'):
        try:
            raw.decode(enc)
            return enc
        except UnicodeDecodeError:
            continue
    return 'latin-1'


def _open_text(path):
    """按 -enc 配置打开文本；auto 时自动判断 utf8/gbk"""
    enc = str(CFG.get('enc') or 'auto').lower()
    if enc == 'auto':
        enc = _detect_encoding(path)
    else:
        enc = ENC_MAP.get(enc, enc)
    return open(path, 'r', encoding=enc, errors='ignore')


# ---------------------------------------------------------------- 读取
def load_obj(path):
    """返回部件列表 [(name, v, f, vt, ft), ...]

    标准 OBJ 的顶点索引是全局的，所以两遍扫描：
      第一遍收集所有 v/vt，并按 o/g 把面归组
      第二遍每组只取用到的顶点，重编成局部索引
    """
    GV, GT = [], []
    groups = []          # [(name, [((vi,ti)x3, matname), ...])]
    cur_name, cur_faces = 'default', []
    cur_mat = ''

    with _open_text(path) as f:
        for line in f:
            if line.startswith('v '):
                p = line.split()
                GV.append((float(p[1]), float(p[2]), float(p[3])))
            elif line.startswith('vt '):
                p = line.split()
                GT.append((float(p[1]), float(p[2])))
            elif line.startswith('usemtl '):
                cur_mat = line[7:].strip()
            elif line.startswith('o ') or line.startswith('g '):
                name = line[2:].strip() or 'default'
                if name != cur_name:
                    if cur_faces:
                        groups.append((cur_name, cur_faces))
                    cur_name, cur_faces = name, []
            elif line.startswith('f '):
                verts = []
                for t in line.split()[1:]:
                    q = t.split('/')
                    vi = int(q[0]) - 1
                    if vi < 0:
                        vi += len(GV)
                    ti = int(q[1]) - 1 if len(q) > 1 and q[1] else -1
                    if ti < 0 and GT:
                        ti = -1
                    elif ti < 0:
                        ti = -1
                    verts.append((vi, ti))
                for i in range(1, len(verts) - 1):
                    cur_faces.append(((verts[0], verts[i], verts[i + 1]), cur_mat))
    if cur_faces:
        groups.append((cur_name, cur_faces))

    parts = []
    for name, faces in groups:
        vmap, tmap = {}, {}
        vlist, tlist = [], []
        fl, ftl, fmat = [], [], []
        for tri, mat in faces:
            idx, tidx = [], []
            for vi, ti in tri:
                if vi not in vmap:
                    vmap[vi] = len(vlist)
                    vlist.append(GV[vi] if 0 <= vi < len(GV) else (0.0, 0.0, 0.0))
                idx.append(vmap[vi])
                if ti >= 0 and 0 <= ti < len(GT):
                    if ti not in tmap:
                        tmap[ti] = len(tlist)
                        tlist.append(GT[ti])
                    tidx.append(tmap[ti])
                else:
                    tidx.append(-1)
            fl.append(tuple(idx))
            ftl.append(tuple(tidx))
            fmat.append(mat)
        if not fl:
            continue
        v = np.asarray(vlist, float)
        f = np.asarray(fl, np.int32)
        vt = np.asarray(tlist, float) if tlist else np.zeros((0, 2))
        ft = np.asarray(ftl, np.int32) if tlist else np.zeros((0, 3), np.int32)
        parts.append((name, v, f, vt, ft, fmat))
    return parts


def find_textures(obj_path):
    """返回 {材质名: RGBA 数组}，键为空串表示默认材质"""
    d = os.path.dirname(obj_path)
    mtl = None
    with _open_text(obj_path) as f:
        for line in f:
            if line.startswith('mtllib '):
                raw = line.split(None, 1)[1].strip().strip('"')
                raw = raw.replace('\\', '/')
                for cand in (os.path.normpath(os.path.join(d, raw)),
                             os.path.normpath(os.path.join(d, os.path.basename(raw)))):
                    if os.path.exists(cand):
                        mtl = cand
                        break
                break
    if not mtl or not os.path.exists(mtl):
        return {}

    out = {}
    cur = ''
    with _open_text(mtl) as f:
        for line in f:
            line = line.strip()
            if line.lower().startswith('newmtl '):
                cur = line[7:].strip()
            elif line.lower().startswith('map_kd'):
                rel = line.split(None, 1)[1].strip().split('#')[0].strip().strip('"')
                cands = [
                    os.path.join(d, os.path.basename(rel)),
                    os.path.join(d, 'textures', os.path.basename(rel)),
                    os.path.join(d, rel.replace('\\', '/').lstrip('./')),
                    os.path.join(d, rel.replace('\\', '/')),
                ]
                if os.path.isabs(rel):
                    cands.append(rel)
                for p in cands:
                    try:
                        if not os.path.exists(p):
                            continue
                        im = Image.open(p)
                        if im.mode in ('RGBA', 'LA', 'P'):
                            arr = np.asarray(im.convert('RGBA'), float) / 255.0
                        else:
                            arr = np.asarray(im.convert('RGB'), float) / 255.0
                        out[cur] = arr
                        break
                    except Exception:
                        continue
    return out


def find_texture(obj_path):
    """兼容旧接口：返回第一张贴图（RGB）"""
    tx = find_textures(obj_path)
    for v in tx.values():
        return v[:, :, :3] if v.ndim == 3 and v.shape[2] > 3 else v
    return None


# ---------------------------------------------------------------- 变换
def _orient(v):
    """按 -up / -flip / -scale 调整顶点"""
    v = np.array(v, float, copy=True)
    if str(CFG.get('up', 'z')).lower() == 'y':
        v = v[:, [0, 2, 1]].copy()
        v[:, 1] *= -1
    for ax in str(CFG.get('flip') or '').split(','):
        ax = ax.strip().lower()
        if ax == 'x':
            v[:, 0] = -v[:, 0]
        elif ax == 'y':
            v[:, 1] = -v[:, 1]
        elif ax == 'z':
            v[:, 2] = -v[:, 2]
    sc = float(CFG.get('scale') or 1.0)
    if sc != 1.0:
        v *= sc
    return v


def _draw_grid(img, size, step_px):
    """在背景上画等距网格，对齐到视图中心（即模型包围盒中心）"""
    if step_px < 4:
        return
    base = np.array(CFG['bg'], float) / 255.0
    col = np.clip(base * 1.75 + 0.035, 0, 1)
    axis = np.clip(base * 2.6 + 0.10, 0, 1)
    c = size / 2.0
    k = 0
    while c + k * step_px <= size or c - k * step_px >= 0:
        x = int(round(c + k * step_px))
        if 0 <= x < size:
            img[:, x, :3] = axis if k == 0 else col
        if k:
            x2 = int(round(c - k * step_px))
            if 0 <= x2 < size:
                img[:, x2, :3] = col
        y = int(round(c + k * step_px))
        if 0 <= y < size:
            img[y, :, :3] = axis if k == 0 else col
        if k:
            y2 = int(round(c - k * step_px))
            if 0 <= y2 < size:
                img[y2, :, :3] = col
        k += 1
        if k * step_px > size:
            break


# ---------------------------------------------------------------- 渲染
def render(v, f, u_ax, v_ax, d_ax, size, flip_u=False, flip_v=False,
           textured=None, wire=False, alpha=False, persp=False, d_sign=1.0):
    u = v[:, u_ax].copy()
    w = v[:, v_ax].copy()
    if flip_u:
        u = -u
    if flip_v:
        w = -w

    u -= (u.min() + u.max()) / 2
    w -= (w.min() + w.max()) / 2
    span = max(np.abs(u).max(), np.abs(w).max(), 1e-9)
    scale = float(CFG['margin']) * size / 2 / span
    px = u * scale + size / 2
    py = -(w * scale) + size / 2
    pz = v[:, d_ax] * d_sign

    img = np.zeros((size, size, 4), float)
    img[:, :, :3] = np.array(CFG['bg'], float) / 255.0
    img[:, :, 3] = 0.0 if alpha else 1.0
    if CFG.get('grid') or CFG.get('grid_step'):
        step_world = float(CFG.get('grid_step') or 0)
        if step_world > 0:
            _draw_grid(img, size, step_world * scale)
        else:
            _draw_grid(img, size, size / max(1, int(CFG.get('grid') or 1)))

    zb = np.full((size, size), -1e18)

    a, b, c = f[:, 0], f[:, 1], f[:, 2]
    X0, Y0, Z0 = px[a], py[a], pz[a]
    X1, Y1, Z1 = px[b], py[b], pz[b]
    X2, Y2, Z2 = px[c], py[c], pz[c]
    den = (Y1 - Y2) * (X0 - X2) + (X2 - X1) * (Y0 - Y2)
    sel = np.where(np.abs(den) > 1e-9)[0]
    if len(sel) == 0:
        return Image.fromarray((img * 255).astype(np.uint8))

    # 假光照
    wa, wb, wc = v[a], v[b], v[c]
    n = np.cross(wb - wa, wc - wa)
    ln = np.linalg.norm(n, axis=1) + 1e-9
    n = n / ln[:, None]
    L = np.array(CFG['light'], float)
    L = L / np.linalg.norm(L)
    shade = np.clip(np.abs(n @ L), float(CFG['ambient']), 1.0)
    base = np.array(CFG['fg'], float) / 255.0
    cols = np.stack([shade * base[0], shade * base[1], shade * base[2]], 1)

    order = sel[np.argsort((Z0 + Z1 + Z2)[sel] / 3.0)]

    texs = vtT = ftT = ftex = None
    if textured is not None:
        try:
            texs, vtT, ftT, ftex = textured
        except Exception:
            textured = None

    for i in order:
        x0, x1, x2 = X0[i], X1[i], X2[i]
        y0, y1, y2 = Y0[i], Y1[i], Y2[i]
        zs = (Z0[i], Z1[i], Z2[i])
        if persp:
            pass
        minx = max(int(math.floor(min(x0, x1, x2))), 0)
        maxx = min(int(math.ceil(max(x0, x1, x2))), size - 1)
        miny = max(int(math.floor(min(y0, y1, y2))), 0)
        maxy = min(int(math.ceil(max(y0, y1, y2))), size - 1)
        if minx > maxx or miny > maxy:
            continue
        gx, gy = np.meshgrid(np.arange(minx, maxx + 1) + .5, np.arange(miny, maxy + 1) + .5)
        l0 = ((y1 - y2) * (gx - x2) + (x2 - x1) * (gy - y2)) / den[i]
        l1 = ((y2 - y0) * (gx - x2) + (x0 - x2) * (gy - y2)) / den[i]
        l2 = 1 - l0 - l1
        m = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6)
        if not m.any():
            continue
        dep = zs[0] * l0 + zs[1] * l1 + zs[2] * l2
        sub = zb[miny:maxy + 1, minx:maxx + 1]
        upd = m & (dep > sub)
        if not upd.any():
            continue
        # ---- 先采样：拿到颜色与 alpha，再决定要不要写深度 ----
        color = cols[i]
        tex = None
        tri_uv = None
        if texs is not None and ftT is not None and i < len(ftT):
            ta, tb, tc = ftT[i]
            if ta >= 0 and tb >= 0 and tc >= 0:
                slot = int(ftex[i]) if (ftex is not None and ftex[i] >= 0) else 0
                if 0 <= slot < len(texs) and texs[slot] is not None:
                    tex = texs[slot]
                    tri_uv = (ta, tb, tc)

        if tex is not None:
            ta, tb, tc = tri_uv
            uu = vtT[ta, 0] * l0 + vtT[tb, 0] * l1 + vtT[tc, 0] * l2
            vv = vtT[ta, 1] * l0 + vtT[tb, 1] * l1 + vtT[tc, 1] * l2
            uu = np.mod(uu, 1.0)          # Wrap：支持平铺 UV
            vv = np.mod(vv, 1.0)
            th, tw = tex.shape[:2]
            ix = np.clip((uu * tw).astype(int), 0, tw - 1)
            iy = np.clip(((1.0 - vv) * th).astype(int), 0, th - 1)   # OBJ 左下原点 -> 数组左上
            smp = tex[iy, ix]
            if smp.ndim == 3 and smp.shape[2] > 3:
                talpha = smp[..., 3]
                upd = upd & (talpha >= 0.5)    # 透明像素完全不参与：不写深度、不写颜色
                if not upd.any():
                    continue
                rgb = smp[..., :3]
            else:
                rgb = smp
            color = rgb * shade[i]             # 贴图同样受光，保留立体感

        # ---- 深度测试通过才写入 ----
        sub[upd] = dep[upd]
        region = img[miny:maxy + 1, minx:maxx + 1]
        iy2, ix2 = np.where(upd)
        if np.ndim(color) == 1:
            region[iy2, ix2, :3] = color
        elif color.ndim == 3 and color.shape[:2] == upd.shape:
            region[iy2, ix2, :3] = color[upd]
        else:
            region[iy2, ix2, :3] = cols[i]
        if not alpha:
            region[iy2, ix2, 3] = 1.0

    if wire:
        _draw_edges(img, px, py, f, size, alpha)

    return Image.fromarray(np.clip(img * 255, 0, 255).astype(np.uint8))


def _draw_edges(img, px, py, f, size, alpha):
    """简单线段光栅，画三角形边"""
    step = max(1, len(f) // 6000)  # 面太多时抽稀
    for tri in f[::step]:
        for i in range(3):
            x0, y0 = px[tri[i]], py[tri[i]]
            x1, y1 = px[tri[(i + 1) % 3]], py[tri[(i + 1) % 3]]
            n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
            if n > 4000:
                continue
            xs = np.linspace(x0, x1, n)
            ys = np.linspace(y0, y1, n)
            xi = xs.astype(int).clip(0, size - 1)
            yi = ys.astype(int).clip(0, size - 1)
            img[yi, xi, :3] = np.array(CFG['edge'], float) / 255.0
            if not alpha:
                img[yi, xi, 3] = 1.0



# ---------------------------------------------------------------- Assimp 桥
def _ascii_tmp_dir():
    """找一个纯 ASCII 的临时目录（Assimp 处理不了中文路径）"""
    for cand in (tempfile.gettempdir(), r'C:\Windows\Temp', r'C:\views_tmp'):
        if all(ord(ch) < 128 for ch in cand):
            try:
                os.makedirs(cand, exist_ok=True)
                return cand
            except Exception:
                continue
    raise RuntimeError('找不到纯英文的临时目录')


def load_via_assimp(path):
    """用内置的 Assimp 读 fbx/dae/glb/gltf/stl/ply/3ds，返回 (v, f, vt, ft)"""
    import assimp_py

    tmp_root = _ascii_tmp_dir()
    work = tempfile.mkdtemp(prefix='asm_', dir=tmp_root)
    try:
        ext = os.path.splitext(path)[1].lower()
        dst = os.path.join(work, 'model' + ext)
        shutil.copyfile(path, dst)
        # 贴图也拷过去（Assimp 按相对路径找）
        src_dir = os.path.dirname(os.path.abspath(path))
        for fn in os.listdir(src_dir):
            if fn.lower().endswith(('.png', '.jpg', '.jpeg', '.tga', '.bmp', '.dds')):
                try:
                    shutil.copyfile(os.path.join(src_dir, fn), os.path.join(work, fn))
                except Exception:
                    pass

        scene = assimp_py.import_file(dst, 0)
        parts = []
        for m in scene.meshes:
            v = np.frombuffer(m.vertices, dtype=np.float32).reshape(-1, 3).astype(np.float64)
            idx = np.frombuffer(m.indices, dtype=np.uint32).reshape(-1, 3).astype(np.int32)
            if len(v) == 0 or len(idx) == 0:
                continue
            if m.texcoords:
                uv = np.frombuffer(m.texcoords[0], dtype=np.float32).reshape(-1, 2).astype(np.float64)
            else:
                uv = np.zeros((len(v), 2))
            name = getattr(m, 'name', '') or ('mesh%d' % len(parts))
            ft = np.arange(len(v), dtype=np.int32).reshape(-1, 3)
            parts.append((name, v, idx, uv, ft, None))
        if not parts:
            raise RuntimeError('未在模型中检测到网格数据')
        return parts
    finally:
        shutil.rmtree(work, ignore_errors=True)

# (名字, 横轴, 纵轴, 深度轴, 横向镜像, 纵向镜像, 深度符号)
VIEWS6 = [
    ('front', 0, 2, 1, False, False, -1.0),
    ('back', 0, 2, 1, False, False, 1.0),
    ('left', 1, 2, 0, False, False, -1.0),
    ('right', 1, 2, 0, False, False, 1.0),
    ('top', 0, 1, 2, False, False, 1.0),
    ('bottom', 0, 1, 2, False, False, -1.0),
]


# ---------------------------------------------------------------- 主流程
def merge_parts(parts):
    """把多个部件合并成一个整体"""
    if len(parts) == 1:
        p = parts[0]
        return p[1], p[2], p[3], p[4], (p[5] if len(p) > 5 else None)
    vs, fs, vts, fts, mats = [], [], [], [], []
    off_v, off_t = 0, 0
    for part in parts:
        name, v, f, vt, ft = part[:5]
        fmat = part[5] if len(part) > 5 else None
        vs.append(v)
        fs.append(f + off_v)
        vts.append(vt if vt.size else np.zeros((len(v), 2)))
        if ft.size:
            fts.append(ft + (off_t if off_t else 0))
        else:
            fts.append(np.zeros_like(f))
        mats.extend(fmat if fmat else [''] * len(f))
        off_v += len(v)
        off_t += len(vt) if vt.size else len(v)
    return (np.vstack(vs), np.vstack(fs), np.vstack(vts), np.vstack(fts), mats)


def render_one(v, f, vt, ft, outdir, tex=None, fmat=None):
    """渲染一个网格的六视图 + 可选环视"""
    size = CFG['size']
    v = _orient(v)
    os.makedirs(outdir, exist_ok=True)

    def save(name, im, ext=None):
        fmt = str(CFG.get('format') or 'png').lower()
        if ext is None:
            ext = '.png' if fmt == 'png' else '.' + fmt
        path = os.path.join(outdir, os.path.splitext(name)[0] + ext)
        if fmt in ('jpg', 'jpeg'):
            im.convert('RGB').save(path, quality=int(CFG.get('quality') or 92))
        elif fmt == 'webp':
            im.save(path, quality=int(CFG.get('quality') or 92))
        else:
            im.save(path)

    tex_arg = None
    if tex is not None and vt is not None and ft is not None and len(ft) == len(f):
        if isinstance(tex, dict):
            # 多材质：面 -> 贴图槽位
            slots, index = [], {}
            for m in (fmat or [''] * len(f)):
                if m not in index:
                    index[m] = len(slots)
                    slots.append(tex.get(m))
            # 缺贴图的材质回退到第一张可用贴图
            first = next((t for t in slots if t is not None), None)
            slots = [t if t is not None else first for t in slots]
            if first is not None:
                ftex = np.array([index[m] for m in (fmat or [''] * len(f))], np.int32)
                tex_arg = (slots, vt, ft, ftex)
        else:
            t3 = tex[:, :, :3] if (tex.ndim == 3 and tex.shape[2] > 3) else tex
            tex_arg = ([t3], vt, ft, np.zeros(len(f), np.int32))

    imgs6 = []
    for name, ux, vx, dx, fu, fv, ds in VIEWS6:
        im = render(v, f, ux, vx, dx, size, fu, fv, tex_arg,
                    CFG['wire'], CFG['alpha'], CFG['persp'], d_sign=ds)
        save(name + '.png', im)
        imgs6.append(im)
    print('  六视图输出完成：%s' % os.path.basename(outdir))

    if CFG['sheet']:
        _b = [int(x) for x in CFG['bg']]
        bg = (0, 0, 0, 0) if CFG['alpha'] else (_b[0], _b[1], _b[2], 255)
        sh = Image.new('RGBA', (size * 3, size * 2), bg)
        for i, im in enumerate(imgs6):
            sh.paste(im, ((i % 3) * size, (i // 3) * size), im)
        save('_拼图.png', sh)

    n = CFG['turntable']
    if n > 0:
        frames = []
        for k in range(n):
            ang = 2 * math.pi * k / n
            cy, sy = math.cos(ang), math.sin(ang)
            R = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]])
            vr = v @ R.T
            im = render(vr, f, 0, 2, 1, size, False, False, tex_arg,
                        CFG['wire'], CFG['alpha'], CFG['persp'], d_sign=1.0)
            save('turn_%03d.png' % k, im)
            frames.append(im)
        print('  环视输出完成，共 %d 张' % n)
        if CFG['gif']:
            if CFG['alpha']:
                bg = Image.new('RGBA', frames[0].size, (26, 26, 30, 255))
                frames = [Image.alpha_composite(bg, fr) for fr in frames]
            dur = int(CFG.get('gif_duration') or 0) or int(1000 / min(n, 20))
            frames[0].save(os.path.join(outdir, 'turntable.gif'), save_all=True,
                           append_images=frames[1:], duration=dur, loop=0)
            print('  turntable.gif ok')


def _safe(name):
    bad = '\\/:*?"<>|'
    out = ''.join('_' if c in bad else c for c in name).strip() or 'part'
    return out[:60]


def process(path):
    print('=' * 56)
    print('正在处理：', os.path.basename(path))
    tmpdir = None
    try:
        ext = os.path.splitext(path)[1].lower()
        obj_path = None
        if ext == '.obj':
            obj_path = path
            parts = load_obj(obj_path)
        elif ext == '.blend':
            # 先试内置 Assimp（适用于 Blender <= 2.79 的文件），失败再调 Blender
            try:
                parts = load_via_assimp(path)
                print('  已用内置解析器读取（Blender <= 2.79 格式），无需 Blender')
            except Exception:
                print('  内置解析器不支持该 .blend 版本（Blender 2.80 及以上），改用 Blender 转换')
                obj_path, tmpdir = convert_with_blender(path)
                parts = load_obj(obj_path)
        else:
            try:
                parts = load_via_assimp(path)
            except Exception as e:
                print('  Assimp 解析失败（%s），改用 Blender 转换' % e)
                obj_path, tmpdir = convert_with_blender(path)
                parts = load_obj(obj_path)

        # 过滤
        def _match(name, keys):
            n = name.lower()
            return any(k.strip().lower() and k.strip().lower() in n for k in keys)

        if len(parts) > 1:
            names = [p[0] for p in parts]
            print('  检测到 %d 个部件：%s%s' % (len(names), ', '.join(names[:12]),
                                        ' ...' if len(names) > 12 else ''))
        if CFG['only']:
            keys = str(CFG['only']).split(',')
            parts = [p for p in parts if _match(p[0], keys)]
            print('  -only "%s" 匹配 %d 个部件' % (CFG['only'], len(parts)))
        if CFG['hide']:
            keys = str(CFG['hide']).split(',')
            parts = [p for p in parts if not _match(p[0], keys)]
            print('  -hide "%s" 排除后剩余 %d 个部件' % (CFG['hide'], len(parts)))
        if CFG['skiplod']:
            parts = [p for p in parts if not re.search(r'LOD[1-9]', p[0], re.I)]
            print('  已跳过 LOD1+，剩余 %d 个部件' % len(parts))
        if not parts:
            print('  无可用网格，跳过该文件')
            return

        base = os.path.splitext(os.path.basename(path))[0]
        if CFG.get('out'):
            outdir = os.path.abspath(str(CFG['out']).replace('%name%', base))
        else:
            outdir = os.path.join(os.path.dirname(path), base + '_六视图')
        os.makedirs(outdir, exist_ok=True)

        def _finish(d):
            if CFG.get('zip'):
                try:
                    shutil.make_archive(d.rstrip('\\/'), 'zip', d)
                    print('  已生成压缩包：', d.rstrip('\\/') + '.zip')
                except Exception as e:
                    print('  压缩包生成失败：', e)
            if CFG.get('open'):
                try:
                    os.startfile(d)
                except Exception:
                    pass

        tex = None
        if obj_path:
            t = find_textures(obj_path)
            if t:
                tex = t
                print('  已加载材质贴图 %d 张' % len(t))

        if CFG['split'] and len(parts) > 1:
            print('  分离输出模式：%d 个部件分别输出' % len(parts))
            sub = os.path.join(outdir, 'parts')
            os.makedirs(sub, exist_ok=True)
            for i, part in enumerate(parts):
                name, v, f, vt, ft = part[:5]
                fmat = part[5] if len(part) > 5 else None
                print('  [%d/%d] %s (%d verts)' % (i + 1, len(parts), name, len(v)))
                render_one(v, f, vt, ft, os.path.join(sub, '%02d_%s' % (i + 1, _safe(name))), tex, fmat)
            print('  输出目录：', sub)
            _finish(sub)
        else:
            if len(parts) > 1:
                print('  检测到 %d 个部件，已合并渲染；如需分别输出请使用 -split' % len(parts))
            v, f, vt, ft, fmat = merge_parts(parts)
            if CFG.get('grid_step'):
                unit = CFG.get('_unit') or '模型单位'
                print('  网格：间距 %.4g %s' % (float(CFG['grid_step']), unit))
            elif CFG.get('grid'):
                span = float(np.max(v.max(0) - v.min(0))) if len(v) else 0.0
                n = max(1, int(CFG.get('grid') or 1))
                unit = CFG.get('_unit') or '模型单位'
                print('  网格：%d 格，间距 %.4g %s（模型最长边 %.4g）'
                      % (n, span / n, unit, span))
            print('  顶点数 %d，面数 %d' % (len(v), len(f)))
            render_one(v, f, vt, ft, outdir, tex, fmat)
            print('  输出目录：', outdir)
            _finish(outdir)
    finally:
        if tmpdir and os.path.isdir(tmpdir):
            shutil.rmtree(tmpdir, ignore_errors=True)


def pause(msg='按回车键退出……'):
    try:
        input(msg)
    except EOFError:
        pass


def _utf8_console():
    """把控制台切到 UTF-8，否则中文是乱码"""
    if os.name != 'nt':
        return
    try:
        import ctypes
        k = ctypes.windll.kernel32
        k.SetConsoleOutputCP(65001)
        k.SetConsoleCP(65001)
    except Exception:
        pass
    for st in (sys.stdout, sys.stderr):
        try:
            st.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass


def _cfg_is_default():
    return all(CFG.get(k) == v for k, v in DEFAULT_CFG.items())


def main():
    _utf8_console()
    files = parse_args(sys.argv[1:])
    if CFG.get('help'):
        print(__doc__)
        print(PARAM_TABLE)
        pause()
        return
    if CFG.get('quiet'):
        sys.stdout = open(os.devnull, 'w', encoding='utf-8')
    if not files:
        print(__doc__)
        pause()
        return

    # 纯拖拽（没写参数、配置也没改）→ 列参数表让人自己填
    if _cfg_is_default():
        print()
        print('已接收文件 %d 个：%s' % (len(files), ', '.join(os.path.basename(f) for f in files)))
        print('-' * 60)
        print(PARAM_TABLE)
        print('-' * 60)
        try:
            ans = input('请输入参数后回车（留空并回车 = 仅输出六视图）> ').strip()
        except EOFError:
            ans = ''
        if ans:
            parse_args(ans.split())
            print('已应用参数：%s' % ans)
    for f in files:
        if os.path.isfile(f):
            try:
                process(f)
            except Exception as e:
                print('  处理失败：', e)
    print('\n全部处理完成。')
    pause()


if __name__ == '__main__':
    main()
