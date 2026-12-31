# v1.1 构建与输入说明

本分支是**源码与文档快照**，不是一键可构建的完整发行仓库。原版游戏文件、v1.0 私有
工作区、译文/校对数据和字体文件都不在仓库中。以下说明脚本的真实依赖和作者当时的
构建顺序，供后续维护者在自己的私有工作区中复现。

> 2026-12-28：字体数组布局修复与 MENU 控制字节读取修复均已集成。修正后的完整流水线
> 在作者工作区重建出的最终 RGFX SHA-256 为
> `bdeb8423c2ea1d1d947f7649def96c96f7b371d32632da81936ec8c4e9239633`；
> `build_release_v11.py` 会校验该哈希后才允许打包。验证结果见 [../STATUS.md](../STATUS.md)。

> 2027-01-01：v1.1.1 只做安装器加固和重新打包，没有改动上述任何最终二进制/译文。
> `build_release_v11.py` 现在写出 `original_rgf` 白名单（GOG 原版 1,899,256 字节、
> SHA-256 `5cae667f…c07d2`），安装器在备份/写入前校验；当前包名为
> `Redguard_CN_v1.1.1_20270101.zip`。Steam 软件渲染版 `RG.EXE` 不是受支持的原版。

## 1. 运行环境与依赖

- Windows（作者的测试环境为 Windows + PowerShell 5.1）；
- Python 3（作者使用了项目自建的依赖目录，本分支不包含它）；
- 仓库根目录 `tools/requirements.txt` 中的包：

  ```text
  capstone>=5.0
  Pillow>=10
  fonttools>=4.50
  numpy>=1.26
  opencv-python-headless>=4.8
  ```

- 脚本还会 `import` 仓库根目录 `tools/` 下的 `fnt_rw`、`glyph_raster`、`gxa_util`、
  `le_parse`、`make_rtx_rtxp`。`v1.1/tools/_workspace.py` 会自动把 `tools/` 放入
  `sys.path`。
- 如果依赖装在单独目录，设置 `REDGUARD_BUILDDEPS` 指向它；脚本原本硬编码的
  `N:\RG_Tools\builddeps` 就是这个用途。

## 2. 私有输入（不随分支提交）

| 输入 | 用途 |
| --- | --- |
| `Redguard_UI_工作区/ui_translations.json`、`ui_charset.json` | v1.0 界面译文目录与字符映射；`build_full_charset.py` 的输入 |
| `Redguard_UI_工作区/final_assets/MENU.INI`、`final_assets/fonts/*` | v1.1 的菜单/字体基底；安装包也包含 v1.0 的其余 UI 字体 |
| `Redguard_UI_工作区/backup/before_rtx_ui/fonts/REDSEL.FNT` | `build_redsel_full.py` 的原始 v1.0 字体基底 |
| `Redguard_UI_工作区/backup/before_rtx_ui/ENGLISH.RTX` | RTX 差分与校验的原始英文件（v1.0 要求的原始哈希为 `af94a5a70ef5965a7e5d949a767a13c70943b95df1a314baa181c9cc6f35a56c`） |
| `Redguard_UI_工作区/originals/STARTUP2.GXA`、`MAPMAP.GXA` | GXA 容器的调色板/布局模板 |
| `Redguard_UI_工作区/人工翻译图片/_title4CN.png`、`_map4CN.png` | 2560×1920 标题/地图源图 |
| `Redguard_UI_工作区/final_assets/fonts/{FONTSEL,FONTNORM,FONTSELS,FONTNORS}.FNT` | 安装包中的其余界面字体；未在最终 v1.1 中替换（实验脚本除外） |
| `Redguard_文本汉化_工作区/03_translation_draft/third_pass/final/rtx_all_third.json` | 最终全量 RTX 译文；字符集与 RTX 目标表依赖它 |
| `Redguard_文本汉化_工作区/03_translation_draft/third_pass/final/movie_third.json` | 320 行影片字幕译文 |
| `Redguard_文本汉化_工作区/03_translation_draft/third_pass/final/book_documents_third.json` | `build_full_charset.py` 会读取；v1.1 的字符集只为显示文本收集字符，不把书籍贴图正文纳入 RTX |
| `Redguard_文本汉化_工作区/01_text_inventory/rtx_entries.json` | RTX 原始条目的类型/长度清单 |
| `Redguard/fonts_test/candidates/MaShanZheng-Regular.ttf` 与 `MaShanZheng.OFL.txt` | 点阵字体光栅化源字体与许可文本 |
| `RGFX.EXE` 构建中间态（已含 v1.0 界面字符串补丁） | `patch_rgfx_dbc_v11.py` 的输入。2026-12-28 最终构建在作者工作区使用 `backup/before_rtx_ui/RGFX.EXE`（SHA-256 `123b3241ad891ca60246f02fd08674ea7a2af0b7c336dceddc6c1d1707f3c222`）；公开仓库中的 v1.0 payload 与这个私有中间态不完全相同，直接拿它运行可能被前置字节校验拒绝。安装器另行校验用户游戏目录中的 GOG **原版** `RGFX.EXE`：1,899,256 字节、SHA-256 `5cae667f7b780f1f3b32af0ac2c59c26d526091c7dab1f089ef3e4a0ee7c07d2`，两者用途不同 |
| 合法拥有的原版游戏文件 | 运行测试用；仓库不提供游戏或 DOSBox Debugger |

这些私有输入包含完整译文或受版权保护的游戏资源，按项目原则不提交。生成的
`full_charset_v1.1.json`、`ui_translations_v1.1.json`、`rtx_targets_v1.1.json`、
`movie_subtitles_wrapped_v11.json`、`MENU_v1.1.INI`、RTX、字体与 GXA 同样不提交。

## 3. 路径配置

原脚本把作者工作区写死为 `N:\DS工作区` 等绝对路径。本分支的 `_workspace.py` 把它们
改为环境变量（默认值见下），脚本目录相对位置不变：

| 环境变量 | 默认值 | 说明 |
| --- | --- | --- |
| `REDGUARD_ROOT` | 仓库目录的上一级 | 私有工作区的父目录 |
| `REDGUARD_UI_WORKSPACE` | `<REDGUARD_ROOT>/Redguard_UI_工作区` | v1.0 工作区 |
| `REDGUARD_TEXT_WORKSPACE` | `<REDGUARD_ROOT>/Redguard_文本汉化_工作区` | 文本翻译工作区 |
| `REDGUARD_V11_WORKSPACE` | `<repo>/v1.1` | v1.1 构建目录（`release_src` 等相对其解析） |
| `REDGUARD_V11_OUT` | `<REDGUARD_V11_WORKSPACE>/out` | 构建输出目录 |
| `REDGUARD_FONT_DIR` | `<REDGUARD_ROOT>/Redguard/fonts_test/candidates` | Ma Shan Zheng 源文件 |
| `REDGUARD_V10_TOOLS` | `<repo>/tools` | v1.0 工具目录 |
| `REDGUARD_BUILDDEPS` | 未设置 | 可选的额外 Python 依赖目录 |

如果沿用作者的三工作区布局，可在 PowerShell 中这样设置：

```powershell
$env:REDGUARD_ROOT = 'D:\RedguardWork'
$env:REDGUARD_V11_WORKSPACE = 'D:\RedguardWork\Redguard_v1.1_工作区'
$env:REDGUARD_V11_OUT = 'D:\RedguardWork\Redguard_v1.1_工作区\out'
$env:REDGUARD_BUILDDEPS = 'D:\RedguardDeps'
```

若只改 `REDGUARD_ROOT` 而使用默认 `REDGUARD_V11_WORKSPACE`，构建输出会写到仓库的
`v1.1/out/`；根 `.gitignore` 已忽略该目录，避免提交含译文的中间文件。

## 4. 构建顺序（作者工作流）

以下 `<out>` 指 `REDGUARD_V11_OUT`，`<orig>` 指私有输入；命令在仓库根目录执行。
脚本的检查/输出文件名以源码为准。

### 4.1 字符集与目标表

```powershell
python v1.1\tools\build_full_charset.py
python v1.1\tools\build_rtx_targets_v11.py
```

- 输出 `full_charset_v1.1.json`（N=2547、2,322 个新增字形）与
  `ui_translations_v1.1.json`；脚本会断言编码可往返。
- `build_rtx_targets_v11.py` 生成 4,831 条 `rtx_targets_v1.1.json`（396 条界面 + 4,435 条
  其余），并校验无 NUL 字节、字形 id 可往返。

### 4.2 REDSEL 字体

```powershell
python v1.1\tools\build_redsel_full.py
```

- 输入私有 v1.0 `REDSEL.FNT`、`MaShanZheng-Regular.ttf` 和上一步的字符集；
- 输出 `REDSEL.FNT`（2,547 字形）；
- U+00B7 中点使用同一字体中的 U+2022 项目符号字形渲染，不混入第三方字体。

### 4.3 字幕折行与 MENU.INI

```powershell
python v1.1\tools\wrap_movie_subtitles_v11.py
python v1.1\tools\build_menu_ini_v11.py
```

- `wrap_movie_subtitles_v11.py` 读取 `movie_third.json`、字符集和上一步字体，按游戏
  `FUN_000b4485` 的 ASCII 空格断行规则预插空格，输出
  `movie_subtitles_wrapped_v11.json` 与 `.tsv`；
- `build_menu_ini_v11.py` 只替换 `movieN_text[i]` 的文本字段，保留其余数字字段与
  v1.0 旧单字节菜单文字，输出 `MENU_v1.1.INI`；它严格断言替换了 320 条且不重复。

### 4.4 RTX

```powershell
python tools\patch_rtx_ui.py <ORIGINAL_ENGLISH.RTX> <out>\rtx_targets_v1.1.json `
    <out>\ENGLISH_v1.1.RTX --manifest <out>\rtx_v1.1_manifest.json

python v1.1\tools\validate_rtx_v11.py
```

- v1.0 的 `patch_rtx_ui.py` 即可消费 v1.1 目标表：适合原长度的条目原地改写并以
  `0x0E` 填充，变长的条目追加新 chunk；原有音频与索引外的布局保持。
- 校验器断言 4,866 个 chunk、35 条声效标签字节不变、音频字节与填充一致。

### 4.5 RGFX（顺序敏感）

使用**修正后的** `patch_rgfx_dbc_v11.py`。它同时修正字体数组布局、安装 3 字节解码器，
并写入 MENU 控制字节保留桩。历史上生成 `75125543…` 的构建用了带 off-by-one 的旧
脚本；现在重建得到的是经过运行验证的最终版本。典型调用：

```powershell
python v1.1\tools\patch_rgfx_dbc_v11.py <V10_UI_RGFX.EXE> <out>\RGFX_dbc_v1.1.EXE `
    --charset <out>\full_charset_v1.1.json `
    --asm-dir v1.1\tools\asm `
    --functions tools\data\functions.txt `
    --manifest <out>\RGFX_dbc_v1.1_manifest_new.json

python v1.1\tools\patch_rgfx_glyphcache_v11.py <out>\RGFX_dbc_v1.1.EXE `
    <out>\RGFX_cache_v1.1.EXE --manifest <out>\RGFX_cache_v1.1_manifest.json

python v1.1\tools\finalize_rgfx_openfont_v11.py <out>\RGFX_cache_v1.1.EXE `
    <out>\RGFX_v1.1_final_20261228.EXE --manifest <out>\RGFX_v1.1_final_20261228_manifest.json
```

各阶段作用：

1. `patch_rgfx_dbc_v11.py`：按字符集 N/disabled_id 写入 97 处补丁；在 `0x13DF00` 放入
   172 字节的 3 字节解码器，把 `0xC0112` 改为跳转；扩大字体对象与克隆大小，调整相关
   位移表；在对象 2 扩展尾部的 `0x13DFAC..0x13DFFF` 写入三个共 84 字节的 INI 控制
   字节保留桩，并重定向 `0x441BD`、`0x4466E`、`0x4463A` 三个丢弃点。
2. `patch_rgfx_glyphcache_v11.py`：把字形缓存从对象 6 的 3,400 项数组迁到对象 7 的
   `0x2000` 项缓存，重映射 194 处 LE fixup，并把容量比较立即数 `0xD48` 改为 `0x2000`；
   对象 7 vsize 扩为 `0x110000`。
3. `finalize_rgfx_openfont_v11.py`：把 OpenFont 栈帧改回 `0xE78`，把约 35 KB 的临时字体
   构造缓冲从栈移到对象 7 保留区（固定地址 `0x4F0000`），以避免大字体撑破 DOS4GW 栈。

历史构建（旧脚本）的三个阶段哈希，以及修正后的最终哈希：

```text
DBC 后       f071f9100fdbcfcf2b6cbf4d2ea31aa86639a775c8aaa0d4c9bb55a22c56d7d3
缓存扩容后   509fac3651b13f2e3d59798422a6e9510af1b9707dd3bafbf42924c64cf8547c
finalizer后  751255434db66589aa7db463d6eefa032322aafed9fe2699848b49a71da21d02  # 历史错误版
仅字体布局候选（热修） 06aae135e713affa55f5820554788dce7b2a86b07916c54a54000dc007dd5394
修正流水线最终输出     bdeb8423c2ea1d1d947f7649def96c96f7b371d32632da81936ec8c4e9239633
```

2026-12-28 在作者工作区从输入 `123b3241…c222` 依次运行上述三个阶段，输出哈希与
`bdeb8423…` 一致；相对于仅字体布局候选 `06aae135…`，最终版恰好多出 104 个字节改动
（三个跳转共 20 字节，84 字节桩区），全部属于 [SUBTITLE_FIX.md](SUBTITLE_FIX.md)。
字体数组布局的计算和测试见 [FONT_LAYOUT_FIX.md](FONT_LAYOUT_FIX.md)。

### 4.6 标题与地图

```powershell
python v1.1\tools\build_manual_gxa_v11.py --out-dir <out>
python v1.1\tools\build_map_gxa_palette_v11.py
```

- `build_manual_gxa_v11.py` 可从标题/地图源图各生成一个 GXA；**标题** `STARTUP2.GXA`
  使用它生成。
- 它最初的地图版本不使用安全索引，已弃用；**最终地图** 必须由
  `build_map_gxa_palette_v11.py` 重做：保留原 `MAPMAP.GXA` 的 BPAL 字节不变，只使用原
  地图实际用到的 62 个颜色索引中最接近的颜色，避免动态调色区噪点。
- 最终哈希：`STARTUP2.GXA c5f2509a…f737e6`，`MAPMAP.GXA 1758bf3e…bb910c`。

### 4.7 RTX 差分与发布包

```powershell
python tools\make_rtx_rtxp.py <ORIGINAL_ENGLISH.RTX> <out>\ENGLISH_v1.1.RTX `
    <out>\ENGLISH.RTX.rtxp --summary <out>\ENGLISH.RTX.rtxp.summary.json

python v1.1\tools\build_release_v11.py
```

`build_release_v11.py` 会先校验
`out/RGFX_v1.1_final_20261228.EXE` 的 SHA-256 为 `bdeb8423…9633`，再复制该 RGFX、
v1.0 其余字体、`KEYS.INI`、`MENU_v1.1.INI`、`REDSEL.FNT`、GXA、RTX 差分、安装/卸载
脚本与许可文本，写出 `manifest.json`、`SHA256SUMS.txt` 和 ZIP。脚本还会在 manifest
中写入 `original_rgf`：安装器只接受 `RGFX.EXE` 1,899,256 字节、SHA-256
`5cae667f7b780f1f3b32af0ac2c59c26d526091c7dab1f089ef3e4a0ee7c07d2` 的 GOG Glide
原版，拒绝 Steam 软件渲染版改名和未知哈希，并在创建备份/写入前停止。2026-12-28 的
v1.1 包名为 `Redguard_CN_v1.1_20261228.zip`（已验证启动与卸载，但缺少原版 RGFX 校验，
已被取代）；2027-01-01 用同一批最终二进制重新打包为
`Redguard_CN_v1.1.1_20270101.zip`，完成 Steam 仿冒拒装、同大小错误哈希拒装及 GOG
安装/卸载回归。历史和哈希见 [../STATUS.md](../STATUS.md)。

## 5. 候选修正的复现（一次性热修）

```powershell
python v1.1\tools\fix_rgfx_font_arrays.py `
    <OLD_FINAL_75125543.EXE> `
    <CANDIDATE_OUT.EXE> `
    v1.1\tools\data\RGFX_dbc_v1.1_manifest.json
```

脚本要求旧 final 的 SHA-256 精确匹配 `75125543…21d02`、manifest 的 N=2547、恰好
64 处位移被修正；输出应与仅字体布局候选 `06aae135…d5394` 相同。它不修改输入文件。
该热修只是 2026-12-27 的诊断中间态，**不是最终版**：最终 RGFX 必须用上面的修正 DBC
流水线重建，以同时包含 MENU 控制字节读取修复。

## 6. 本分支做过的验证与限制

- 本分支内所有 Python 脚本通过 `py_compile` 编译检查；修正版 DBC 脚本可从命令行
  加载帮助（需要 capstone 等依赖）。
- 2026-12-28 在作者工作区实际重跑了 RGFX 的 DBC → 字形缓存 → finalizer 三段流水线，
  输出哈希与运行验证过的 `bdeb8423…9633` 一致；并从最终 ZIP 在干净隔离副本中完成了
  安装、窗口化启动、字幕显示、卸载和逐文件哈希恢复。详情见 [../STATUS.md](../STATUS.md)。
- 2027-01-01 的 v1.1.1 未重跑二进制生成阶段；用最终产物和私有输入归档重新打包，验证
  新旧 ZIP 只有安装器、manifest、README、SHA256SUMS 不同，并以打包后的真实脚本在
  Windows PowerShell 5.1 下完成拒装和安装/卸载回归。
- 本分支仍不包含私有译文、v1.0 工作区、原版游戏或构建产物；这里的“完成”指作者工作区
  中的最终构建与验证，不是从公开仓库无输入重建。
- 本分支提供的路径/导入适配没有改变补丁算法。修正版 DBC 的主要算法差异是
  `make_offset_map()` 的参考/增量公式、`OFFSET_MAP_859` 基准值，以及 2026-12-28 新增的
  MENU 控制字节保留桩（另加路径/导入与文档字符串调整）。
