# Redguard 中文汉化补丁

《The Elder Scrolls Adventures: Redguard》（上古卷轴冒险：红卫）的非官方简体中文汉化补丁。
仓库包含 GOG Glide 版发布线与独立的 Steam 软件渲染版移植线；两者使用不同可执行文件与安装器，
不能混用。

> **Steam 专用线（`steam版` 分支，v1.0.1，2027-01-02）：** 已为 Steam 软件渲染版
> `Redguard\RG.EXE`（4,241,144 字节，SHA-256 `43450fb0…5097`）实现独立移植：重新定位
> 解码器/字体布局/字形访问，重建 Steam 专用界面字体与保留原调色板的中文标题，并完成
> 隔离副本安装、运行与回滚验证。v1.0.1 修复了安装器/卸载器自动探测 Steam 库时在
> 缺少某些盘符（如 E:）的机器上提前终止的问题。源码、Steam 专用补丁器、安装器与验证记录见
> [steam/README.md](steam/README.md) 与 [steam/STATUS.md](steam/STATUS.md)。
> Steam 线不覆盖、也不修改 GOG v1.1.1 发布包；完整包与含译文二进制同样不提交到公开仓库。

`main` 发布线当前版本：**UI v1.0**（2026-12-16 发布，2026-12-25 术语校对同步修订；包名沿用 `Redguard_UI_CN_v1.0_20261216`）。
v1.0 范围：界面、HUD、物品文字、按键显示名与双语地图；对话、影片字幕与书籍正文不在 v1.0 范围内。

> 这是一个非官方、爱好者制作的补丁，与 Bethesda Softworks / ZeniMax Media 无关，也未获其认可或背书。
> 本仓库不包含完整游戏，也不包含完整的原版 `ENGLISH.RTX`；请使用自己合法拥有的英文 GOG Glide 版游戏。

> **v1.1.1 安装器加固修订（`v1.1-wip` 分支，2027-01-01）：** v1.1 完整汉化增加全量可显示
> `ENGLISH.RTX` 文本、320 行影片字幕、中文标题与完整中文地图。影片字幕根因（MENU 读取器
> 删除三字节控制字节）和字体数组布局问题均已修复；最终 RGFX SHA-256 为
> `bdeb8423c2ea1d1d947f7649def96c96f7b371d32632da81936ec8c4e9239633`。v1.1.1
> 只加固安装器：安装前校验 GOG Glide 原版 `RGFX.EXE` 的大小和 SHA-256，拒绝 Steam
> 软件渲染版改名冒充或未知哈希版本，并停止在创建备份/写入之前。当前发布包为
> `Redguard_CN_v1.1.1_20270101.zip`
> （SHA-256 `b5c74ee5111b5bed4add22487179506859f71e7e3bbb956fe9b07e6a83635131`）；
> 旧 `Redguard_CN_v1.1_20261228.zip` 已被取代。补丁仍只支持 GOG Glide 版，不支持
> Steam 版；这不是 Steam 移植。源码、修补和
> 验证记录见 [v1.1/README.md](v1.1/README.md)，测试与哈希详见
> [v1.1/STATUS.md](v1.1/STATUS.md)。`main` 仍代表 v1.0 发布线。按项目原则，含译文的
> 最终二进制和发布 ZIP 不随本仓库提交。

## 下载与安装

可下载 [dist/Redguard_UI_CN_v1.0_20261216.zip](dist/Redguard_UI_CN_v1.0_20261216.zip)，完整解压后运行 `install.bat`。

1. 关闭 Redguard。
2. 将发布包完整解压到任意目录（不要只单独复制某个文件）。
3. 双击 `install.bat`。安装器会自动寻找游戏目录；找不到或有多个候选时，会提示你选择包含 `RGFX.EXE` 的文件夹。
4. 安装完成后启动游戏。

也可以在 PowerShell 中显式指定游戏目录：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\install_redguard_ui.ps1 -GameDir "<你的游戏目录>"
```

**要求：** Windows、Windows PowerShell 5.1 或更新版本、英文 GOG Glide 版 Redguard。
安装器要求原始 `ENGLISH.RTX` 的 SHA-256 为：

```text
af94a5a70ef5965a7e5d949a767a13c70943b95df1a314baa181c9cc6f35a56c
```

不匹配时安装器会停止，不覆盖文件。安装前请关闭游戏。安装会创建约 190 MB 的回滚备份；
如果游戏位于受保护目录，请以管理员身份运行。

**注意：** 安装器会替换 `MENU.INI` 与 `KEYS.INI`；已有自定义菜单设置或按键绑定请先备份。
更完整的安装、故障排除与回滚说明见 [README.txt](README.txt)。

## 卸载与回滚

双击 `uninstall.bat`，或运行：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\uninstall_redguard_ui.ps1 -GameDir "<你的游戏目录>"
```

请勿在卸载前删除游戏目录中的 `Redguard_UI_CN_backup_*` 文件夹。卸载完成后备份仍会保留，
确认无误后可手动删除。

## 当前版本的范围

**已汉化（UI v1.0）：**

- 主菜单、存档/读取、设置、控制、书页控制等菜单文字；
- 按键显示名；
- HUD 交互提示与状态提示；
- 物品名称、物品描述；
- 双语地图标签：在英文地图上叠加中文地名，保留英文与版权署名。

2026-12-25 术语校对同步修订了界面译名：里克顿、暗精灵、卡吉特、
精灵神器·卷三、红卫人：英雄与历史、无休同盟、伊萨拉归来。
发布包文件名与版本号保持 v1.0 不变，详见 [CHANGELOG.md](CHANGELOG.md)。

**不在 v1.0 范围内：**

- 对话正文、影片字幕、书籍正文；
- 标题画面 `STARTUP2.GXA`、9 个加载画面、`CREDITS.TXT` 仍保留英文；
- `SAVEGAME` 与 `SYSTEM.INI` 不被修改。

安装器会修改或替换以下游戏文件：

| 文件 | 改动 |
| --- | --- |
| `RGFX.EXE` | 界面字符串、双字节字体引擎、字形缓存容量修复 |
| `ENGLISH.RTX` | 以 `rtx/ENGLISH.RTX.rtxp` 字节级差分修改，而非整文件替换 |
| `system/MAPMAP.GXA` | 双语地图 |
| `fonts/REDSEL.FNT`、`fonts/FONTSEL.FNT`、`fonts/FONTNORM.FNT`、`fonts/FONTSELS.FNT`、`fonts/FONTNORS.FNT` | 中文点阵字体 |
| `MENU.INI`、`KEYS.INI` | 中文菜单与按键显示名 |

这些改动在隔离的完整游戏副本中做过启动与游戏内验证（主菜单、读取页面、HUD 提示、
书页字体反复加载、地图叠加等）。详见 [README.txt](README.txt)。

## 仓库内容

| 路径 | 内容 |
| --- | --- |
| `install.bat`、`install_redguard_ui.ps1`、`redguard_ui_common.ps1` | 安装器入口、校验与回滚逻辑（源码） |
| `uninstall.bat`、`uninstall_redguard_ui.ps1` | 卸载器入口与逻辑（源码） |
| `payload/` | 应用补丁所需的修改后文件（字体、`RGFX.EXE`、INI、地图等） |
| `rtx/ENGLISH.RTX.rtxp` | 对原始 `ENGLISH.RTX` 的字节级差分 |
| `manifest.json`、`SHA256SUMS.txt` | 发布文件清单与校验值 |
| `dist/Redguard_UI_CN_v1.0_20261216.zip` | v1.0 原始发布包 |
| `README.txt` | 随发布包提供的完整安装/故障排除/验证说明 |
| `FONT_NOTICE.txt`、`LICENSE_MaShanZheng_OFL.txt` | 中文字体的修改说明与 OFL 1.1 许可 |
| `tools/` | 构建工具源码（不含翻译数据；部分工具需要自备翻译/字符映射输入），见 [tools/README.md](tools/README.md) |
| `docs/BUILDING.md` | 构建流程概览、工具覆盖范围与有意未公开的内容 |
| `CHANGELOG.md` | 版本更新记录 |

## 构建工具（源码）

`tools/` 保留了 v1.0 使用的低层构建工具：RTX 字形字符串补丁与 RTX 差分、
DBCS 解码器补丁、字形缓存扩容、点阵字体生成和双语地图叠加。具体命令、
依赖与输入格式见 [tools/README.md](tools/README.md)。

按本项目“不公开校对表/翻译表”的原则，`tools/` 不包含翻译数据、翻译表或
上游的菜单/按键文字写入与译文编码脚本。仓库中的预构建载荷是受支持的安装方式；
若要重新生成译文，需要自备相应输入。

## 校验

- v1.0（2026-12-25 同步修订）发布包 SHA-256：`2fb0bb14ad94de2d334de66827c1e5c41bed6197909a60bb435228e310580b59`
- 原始 `ENGLISH.RTX` SHA-256：`af94a5a70ef5965a7e5d949a767a13c70943b95df1a314baa181c9cc6f35a56c`
- 补丁载荷、RTX 差分、目标大小等详见 `manifest.json` 与 `SHA256SUMS.txt`。

`SHA256SUMS.txt` 覆盖随发布包提供的文件；仓库首页新增的说明文档与打包文件不在此清单内。

## 不包含的内容

本仓库**不包含**：

- 专有名词校对表；
- 游戏文本翻译表；
- 内部翻译、审校工作底稿；
- 完整原版游戏或完整原版 `ENGLISH.RTX`。

补丁载荷中已编译、已编码的中文界面是最终产物；可编辑的翻译/校对表不属于本仓库。

## 字体许可

游戏内中文点阵字体派生自 **Ma Shan Zheng Regular**，使用 SIL Open Font License 1.1。
Copyright 2018 The Ma Shan Zheng Project Authors（<https://github.com/googlefonts/mashanzheng>）。
许可全文见 [LICENSE_MaShanZheng_OFL.txt](LICENSE_MaShanZheng_OFL.txt)，修改说明见
[FONT_NOTICE.txt](FONT_NOTICE.txt)。

## 许可证

- **源代码**：安装/卸载脚本与 `tools/` 下的构建工具采用 MIT 许可，见 [LICENSE](LICENSE)。
- **项目原创译文与原创文档**：采用 CC BY-NC-SA 4.0 许可，见
  [LICENSE-CC-BY-NC-SA-4.0.txt](LICENSE-CC-BY-NC-SA-4.0.txt)。
- **字体**：SIL Open Font License 1.1，见
  [LICENSE_MaShanZheng_OFL.txt](LICENSE_MaShanZheng_OFL.txt)。
- **原版游戏及修改后的游戏文件**：原版游戏、商标与相关素材归其权利人所有。
  补丁载荷中的游戏派生文件仅为把补丁应用到合法拥有的游戏而提供；本项目不因
  上述许可证主张或重新授权原版游戏及其派生文件。

## 贡献

欢迎通过 Issue 反馈安装、兼容性、回滚或显示问题；提交前请阅读
[CONTRIBUTING.md](CONTRIBUTING.md)。请勿提交完整游戏文件、专有名词校对表、
游戏文本翻译表或其他未获授权的素材。

## English overview

A community-made Simplified Chinese localization patch for **The Elder Scrolls
Adventures: Redguard** (GOG Glide edition). The **main** release line is currently
**UI v1.0**, covering the interface, HUD prompts, item names/descriptions, key display
names and a bilingual map overlay; dialogue, movie subtitles and book text are not
translated in v1.0. The **v1.1 branch** completes the full readable RTX text, 320
movie subtitles, Chinese title art and a full Chinese map, with its final RGFX and
release package verified in an isolated game copy. The 2027-01-01 **v1.1.1** revision
keeps those payloads unchanged and hardens the installer with an original GOG Glide
`RGFX.EXE` size/SHA-256 allowlist, rejecting renamed Steam software-rendered builds and
unknown versions before any write. See the Chinese sections above and
[v1.1/README.md](v1.1/README.md) for status, hashes and build details.

This is an unofficial fan project, not affiliated with or endorsed by Bethesda
Softworks or ZeniMax Media. This repository contains no full game and intentionally
excludes the terminology proofreading workbook and game-text translation tables.
Project source code is MIT-licensed; original translation text and documentation
are licensed under CC BY-NC-SA 4.0. Original game assets remain the property of
their respective rights holders.
