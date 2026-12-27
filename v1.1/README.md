# Redguard 中文汉化补丁 v1.1 — 未完成工作分支

> **WIP：这是 v1.1 工作过程中的源码快照，不是可安装或可发布的最终版本。**
>
> 当前已知的主要阻塞：**影片中文字幕不显示**。320 行中文字幕已经写入 `MENU.INI`，
> 英文原字幕也能正常显示，但换成 v1.1 中文后运行时看不到字幕。
> 字体数组布局的 off-by-one 已有候选修正（64 字节），修正后单字测试不再花屏/卡死，
> 但单字仍不可见，候选也**没有**并入发布构建，仓库内没有可交付的 v1.1 发布包。

本目录对应 `v1.1-wip` 分支，从本地 `main` 的 `17a477e`（2026-12-25 术语校对后的 UI
修订）创建。`main` 没有改动，仍代表公开的 v1.0 发布线。

## 当前状态速览

| 部分 | 状态 |
| --- | --- |
| 全量 `ENGLISH.RTX` 文本（4,831 条）与结构校验 | 已生成并校验通过；35 条声效标签保持字节不变 |
| 全部 3 字节字形编码（2,547 字形） | 已实现；普通界面、物品名中文可显示 |
| 标题画面 `STARTUP2.GXA` | 已生成并在隔离副本中验证 |
| 地图 `MAPMAP.GXA` | 最终版保留原版 BPAL 调色板，只使用原地图实际用到的安全索引 |
| 320 行影片中文字幕 | `MENU_v1.1.INI` 已生成，但**运行时不显示** |
| 字体数组布局候选修正 | 花屏/卡死不再复现，但字幕仍不可见；未并入发布构建 |
| 安装/卸载脚本 | 做过隔离安装与卸载测试，但测试包仍包含旧 `RGFX_v1.1_final.EXE` 的布局错误 |
| DOSBox Debugger 动态调试 | 命令输入、HELP/BPLIST、CPU/SELINFO、BPLM 单地址测试已完成；字幕根因尚未定位 |

完整测试结果、产物哈希和未决问题见 [STATUS.md](STATUS.md)。

## 目录

| 路径 | 内容 |
| --- | --- |
| [tools/](tools/) | v1.1 构建脚本（字符集、字库、菜单/字幕、RTX 目标表、RGFX、GXA、发布） |
| [tools/asm/](tools/asm/) | 3 字节解码器 `decoder.asm/.bin` 及各解码/绘制入口的小补丁 |
| [tools/data/](tools/data/) | 旧 `RGFX_v1.1_final.EXE` 的 DBC 补丁 manifest（供热修脚本定位 64 处字段） |
| [tools/experimental/](tools/experimental/) | 曾尝试扩展 FONTSEL/FONTNORM 的实验脚本，未用于最终产物 |
| [release_src/](release_src/) | v1.1 安装器、卸载脚本及说明草稿（仍是 WIP，文档有醒目警告） |
| [docs/BUILDING.md](docs/BUILDING.md) | 外部输入、环境变量、依赖与完整构建顺序 |
| [docs/FONT_LAYOUT_FIX.md](docs/FONT_LAYOUT_FIX.md) | 字体数组 off-by-one 的 64 字节候选修正与测试结果 |
| [docs/DEBUGGING.md](docs/DEBUGGING.md) | 动态调试方法、CPU/SELINFO 数据、BPLM 测试记录与下一步 |

## 实现要点

- **3 字节字形码**：前缀为 `0x01..0x08`，续字节为
  `0x0E..0x19, 0x1B..0x1F, 0x7F`（18 个，故意排除 DOS 文本 EOF `0x1A`）。
  `glyph_id = 224 + (lead - 1) * 324 + c1 * 18 + c2`，容量 2,592。
  `REDSEL.FNT` 使用 2,547 个字形（`disabled_id = 2546`）。
- **RGFX**：`0xC0112` 处跳转到新增的 `0x13DF00` 解码器；字形缓存容量由 `0x1400`
  扩到 `0x2000` 项（对象 7 的 vsize 扩为 `0x110000`）；OpenFont 的约 35 KB
  临时结构移到静态地址 `0x4F0000`，避免大字体撑破 DOS4GW 栈。
- **RTX**：v1.0 的 `tools/patch_rtx_ui.py` 可以消费 v1.1 的目标表，生成 4,831 条
  文本替换；其中 396 条为界面文本、4,435 条为其余可见文本，35 条声效标签不变。
- **字幕折行**：`wrap_movie_subtitles_v11.py` 模仿游戏的 `FUN_000b4485`，只在
  ASCII 空格处断行，因此为 320 行中文预插入了断行空格。折行前后都仍然不显示。

## 不包含的内容

按照仓库不公开翻译数据、也不包含完整游戏资产的原则，本分支**不包含**：

- 完整译文、校对表、术语表，以及包含译文文本的中间 JSON（`ui_translations_v1.1.json`、
  `rtx_targets_v1.1.json`、`movie_subtitles_wrapped_v11.json` 等）；
- 完整 `ENGLISH_v1.1.RTX`（约 284 MB）、`ENGLISH.RTX.rtxp`（约 99 MB）或发布 ZIP；
- `RGFX.EXE`、`REDSEL.FNT`、其余字库、GXA 图片等最终二进制产物；
- 原版游戏文件、Ma Shan Zheng 字体文件、DOSBox Debugger 或其 Windows 控制台注入工具；
- 调试期间的截图、屏幕缓冲原始转储与工作区外脚本。

这些输入需要你自行准备合法游戏文件和私有工作区；见
[docs/BUILDING.md](docs/BUILDING.md)。仓库根目录的 `.gitignore` 已忽略 `v1.1/out/`
与 `v1.1/release/`，避免误提交含译文的构建产物。

## 使用提醒

- **不要把 `release_src/` 或 `build_release_v11.py` 直接用于发布。** 发布脚本的历史输入
  `out/RGFX_v1.1_final.EXE` 已知有字体数组布局错误；字幕问题解决并重新验证前不要打包。
- `tools/patch_rgfx_dbc_v11.py` 是修正后的构建脚本（修正了 `make_offset_map()` 的
  off-by-one）。旧的错误脚本没有包含在本分支。候选 EXE 由
  `tools/fix_rgfx_font_arrays.py` 对旧 final 热修得到，候选二进制本身也不在仓库中。
- 源码来自作者工作区，已将原来的 `N:\...` 绝对路径改为
  [`tools/_workspace.py`](tools/_workspace.py) 的环境变量解析，并将对私有副本
  `le_parse_reference` 的导入改为仓库内字节相同的 `tools/le_parse.py`。
  除路径/导入外，补丁与构建逻辑未改。完整流水线未在本分支内重跑（私有的译文输入与
  原版资产不在仓库中）；所有脚本已通过 Python 编译检查。
- 许可：代码沿用仓库根目录的 [LICENSE](../LICENSE)；字体相关许可见
  [release_src/FONT_NOTICE.txt](release_src/FONT_NOTICE.txt)，最终发布时同样需要附带
  Ma Shan Zheng 的 SIL OFL 1.1 许可文本。
