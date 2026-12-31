# v1.1 工具源码

这些脚本来自作者工作区，完整构建顺序和私有输入见
[../docs/BUILDING.md](../docs/BUILDING.md)。顶层路径已统一改为由
[`_workspace.py`](_workspace.py) 解析环境变量；除特别说明外，脚本依赖仓库根目录
`tools/` 下的辅助模块和 `tools/requirements.txt` 中的包。

| 文件 | 作用 | 状态 |
| --- | --- | --- |
| `_workspace.py` | 解析 `REDGUARD_*` 环境变量，设置 `sys.path` | 公开分支新增的路径适配 |
| `build_full_charset.py` | 生成 3 字节字符集并编码界面文本；输出 `full_charset_v1.1.json`、`ui_translations_v1.1.json` | 用于最终 v1.1 构建 |
| `build_rtx_targets_v11.py` | 生成 4,831 条 RTX 目标表 | 用于最终 v1.1 构建 |
| `build_redsel_full.py` | 生成 2,547 字形的 `REDSEL.FNT` | 用于最终 v1.1 构建 |
| `wrap_movie_subtitles_v11.py` | 按游戏规则为 320 行字幕插入断行空格 | 用于最终 v1.1 构建；显示与 3 行条目已验证 |
| `build_menu_ini_v11.py` | 把字幕写入 `MENU.INI` | 用于最终 v1.1 构建 |
| `patch_rgfx_dbc_v11.py` | RGFX 的 3 字节解码器、字体对象/位移表、MENU 控制字节保留与共 97 处补丁 | **最终版**；字体布局与 INI 读取修复均在此，另含路径/导入适配 |
| `patch_rgfx_glyphcache_v11.py` | 扩大字形缓存到 0x2000 项并迁到对象 7 | 用于最终 v1.1 构建 |
| `finalize_rgfx_openfont_v11.py` | 把 OpenFont 临时缓冲从栈移到 0x4F0000 | 用于最终 v1.1 构建 |
| `build_manual_gxa_v11.py` | 生成标题 `STARTUP2.GXA` 与最初的通用调色板地图版本 | 标题采用；其地图版本已由下一脚本替代 |
| `build_map_gxa_palette_v11.py` | 用原版地图调色板中的安全索引重建最终 `MAPMAP.GXA` | 最终地图使用此脚本 |
| `validate_rtx_v11.py` | 校验 RTX 结构、音频和声效标签不变 | 通过 |
| `fix_rgfx_font_arrays.py` | 一次性热修：旧 final → 仅字体布局候选（64 处位移） | 诊断中间态；输出 `06aae135…`，不含后续 INI 修复，不是最终版 |
| `build_release_v11.py` | 组装发布目录、manifest、SHA256SUMS 与 ZIP；打包前校验最终 RGFX 哈希，并写入安装器使用的 `original_rgf` 原版白名单 | **已用于当前 2027-01-01 v1.1.1 发布包** |
| `asm/decoder.asm`、`asm/decoder.bin` | 3 字节解码器源码/172 字节二进制 | 用于最终 v1.1 构建 |
| `asm/decode_*.bin`、`asm/draw_*.bin`、`asm/jmp_c0112.bin` | DBC 补丁用的其它小汇编补丁 | 用于最终构建 |
| `data/RGFX_dbc_v1.1_manifest.json` | 历史错误 final 的 DBC 补丁 manifest（含 64 处 font array 记录） | 供热修脚本定位；不含译文 |
| `experimental/build_fontsel_full_v11.py` | 曾尝试把 FONTSEL/FONTNORM/FONTSELS/FONTNORS 扩到 2,547 字形 | 实验性，未用于最终产物 |

## 使用注意

- 所有脚本默认工作区都在 `_workspace.py` 中定义；原作者的 `N:\DS工作区` 等硬编码已移除。
  仍依赖私有输入，详见 `../docs/BUILDING.md`。
- `patch_rgfx_dbc_v11.py` 的默认 `--asm-dir` 是本目录的 `asm/`，默认
  `--functions` 是仓库根目录的 `tools/data/functions.txt`。它要求 `decoder.bin` 恰好
  172 字节，并把 84 字节 INI 控制字节桩写入对象 2 尾部
  `0x13DFAC..0x13DFFF`；写入前会校验原始三个指令点和全零尾部。
- 2026-12-28 在作者工作区从 `backup/before_rtx_ui/RGFX.EXE`
  （SHA-256 `123b3241…c222`）实际重跑了 DBC → glyphcache → finalizer，得到最终 RGFX
  `bdeb8423…9633`；该哈希与游戏中实测通过的 EXE 一致。随后 `build_release_v11.py`
  生成并验证了旧 `Redguard_CN_v1.1_20261228.zip`（`3b0581ff…cfa1`）；该包缺少原版
  RGFX 校验，已被取代，不要再用于安装。
- 2027-01-01 的 v1.1.1 仅改安装器、manifest、README 和版本/日期常量，并用同一批最终
  二进制重新打包。`ORIGINAL_RGFX` 只放行 GOG Glide 原版 1,899,256 字节、SHA-256
  `5cae667f…c07d2`，安装器据此拒绝 Steam 软件渲染版改名和未知哈希；当前 ZIP 为
  `Redguard_CN_v1.1.1_20270101.zip`（`b5c74ee5…5131`）。
- `build_release_v11.py` 会拒绝不是最终哈希的 RGFX，必须使用修正流水线的最新输出。
- 这些脚本包含作者工作区的路径/导入适配；本分支仍不包含原版游戏、私有译文输入或
  最终二进制产物。
