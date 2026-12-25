# 构建流程与开源范围

本文说明 UI v1.0 的生产流程、仓库中提供了哪些低层工具，以及按项目要求被
有意排除的翻译相关部分。工具的参数与输入格式详见
[tools/README.md](../tools/README.md)。

## 发布版本

- 版本：UI v1.0（2026-12-16 发布，2026-12-25 术语校对同步修订）
- 适用：英文 GOG Glide 版 Redguard
- 发布物：`dist/Redguard_UI_CN_v1.0_20261216.zip`
- 载荷：`payload/`（修改后的 RGFX、INI、字体、地图）与 `rtx/ENGLISH.RTX.rtxp`
- 完整清单与哈希：`manifest.json`、`SHA256SUMS.txt`

## v1.0 流程概览

1. **原文/目标收集**：从英文版游戏提取 UI 字符串与 RTX 标签，整理菜单、提示、
   物品名/描述、按键名与地图标签。此阶段的提取结果与工作底稿不随本仓库发布。
2. **译文编码**：把菜单文字与运行时 UI 译文转换为游戏字体映射和字节编码。
   输出的目标列表交给 `tools/patch_rtx_ui.py`；字符映射交给字体构建工具。
   译文、目标列表和字符映射属于项目有意不公开的工作数据。
3. **RTX**：`tools/patch_rtx_ui.py` 对原始 `ENGLISH.RTX` 原地替换/追加字符串并
   重建索引；`tools/make_rtx_rtxp.py` 从原始/最终 RTX 生成并自检
   `ENGLISH.RTX.rtxp` 紧凑差分。安装器在用户机器上应用该差分。
4. **字体**：`tools/build_ui_fonts.py` 用字符映射重建四个一位字节 UI 字体；
   `tools/build_rtx_font.py` 用 `new_ids` 映射扩展 `REDSEL.FNT`（当前版本为 859 字形，
   字形数与禁用 ID 由字符映射 JSON 的 `N`/`disabled_id` 决定）。
   字形由 Ma Shan Zheng Regular 点阵化，OFL 许可随发布包提供。
5. **RGFX**：
   - 早期字符串替换（菜单/存档/版本对话框等）→ 已完成该步的中间 RGFX；
   - `tools/patch_rgfx_dbc.py` 安装 2/3 字节 DBCS 解码器、扩大字体对象并
     重定位字形数组访问（`--charset` 提供 `N`/`disabled_id`）；
   - `tools/patch_rgfx_glyphcache.py` 将 GX 字形缓存迁入扩大的对象 7，并把
     容量从 0xD48 提到 0x1400。
   早期字符串替换的译文配方不公开；公开的是后续与译文无关的两个补丁工具。
6. **地图**：`tools/map_bilingual_overlay.py` 读取原始 `MAPMAP.GXA` 与外部
   标签 JSON，在保留英文像素的前提下叠加中文标签。标签 JSON 不公开。
7. **打包**：把最终资产、安装/卸载脚本、字体许可、README 放进发布包，
   生成 manifest/SHA256SUMS 并压缩。打包脚本未包含在本开源整理中；仓库已有
   由该流程产出的完整性清单和发布包。
8. **安装器**：见根目录 `install_redguard_ui.ps1`、`redguard_ui_common.ps1`、
   `uninstall_redguard_ui.ps1`。这些是完整可读的 PowerShell 源码。

## 公开的工具覆盖

已公开且已在 v1.0 输入上核对输出哈希的低层工具：

| 阶段 | 工具 | 需要的私有输入 |
| --- | --- | --- |
| RTX 写入 | `patch_rtx_ui.py` | 原始 RTX、编码后的目标列表 JSON |
| RTX 差分 | `make_rtx_rtxp.py` | 原始 RTX、最终 RTX（`apply_patch()` 不需要最终 RTX） |
| RGFX DBCS | `patch_rgfx_dbc.py`、`le_parse.py`、`asm/`、`data/functions.txt` | 已完成早期字符串替换的 RGFX |
| RGFX 字形缓存 | `patch_rgfx_glyphcache.py` | 上一阶段 RGFX |
| UI 字体 | `build_ui_fonts.py`、`glyph_raster.py`、`fnt_rw.py` | 原始四个字体、字符映射 JSON、TTF |
| REDSEL 字体 | `build_rtx_font.py`、`glyph_raster.py`、`fnt_rw.py` | 原始 REDSEL、字符映射 JSON、TTF |
| 地图叠加 | `map_bilingual_overlay.py`、`gxa_util.py`、`texture_text.py` | 原始地图、标签 JSON、TTF |

## 有意未公开

- 专有名词校对表；
- 游戏文本翻译表、译文数据库、提示/物品译文和地图标签数据；
- 上游的译文/字符编码脚本、菜单文字写入、KEYS 文字写入与早期 RGFX 字符串
  替换脚本；
- 发布打包脚本与探索性/一次性分析脚本；
- 原版完整游戏或完整原版 `ENGLISH.RTX`、原始完整字体等。

因此公开仓库**不是**一个能从原版文件一键生成全部译文补丁的完整构建流水线。
它公开了低层修补/字体工具与安装器源码；译文数据按项目决定不发布。要添加新的
译文或重建发布，需要自备相应输入，并在隔离副本上测试。

## 验证依据

整理仓库时使用私有输入重新运行了工具，并将输出与 v1.0 发布版核对：RTX
最终文件、RTX 差分、DBCS 中间 RGFX、最终 RGFX、四个 UI 字体、REDSEL 字体与
地图文件均与 `manifest.json` 或实际最终产物哈希一致。完整工具清单、输入格式
和哈希摘要见 [tools/README.md](../tools/README.md)。
