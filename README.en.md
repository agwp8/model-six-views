# Model Six Views

[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](https://www.apache.org/licenses/LICENSE-2.0)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)
[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)

[简体中文](README.md) · **English**

A command-line tool that renders orthographic six-view images
(`front / back / left / right / top / bottom`) of a 3D model.
Drop a model file onto the executable and get six PNGs.

Drop a model onto `six-views.exe`:

```
model.obj  ->  model_六视图\
                  front.png
                  back.png
                  left.png
                  right.png
                  top.png
                  bottom.png
```

Rendering is done in pure software (numpy + Pillow, CPU rasterizer), so no GPU,
no OpenGL and no Blender are required for `.obj` / `.fbx` / `.glb` / `.dae` /
`.stl` / `.ply` / `.3ds`.

Only the six views are produced by default. Everything else is opt-in.

## Features

- **Six views**: front / back / left / right / top / bottom, orthographic, auto-framed
- **Turntable**: `-turntable` frames, `-gif` animation
- **Multi-part**: `-split`, `-only` / `-hide` filtering, `-skip-lod`
- **Appearance**: colors, light direction, ambient, framing margin, wireframe, alpha, perspective
- **Output**: size, png/jpg/webp, quality, directory, zip, auto-open
- **Reference grid**: `-grid` / `-grid-step`, real units from `.blend`
- **Scale bar**: `-bar`, aligned to the grid with value and unit
- **Performance**: `-detail` precision, `-tex-max` texture cap, sub-pixel batching
- **Heuristics**: `-auto` (experimental visual), density-based `-detail` (`-no-auto` opts out)


> The output folder suffix is localized (`_六视图`). Change `SUFFIX` in
> `views.py` if you prefer an ASCII name.

---

## Why

Models exported from game packages or third-party projects often need a quick
sanity check of proportions; starting a full DCC application for that is slow.

Such models usually have two properties that make naive rendering useless:

- every clothing piece and accessory is a separate object, so a combined render
  is unreadable;
- several LOD levels are present, so the same shape appears multiple times.

The tool therefore offers per-part separation, name-based filtering and LOD
skipping.

---

## Quick start

### Release build

Download `six-views.exe` from [Releases](https://github.com/agwp8/model-six-views/releases)
and drop a model file onto it.

On first run it prints the parameter table and waits for input. Pressing Enter
means "six views only"; flags can be typed on the spot.

### From source

```bash
pip install -r requirements.txt
python views.py model.obj
```

---

## Supported formats

| Extension | Reader | Extra dependency |
|---|---|---|
| `.obj` | built-in parser | none |
| `.fbx` `.dae` `.glb` `.gltf` `.stl` `.ply` `.3ds` | bundled Assimp | none |
| `.blend` | local Blender (background mode) | Blender required for 2.80+ |

Assimp cannot handle non-ASCII paths, so input files are copied to an ASCII
temporary directory before parsing. Non-ASCII source paths are fine.

`.blend` has two paths: Blender 2.79 and older can be read by the built-in
Assimp parser (not verified here), while 2.80 and newer changed the file format
and require a local Blender. Conversion runs with `-b` (background), so no
window opens and no GPU is used. The export call falls back between
`wm.obj_export` (3.2+) and `export_scene.obj` (2.80–3.x) automatically.

---

## Options

No options means six views, nothing else.

### Output

| Flag | Meaning |
|---|---|
| `-size 1080` | edge length in pixels, default 720 |
| `-format png` | `png` / `jpg` / `webp` |
| `-quality 92` | jpg / webp quality |
| `-out D:\out\%name%` | output directory, `%name%` is the model name |
| `-zip` | also produce a zip archive |
| `-open` | open the output directory when done |

### Appearance

| Flag | Meaning |
|---|---|
| `-bg 26,26,30` | background color (RGB) |
| `-fg 220,190,180` | surface base color (RGB) |
| `-edge 70,200,255` | wireframe color |
| `-margin 0.94` | framing ratio, 0.5–1.0 |
| `-light 0.35,0.45,0.82` | light direction vector |
| `-ambient 0.15` | darkest-side brightness |
| `-alpha` | transparent background |
| `-wire` | overlay wireframe |
| `-persp` | slight perspective (default is orthographic) |

### Views and turntable

| Flag | Meaning |
|---|---|
| `-turntable 24` | extra 24 turntable frames (15° apart) |
| `-gif` | compose turntable frames into `turntable.gif` |
| `-gif-duration 80` | GIF frame duration in ms, 0 = auto |
| `-sheet` | also output a 2×3 contact sheet |
| `-grid 10` | background reference grid, 10 cells |
| `-grid-step 0.5` | grid spacing in model units, takes priority over `-grid` |
| `-bar` | draw a scale bar with value and unit |
| `-detail 2` | precision: `0` rasterizes every triangle exactly (slowest); higher is faster and coarser |
| `-lang en` | English messages and `-help`; the choice is written to `config.cfg` for later runs |
| `-tex-max 2048` | max texture edge; larger textures are downscaled (`0` disables) |
| `-no-auto` | disable the performance heuristic (see below) |
| `-auto` | enable the experimental visual heuristics (see below) |

### Geometry

| Flag | Meaning |
|---|---|
| `-up z` | model up-axis: `z` (default) or `y` |
| `-flip x,y` | mirror the given axes |
| `-scale 1.0` | display scale |

### Multi-part

| Flag | Meaning |
|---|---|
| `-split` | write each part to `parts/01_Belt/` etc. |
| `-only Body,Hair` | render only parts whose name matches (fuzzy, case-insensitive) |
| `-hide Jacket,Boots` | exclude matching parts |
| `-skip-lod` | skip LOD1 / LOD2 / LOD3 |

### Misc

| Flag | Meaning |
|---|---|
| `-enc auto` | text encoding for obj / mtl: `auto` / `utf8` / `gbk` |
| `-quiet` | errors only |
| `-help` | print help |
| `-blender PATH` | explicit blender.exe path (only for `.blend`) |

---

### Reference grid (optional)

Off by default. When enabled, an evenly spaced grid is drawn on the
background; useful for judging scale and proportions.

- `-grid N` — divide by cell count: spacing = longest edge / N
- `-grid-step X` — spacing directly in model units, takes priority

Unit source: `.blend` reads the scene unit settings (metric shows `m`, imperial
shows `ft`, unset shows model units). `.obj` / `.fbx` / `.glb` carry no reliable
unit information and are always labelled **model units** — the tool does not
invent centimetres or metres.

Example: a 1 m cube and a 0.5 m cube in one scene, grid spacing 0.5 m,
plus a scale bar.

```
> six-views.exe blocks.blend -grid-step 0.5 -bar -up y
  网格：间距 0.5 m
  顶点数 16，面数 24
```

The large cube covers two cells, the small one a single cell. The scale bar at
the bottom-left is exactly one cell long (0.5 m), so dimensions can be read
straight off the image:

`-bar` draws a scale bar whose length snaps to 1 / 2 / 5 × 10ⁿ and labels it
with the value and unit (real units for `.blend`, `u` otherwise).

![Metric grid example](docs/grid-units.png)

---

### Automatic tuning

When `-detail` is not given explicitly, the tool picks a level from **triangle
density** (triangles / pixels) and says so in the console:

```
顶点数 30910，面数 61600
自动：面密度 1.54/像素，-detail 设为 4（-no-auto 可关闭）
```

| Density | Chosen level |
|---|---|
| > 1.5 /px | `-detail 4` (most aggressive batching) |
| 0.5 – 1.5 | `-detail 3` |
| 0.05 – 0.5 | `-detail 2` (default) |
| < 0.05 | `-detail 1` (few triangles; exact path is cheaper) |

Only performance parameters are touched — output size, view count and file
naming are never changed.

Add `-no-auto` to opt out; `-detail` then stays at its default of 2:

```
自动启发式已关闭
```

### Experimental visual heuristics (`-auto`, off by default)

Off by default, because "no flags = six clean images" is this tool's contract.
When enabled, it tunes **appearance-related** options from model characteristics
and prints an `[auto]` line for every decision:

| Detected | Action |
|---|---|
| Both `LOD0` and `LOD1+` parts | Skip the lower LODs (same as `-skip-lod`) |
| Names containing `collider` / `collision` / `shadow` / `proxy` / `hitbox` / `ucx_` | Drop that helper mesh (only if other meshes remain) |
| Fewer than 1000 triangles | Add wireframe to show topology (same as `-wire`) |
| More than 300000 triangles | Lower ambient to 0.08; cap turntable at 12 frames |
| Y span > 1.2× Z span with upright hints (`head` / `hair` / `shoe`, or a clear height advantage) | Apply `-up y` |
| Thinnest axis < 1% of the longest | Set framing margin to 0.86 |

Explicitly given options **always win**: if you pass `-wire`, `-up z` or
`-margin 0.9`, the matching rule is skipped.
Heuristics run **after** `-only` / `-hide` / `-skip-lod` filtering, so parts
you selected explicitly are never dropped by the helper-mesh rule.

> Experimental: rules may change between versions. Add `-no-auto` to return to
> fully deterministic behaviour, or override individual rules explicitly.

## Configuration file

Place `config.cfg` next to the executable; its flags apply automatically and
drag-and-drop no longer prompts.

```ini
# common combination
-split -skip-lod -size 1080
```

Leave every line commented to be prompted on each run. See
[config.example.cfg](config.example.cfg).

---

## FAQ

**Part names are garbled and `-only` / `-hide` never match**

The source file is usually GBK-encoded. Add `-enc gbk`.

**The model lies down or is sideways**

The model is not Z-up. Add `-up y`, or adjust with `-flip`.

**"Blender not found"**

Lookup order: `-blender` flag → `BLENDER_PATH` environment variable → `PATH` →
`Program Files` installs → **Steam libraries** (including other drives) →
the `.blend` file association in the registry → common folders on each drive.

If nothing matches, the tool asks for the full path once and writes it to
`config.cfg`, so you are not asked again. Pressing Enter cancels; exporting to
`.obj` in Blender is the alternative.

**Windows Defender reports a threat**

A well-known false positive of single-file PyInstaller builds. Run from source,
or build it yourself.

**Can it render textures?**

`.obj` loads the sibling `.mtl` and textures, including multiple materials,
tiled UVs and alpha cut-out. Other formats currently render as grey geometry.

**Does it need a GPU?**

No. Everything is CPU software rasterization.

---

## Performance

CPU rasterization; time grows with triangle count. Measured on a 4-thread
machine at 720 px for six views:

| Triangles | Time |
|---|---|
| 5k | < 1 s |
| 80k | ~40 s |
| 320k | ~6 s (sub-pixel triangles take a batched path) |

Dense models that cover much of the frame (5–10 px per triangle) are the slowest
case; lowering `-size` to 512 usually halves the time.


**Texture memory**: three 8K textures (8192×8192) expand to about 6.9 GB of float
arrays. The default `-tex-max 2048` downscales them first and brings the peak to
roughly 0.7 GB (textures are kept as float32) with no visible difference (output is 720 px by default).

```
3×8K textures, -size 512
  default (2048)   14.6 s   peak 723 MB
  -tex-max 0       22.0 s   peak 6896 MB
```

`-detail 0` disables the sub-pixel batch path and rasterizes every triangle
exactly. On a 61k-triangle smooth model only 0.08% of pixels differ (thin gaps
and edges), but a 320k model goes from ~6 s back to ~174 s. Use it only when
very thin features must be preserved.

## Build from source

```bat
pip install -r requirements.txt
build.bat
```

Output: `dist\six-views.exe` (single file).

---

## Compared with similar tools

| Tool | What it does | Difference |
|---|---|---|
| Blender | Full modelling and rendering | Heavy; orthographic cameras must be set manually; batch output needs scripting |
| AssetStudio / AssetRipper | Browse Unity packages, export models and textures | Perspective preview only; no standardized six views; batching needs extra scripting |
| trimesh / pyrender | Scripted rendering | Camera, lighting and axes are your job; pyrender needs OpenGL |
| Online 3D viewers | View in a browser | Requires upload, no batch output, no part filtering |
| This tool | Six views, turntable, part filtering | Single file, no dependencies, CPU only, batch-friendly, GBK-aware |

The tool complements rather than replaces a DCC application: it targets "quick
visual check" and "batch output".

---

## Credits

| Project | Used for | License |
|---|---|---|
| [Assimp](https://github.com/assimp/assimp) | FBX / DAE / GLB parsing | BSD-3 (bundled) |
| [Blender](https://www.blender.org/) | `.blend` conversion backend (optional) | GPL (external process, not bundled) |
| [AssetRipper](https://github.com/AssetRipper/AssetRipper) | Exporting Unity assets | GPL-3 (external tool, not bundled) |
| [UnityPy](https://github.com/K0lb3/UnityPy) | Reading Unity packages | MIT (documented, not bundled) |

Typical workflow:

```
game data  --AssetRipper / UnityPy-->  .obj / .fbx  --this tool-->  six-view PNGs
```

See [docs/提取模型.md](docs/提取模型.md) (Chinese) for the extraction steps.

---


### Inspiration

- **[Baritone](https://github.com/cabaletta/baritone)** (Minecraft pathfinding mod): its
  settings system declares type, default, range and description per option. That idea
  shaped this project's parameter validation and automatic heuristics. No code is shared;
  only the design approach is borrowed
- **Stress-test cases**: several extreme cases (per-file parameter isolation in batch
  drag-and-drop, computing heuristics on the filtered mesh, illegal values and degenerate
  geometry) came out of discussions with Gemini

## Development

This project was produced with AI assistance. Code structure, rendering
implementation, option design and documentation went through several rounds of
collaboration with an AI coding assistant; the maintainer reviews, tests and
makes the final decisions.

- Every release is built and smoke-tested before publishing
- Third-party dependencies and their licenses were checked individually, see
  [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md)
- This repository contains no AI-generated models, images or other assets

Questions about a specific implementation are welcome as issues.

---

## License

Copyright 2026 agwp8

Licensed under the [Apache License, Version 2.0](LICENSE).

- Commercial use, modification, redistribution and sublicensing are allowed,
  including in closed-source projects
- Keep the copyright notice, the license text and the [NOTICE](NOTICE) file
- Mark modified files as modified
- Contributors grant a patent license for their contributions
- No trademark rights are granted

Bundled third-party components and their licenses are listed in
[THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md).

---

## Disclaimer

This is a neutral technical tool. It only projects and rasterizes model files
the user already has. It is not affiliated with, authorized, sponsored or
endorsed by any game, engine or software vendor.

- **Approximate preview**: lighting is simplified; no PBR materials, no baked
  shadows, no post-processing. Not suitable for engineering measurements
- **No physical dimensions guaranteed**: grids and unit labels depend on
  information stored in the source file (reliable for `.blend` only). Other
  formats are labelled in model units
- **No assets included**: the repository and release packages contain no
  models, textures or game content, and no code that decrypts, cracks or
  bypasses technical protection measures
- **User responsibility**: the tool is not designed for any specific content or
  purpose; users must ensure the content they process is legally obtained and
  bear the consequences of use
- **No warranty**: provided "as is", without express or implied warranties (see
  section 7 of [LICENSE](LICENSE))
