# 构建工具源码

这里是 UI v1.0 使用的**低层、与译文无关的构建工具**。工具可以读取外部的
译文、字符映射或标签 JSON，但本仓库不包含这些输入文件，也不包含完整的、
从零生成译文的流程。仓库根目录中的预构建 `payload/` 与 `dist/` 发布包才是
受支持、可直接安装的产物。

## 环境

- Python 3.10 或更新版本（v1.0 构建验证使用 Python 3.12）。
- 在仓库根目录执行：

  ```powershell
  python -m pip install -r tools/requirements.txt
  ```

- 请注意：`patch_rgfx_dbc.py`、`patch_rgfx_glyphcache.py` 等需要 **capstone**；
  字体工具需要 Pillow；地图叠加工具需要 Pillow、numpy、opencv-python-headless、
  fonttools。
- 所有工具默认只读写命令行指定的路径。请先在隔离副本上试验，不要直接对真实
  游戏目录运行实验性操作，也不要覆盖仓库中已发布的 `payload/`。

## 工具一览

| 文件 | 作用 | 需要的输入 |
| --- | --- | --- |
| `patch_rtx_ui.py` | 将准备好的 UI 目标字符串写入原始 `ENGLISH.RTX`：原地覆盖并用 `0x0E` 续接字节填充，过长字符串追加到新字符串块并重建索引。 | 原始 `ENGLISH.RTX`；外部目标 JSON（字段见下）。 |
| `make_rtx_rtxp.py` | 从原始/最终 RTX 生成紧凑的 `RGRTX1` 二进制差分；也包含 `apply_patch()`，可单独应用差分。 | 原始 RTX、最终 RTX（生成时）；或原始 RTX + `.rtxp`（应用时）。 |
| `patch_rgfx_dbc.py` | 给 `RGFX.EXE` 打上 2/3 字节 DBCS 解码器及扩展字形布局补丁（字形数由字符映射的 `N`/`disabled_id` 决定，当前版本为 859 字形）。 | 已含早期 UI 字符串替换的 RGFX；`tools/asm/*.bin`；`tools/data/functions.txt`；可选（推荐）字符映射 JSON。 |
| `patch_rgfx_glyphcache.py` | 将 GX 字形缓存迁到扩大的对象 7，并提高容量上限（避免连续打开书页时缓存溢出）。 | 前一阶段生成、未打缓存补丁的 RGFX。 |
| `build_ui_fonts.py` | 从 `legacy_ids` 字符映射重建四个一位字节 UI 字体（FONTSEL/FONTNORM/FONTSELS/FONTNORS）。 | 原始四个 `.FNT`、字符映射 JSON、TrueType 字体。 |
| `build_rtx_font.py` | 扩展现有 REDSEL 字体的字形槽（原始 224 个槽位扩展到字符映射的 `N`，当前版本为 859 个字形）。 | 原始 `REDSEL.FNT`、带 `new_ids`/`N`/`disabled_id` 的字符映射 JSON、TrueType 字体。 |
| `map_bilingual_overlay.py` | 在原始地图调色板与英文像素上叠加中文标签（保留标签区域外的原始像素）。 | 原始 `MAPMAP.GXA`；外部标签 JSON；主/回退 TrueType 字体。 |
| `le_parse.py` | 通用 LE（Linear Executable）解析、对象/页表/重定位与平铺映像构建库。 | RGFX/其他 LE 文件（作为模块被上面两个补丁脚本使用）。 |
| `fnt_rw.py` | FNT 字体容器与字形表的读写小库。 | `.FNT` 文件。 |
| `glyph_raster.py` | 将单个字符渲染为游戏 UI 字体的索引色点阵单元。 | Pillow 与 TrueType 字体。 |
| `gxa_util.py`、`texture_text.py` | GXA 容器分段/帧工具；带主/回退字体的文字绘制小库。 | `.GXA` 或 TrueType 字体。 |

`tools/asm/` 是 DBCS 解码器与内联补丁的汇编源码和已汇编字节；
`tools/data/functions.txt` 是补丁定位函数边界用的地址表。这些是代码/偏移数据，
不是翻译数据。

## 外部输入格式

### `patch_rtx_ui.py` 的 UI 目标 JSON

JSON 顶层是数组。每个元素至少包含：

| 字段 | 含义 |
| --- | --- |
| `tag` | 四个字符的 RTX 标签（例如 `"$abc"`、`"jeac"`） |
| `type` | `0` = 纯文本，`1` = 带语音 |
| `orig_len` | 原字符串的字节长度 |
| `enc_hex` | 游戏 DBCS 编码后的替换字节（十六进制字符串） |

可选的 `zh`、`wrapped`、`cats`、`glyph_ids` 字段由上游编码阶段使用，
`patch_rtx_ui.py` 会忽略它们。v1.0 的目标列表有 396 项，但工具不硬编码数量。

### 字符映射 JSON

`build_rtx_font.py` 需要这样的对象：

```json
{
  "N": 859,
  "disabled_id": 858,
  "new_count": 1,
  "new_ids": {"A": 224}
}
```

上面的字符与数字仅用于说明结构，不是 v1.0 的实际映射。
`build_ui_fonts.py` 需要同一文件中的 `legacy_ids` 映射
（字符 -> 字形槽索引）。实际映射文件由上游编码阶段生成，未随仓库发布。

### `map_bilingual_overlay.py` 的标签 JSON

JSON 顶层是数组：

```json
[
  {"zh": "Example", "center": [95, 27], "size": 15, "angle": 9.4}
]
```

`center` 是地图像素坐标；`angle` 为视觉上的逆时针旋转角度（度）。
同样，这只是结构示例；v1.0 的实际标签属于翻译数据，不在仓库内。

## 使用示例（输入需自备）

```powershell
# 1) UI 字符串写入原始 RTX，再生成紧凑差分
python tools\patch_rtx_ui.py original\ENGLISH.RTX private\targets.json out\ENGLISH.RTX
python tools\make_rtx_rtxp.py original\ENGLISH.RTX out\ENGLISH.RTX out\ENGLISH.RTX.rtxp

# 2) RGFX：DBCS 布局补丁 -> 字形缓存补丁
python tools\patch_rgfx_dbc.py work\RGFX_with_ui_strings.exe work\RGFX_dbc.exe `
    --charset private\charset.json
python tools\patch_rgfx_glyphcache.py work\RGFX_dbc.exe out\RGFX.EXE

# 3) 字体
python tools\build_ui_fonts.py --source-dir original\fonts --charset private\charset.json `
    --ttf private\MaShanZheng-Regular.ttf --out-dir out\fonts
python tools\build_rtx_font.py --source original\fonts\REDSEL.FNT `
    --charset private\charset.json --ttf private\MaShanZheng-Regular.ttf `
    --output out\fonts\REDSEL.FNT

# 4) 双语地图
python tools\map_bilingual_overlay.py --input original\MAPMAP.GXA `
    --labels private\map_labels.json --out out\MAPMAP.GXA `
    --primary private\MaShanZheng-Regular.ttf --fallback C:\Windows\Fonts\simhei.ttf
```

以上是低层步骤，不是一条可从本仓库直接跑通的一键流水线：原始游戏文件、
译文/字符映射、菜单/按键文字写入脚本与发布打包脚本需要另行准备。

## 未包含的内容

按项目要求，以下内容不在此仓库中：

- 专有名词校对表、游戏文本翻译表、译文字符串/映射/标签数据；
- 上游的译文编码脚本、菜单文字写入脚本、KEYS 文字写入脚本、早期 RGFX
  字符串替换脚本，以及最终发布打包脚本；
- 完整原版游戏、完整原版 `ENGLISH.RTX` 或原始字体文件。

因此这里提供的是低层构建/修补工具源码，而不是完整翻译工程。工具的参数、
错误消息与输出摘要以脚本自身的 `--help`/源码为准。

## v1.0 复现校验

在 v1.0（2026-12-25 同步修订）的私有构建输入上，实际运行了工具并确认输出哈希
与发布版本一致（输入文件未随本仓库发布）：

| 测试 | 匹配的 SHA-256（前 16 位） |
| --- | --- |
| `patch_rtx_ui.py` -> 最终 `ENGLISH.RTX` | `065fe23cc61888ab` |
| `make_rtx_rtxp.py` -> `ENGLISH.RTX.rtxp` | `b3033f99b28de4ba` |
| `patch_rgfx_dbc.py` -> 中间 RGFX | `aa1c8950fbe3dffc` |
| `patch_rgfx_glyphcache.py` -> 最终 `RGFX.EXE` | `34bfed6526b85165` |
| `build_ui_fonts.py` -> 四个 UI 字体 | 与 v1.0 `manifest.json` 中对应条目一致 |
| `build_rtx_font.py` -> 最终 `REDSEL.FNT` | `39efe1361ae7f591` |
| `map_bilingual_overlay.py` -> 最终 `MAPMAP.GXA` | `b6f4cbf4c41380af` |

注：`patch_rgfx_dbc.py` 的输入是已完成早期 UI 字符串替换的 RGFX，不是原版
RGFX 的最终一键结果；早期替换的具体译文/配方未公开。上表说明这些低层工具
本身的行为与 v1.0 产物一致，不代表可以从公开仓库完整重建全部译文。
`patch_rgfx_dbc.py` 未指定 `--charset` 时默认按当前版本的 859 字形 / 禁用 ID 858
计算；复现时请传入与字体阶段相同的字符映射 JSON。
