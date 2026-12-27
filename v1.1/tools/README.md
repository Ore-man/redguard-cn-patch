# v1.1 工具源码

这些脚本来自作者工作区，完整构建顺序和私有输入见
[../docs/BUILDING.md](../docs/BUILDING.md)。顶层路径已统一改为由
[`_workspace.py`](_workspace.py) 解析环境变量；补丁/构建逻辑未改。除特别说明外，
脚本依赖仓库根目录 `tools/` 下的辅助模块和 `tools/requirements.txt` 中的包。

| 文件 | 作用 | 状态 |
| --- | --- | --- |
| `_workspace.py` | 解析 `REDGUARD_*` 环境变量，设置 `sys.path` | 公开分支新增的路径适配 |
| `build_full_charset.py` | 生成 3 字节字符集并编码界面文本；输出 `full_charset_v1.1.json`、`ui_translations_v1.1.json` | 已用于历史 v1.1 构建 |
| `build_rtx_targets_v11.py` | 生成 4,831 条 RTX 目标表 | 已用于历史 v1.1 构建 |
| `build_redsel_full.py` | 生成 2,547 字形的 `REDSEL.FNT` | 已用于历史 v1.1 构建 |
| `wrap_movie_subtitles_v11.py` | 按游戏规则为 320 行字幕插入断行空格 | 已用于历史 v1.1 构建；字幕仍不显示 |
| `build_menu_ini_v11.py` | 把字幕写入 `MENU.INI` | 已用于历史 v1.1 构建 |
| `patch_rgfx_dbc_v11.py` | RGFX 的 3 字节解码器、字体对象/位移表与 93 处补丁 | **修正版**（off-by-one 已修）；本副本另做路径/导入适配 |
| `patch_rgfx_glyphcache_v11.py` | 扩大字形缓存到 0x2000 项并迁到对象 7 | 已用于历史 v1.1 构建 |
| `finalize_rgfx_openfont_v11.py` | 把 OpenFont 临时缓冲从栈移到 0x4F0000 | 已用于历史 v1.1 构建 |
| `build_manual_gxa_v11.py` | 生成标题 `STARTUP2.GXA` 与最初的通用调色板地图版本 | 标题采用；其地图版本已由下一脚本替代 |
| `build_map_gxa_palette_v11.py` | 用原版地图调色板中的安全索引重建最终 `MAPMAP.GXA` | 最终地图使用此脚本 |
| `validate_rtx_v11.py` | 校验 RTX 结构、音频和声效标签不变 | 通过 |
| `fix_rgfx_font_arrays.py` | 一次性热修：旧 final → 字体布局候选（64 处位移） | 候选；字幕仍不显示 |
| `build_release_v11.py` | 组装 v1.1 发布目录、manifest、SHA256SUMS 与 ZIP | **WIP 警告：仍指向有 bug 的历史 final，勿用于发布** |
| `asm/decoder.asm`、`asm/decoder.bin` | 3 字节解码器源码/172 字节二进制 | 已用于历史 v1.1 构建 |
| `asm/decode_*.bin`、`asm/draw_*.bin`、`asm/jmp_c0112.bin` | DBC 补丁用的其它小汇编补丁 | 已用于历史构建 |
| `data/RGFX_dbc_v1.1_manifest.json` | 历史 final 的 DBC 补丁 manifest（含 64 处 font array 记录） | 供热修脚本定位；不含译文 |
| `experimental/build_fontsel_full_v11.py` | 曾尝试把 FONTSEL/FONTNORM/FONTSELS/FONTNORS 扩到 2,547 字形 | 实验性，未用于最终产物 |

## 使用注意

- 所有脚本默认工作区都在 `_workspace.py` 中定义；原作者的 `N:\DS工作区` 等硬编码已移除。
  仍依赖私有输入，详见 `../docs/BUILDING.md`。
- `patch_rgfx_dbc_v11.py` 的默认 `--asm-dir` 是本目录的 `asm/`，默认
  `--functions` 是仓库根目录的 `tools/data/functions.txt`。
- 发布脚本中禁止直接使用 `RGFX_v1.1_final.EXE` 的警告已写在源码注释和文档中；修复
  字幕并重新验证前不要绕开该警告。
- 这些脚本是作者工作区版本的路径/导入适配副本；本分支没有重新跑完整流水线，也没有
  包含原版游戏或译文输入。
