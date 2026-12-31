# Redguard 中文汉化补丁 v1.1.1 — 源码与验证记录

> **状态：v1.1.1 安装器加固修订已完成并验证（2027-01-01）。** 本修订沿用 v1.1
> 的全部汉化内容，RGFX、字体、GXA、RTX 与译文均未改变。最终 RGFX SHA-256 为
> `bdeb8423c2ea1d1d947f7649def96c96f7b371d32632da81936ec8c4e9239633`；
> 当前发布 ZIP 为 `Redguard_CN_v1.1.1_20270101.zip`
> （SHA-256 `b5c74ee5111b5bed4add22487179506859f71e7e3bbb956fe9b07e6a83635131`）。
> v1.1.1 安装器只接受校验通过的 GOG Glide 原版 `RGFX.EXE`；Steam 软件渲染版改名冒充
> 或同大小错误哈希都会在创建备份/写入前被拒绝。干净 GOG 副本的安装和卸载回归通过。
> 旧 `Redguard_CN_v1.1_20261228.zip` 没有这项保护，已被取代，请勿再用于安装。

本目录对应 `v1.1-wip` 分支；`main` 没有改动，仍代表公开的 v1.0 发布线。是否合并
或上传最终二进制发布包由维护者决定。仓库按项目原则继续只提交源码、文档和校验值，
不提交完整译文、原版游戏资产或含译文的二进制/发布 ZIP。

## 当前状态速览

| 部分 | 状态 |
| --- | --- |
| 全量 `ENGLISH.RTX` 文本（4,831 条）与结构校验 | 通过；35 条声效标签保持字节不变 |
| 3 字节字形编码（2,547 字形） | 已实现；普通界面、物品名与影片字幕均验证 |
| 字体数组布局修正（64 字节） | 已修正并集成最终 RGFX |
| 320 行影片中文字幕 | `MENU_v1.1.INI` 写入、读取保留与屏幕显示均验证通过 |
| 单字“亲”与最长 3 行长句 | 通过；字形 id 306 解码与三行排版均正常 |
| 标题画面 `STARTUP2.GXA` | 完整中文重制版，最终发布包中实测显示“红卫传” |
| 地图 `MAPMAP.GXA` | 保留原版 BPAL 调色板，只使用 62 个安全索引 |
| 发布包安装/启动/卸载 | 通过；卸载后 11 个目标文件哈希全部恢复 |
| 安装器原版 `RGFX.EXE` 校验 | 通过；仅放行 GOG 大小/SHA-256；Steam 改名和未知哈希在写入前拒绝 |
| `main` 分支 | 未改动，仍为 v1.0 发布线 |

完整测试结果、哈希和限制见 [STATUS.md](STATUS.md)。

## 目录

| 路径 | 内容 |
| --- | --- |
| [tools/](tools/) | v1.1 构建脚本（字符集、字库、菜单/字幕、RTX 目标表、RGFX、GXA、发布） |
| [tools/asm/](tools/asm/) | 3 字节解码器 `decoder.asm/.bin` 及各解码/绘制入口的小补丁 |
| [tools/data/](tools/data/) | 历史错误 final 的 DBC 补丁 manifest（供热修脚本定位 64 处字段） |
| [tools/experimental/](tools/experimental/) | 曾尝试扩展 FONTSEL/FONTNORM 的实验脚本，未用于最终产物 |
| [release_src/](release_src/) | 最终安装器、卸载脚本及安装说明 |
| [docs/BUILDING.md](docs/BUILDING.md) | 外部输入、环境变量、依赖与完整构建顺序 |
| [docs/FONT_LAYOUT_FIX.md](docs/FONT_LAYOUT_FIX.md) | 字体数组 off-by-one 的 64 字节修正与验证 |
| [docs/SUBTITLE_FIX.md](docs/SUBTITLE_FIX.md) | 字幕被 MENU 读取器删除控制字节的根因、修补与字节实验 |
| [docs/DEBUGGING.md](docs/DEBUGGING.md) | DOSBox Debugger 方法、运行时地址映射、断点行为与调用链 |

## 实现要点

- **3 字节字形码**：前导字节为 `0x01..0x08`，续字节为
  `0x0E..0x19, 0x1B..0x1F, 0x7F`（18 个，故意排除 DOS 文本 EOF `0x1A`）。
  `glyph_id = 224 + (lead - 1) * 324 + c1 * 18 + c2`，容量 2,592。
  `REDSEL.FNT` 使用 2,547 个字形（`disabled_id = 2546`）。
- **RGFX**：`0xC0112` 处跳转到新增的 `0x13DF00` 解码器；字体对象后续数组按
  `2 * (N - 256)` 重新定位；字形缓存容量由 `0x1400` 扩到 `0x2000` 项（对象 7 的
  vsize 扩为 `0x110000`）；OpenFont 的约 35 KB 临时结构移到静态地址 `0x4F0000`。
- **MENU 读取**：`FUN_00043ffc` 与 `FUN_00044556` 原本会删除或截断 `<0x20` 的控制字节。
  最终 RGFX 在对象 2 尾部加入 84 字节桩并重定向三个丢弃点，放行三字节编码实际使用的
  `0x01..0x08` 与 `0x0E..0x1F` 控制字节，同时保留空白控制字符和可打印 ASCII 的原始
  语义。详见 [docs/SUBTITLE_FIX.md](docs/SUBTITLE_FIX.md)。
- **RTX**：v1.0 的 `tools/patch_rtx_ui.py` 可以消费 v1.1 的目标表，生成 4,831 条
  文本替换；其中 396 条为界面文本、4,435 条为其余可见文本，35 条声效标签不变。
- **字幕折行**：`wrap_movie_subtitles_v11.py` 模仿游戏的 `FUN_000b4485`，只在
  ASCII 空格处断行，因此为有需要的条目预插断行空格；最终保存的 `MENU.INI` 保留了
  这些空格，最长 3 行条目已在游戏中完整显示。

## 构建与验证

完整构建顺序和私有输入要求见 [docs/BUILDING.md](docs/BUILDING.md)。2026-12-28 的
最终构建已使用更新后的 `patch_rgfx_dbc_v11.py` 从正确中间态重跑：

```text
输入 RGFX（before_rtx_ui，SHA-256 123b3241…c222）
  → DBC / 字体布局 / INI 读取修复（97 处补丁）
  → 字形缓存扩容
  → OpenFont finalizer
  → RGFX_v1.1_final_20261228.EXE（bdeb8423…9633）
```

最终 ZIP 在隔离副本中的安装、启动、字幕显示和卸载验证见 [STATUS.md](STATUS.md)。

## 不包含的内容

按照仓库不公开翻译数据、也不包含完整游戏资产的原则，本分支**不包含**：

- 完整译文、校对表、术语表，以及包含译文文本的中间 JSON（`ui_translations_v1.1.json`、
  `rtx_targets_v1.1.json`、`movie_subtitles_wrapped_v11.json` 等）；
- 完整 `ENGLISH_v1.1.RTX`（约 284 MB）、`ENGLISH.RTX.rtxp`（约 99 MB）或发布 ZIP；
- `RGFX.EXE`、`REDSEL.FNT`、其余字库、GXA 图片等最终二进制产物；
- 原版游戏文件、Ma Shan Zheng 字体文件、DOSBox Debugger 或其 Windows 控制台注入工具；
- 调试期间的截图、屏幕缓冲原始转储与工作区外脚本。

这些输入需要你自行准备合法游戏文件和私有工作区；仓库根目录的 `.gitignore` 已忽略
`v1.1/out/` 与 `v1.1/release/`，避免误提交含译文的构建产物。

## 使用提醒

- 不要使用历史 `RGFX_v1.1_final.EXE`（`75125543…`）或 `Redguard_CN_v1.1_20261226.zip`：
  它们包含字体数组布局错误且不含 MENU 控制字节修复。最终二进制是
  `RGFX_v1.1_final_20261228.EXE`；当前发布包是
  `Redguard_CN_v1.1.1_20270101.zip`。旧 `Redguard_CN_v1.1_20261228.zip` 缺少
  原版 RGFX 校验，不要再用于安装。
- `tools/patch_rgfx_dbc_v11.py` 已同时包含 DBC、字体布局和 MENU 读取修复；
  `tools/fix_rgfx_font_arrays.py` 只用于从历史错误 final 复现纯字体布局候选
  `06aae135…`，不是最终版。
- 源码来自作者工作区，原来的 `N:\...` 绝对路径已改为
  [`tools/_workspace.py`](tools/_workspace.py) 的环境变量解析，并将对私有副本
  `le_parse_reference` 的导入改为仓库内字节相同的 `tools/le_parse.py`。
- 许可：代码沿用仓库根目录的 [LICENSE](../LICENSE)；字体相关许可见
  [release_src/FONT_NOTICE.txt](release_src/FONT_NOTICE.txt)，发布时同样附带
  Ma Shan Zheng 的 SIL OFL 1.1 许可文本。
