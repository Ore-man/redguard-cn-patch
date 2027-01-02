# Steam 软件渲染版 v1.0.1 验证状态

版本：**1.0.1**（2027-01-02）；分支：`steam版`。

v1.0.1 仅修复安装器/卸载器的 Steam 库自动探测；游戏负载、12 个目标的补丁后哈希和
实机运行资产与 v1.0 完全一致。v1.0 首次发布于 2027-01-01。

本文件只记录可公开的哈希、补丁范围和验证结论。发布 ZIP、补丁后的二进制、字体、
GXA、RTX 差分及任何译文均留在作者私有工作区，不进入本仓库。

## 1. 基线与补丁范围（实际 Steam 文件）

| 原版文件 | 大小（字节） | SHA-256 |
| --- | ---: | --- |
| `RG.EXE` | 4,241,144 | `43450fb0fa82091fe4e4e9ad73e16fc35586c1091a25f11cec07d18078255097` |
| `ENGLISH.RTX` | 184,687,877 | `af94a5a70ef5965a7e5d949a767a13c70943b95df1a314baa181c9cc6f35a56c` |
| `SYSTEM.INI` | 5,230 | `6dae947b2b224d4f6a90d4831b4c9c4707f5bc0b49c1401297e5a9f95d5bf898` |
| `MENU.INI` | 42,023 | `f44d2d267e0edd37e6be299f92fee15542b8d3d978a71c7e9ffc3368f0b16c0a` |
| `KEYS.INI` | 3,034 | `a3cf874dc74345fe387d28d96880453f6ed2f3c323f24c85bc48bd28bce9ed51` |
| `fonts/FONTSEL.FNT` | 36,020 | `e6ebf92f34283342aced485fdf0da835a9d3ae270559de400ebad6d2cbecc4f8` |
| `fonts/FONTNORM.FNT` | 33,509 | `d7bb58a8d1cf3da4d307b516c5e51d6e9f3762981be8c42875b33eae0d6ae54a` |
| `fonts/FONTSELS.FNT` | 13,632 | `302d53c84380d3d20cf2f823d27b057c3aed39097c1e5649e57ce702379b4289` |
| `fonts/FONTNORS.FNT` | 11,346 | `67dc704d64e5aac5a7f1d15ef1d5025ea3794b72df8194778faa87f400be29d9` |
| `fonts/REDSEL.FNT` | 34,108 | `c68b5bb5d88ac8df7ae0a861aa9ad1d1651a932370cab487ae6fdd4ef8e1ccbb` |
| `system/STARTUP2.GXA` | 308,048 | `6835d526521bafe119d32beaae0732e53e22e0fea43389c242358550ce1a3518` |
| `system/MAPMAP.GXA` | 308,048 | `9841086f776cb28e7a689ab5e631be5a49c1a326b12d45cb78b94ad77d876bce` |

`RG.EXE` 补丁由 `tools/patch_rg_steam.py` 应用于 Steam 原版：

- 108 条补丁记录；172 字节 2/3 字节解码器安装到代码对象 1 尾部 `0x115a80`，84 字节
  INI 控制桩安装到 `0x115b2c`；对象 1 的 vsize 扩至 `0x106000`，末尾对象 4 扩至 `0x110000`。
- OpenFont（Steam `0xa731b`）的字体缓冲与大字库支持改造；共享字符解码函数（`0x187f8`）已定位。
- 共修改 Steam 实际存在的 69 处字体数组访问（15 个区间）；3 个内联解码块保留带 LE 重定位
  的首条指令，只改写其后字节，避免加载器重定位破坏新代码。
- Steam 没有 GOG 的固定字形缓存管理器，因此不套用缓存扩容补丁。
- 私有目标表包含 18 个等长界面字符串槽位、合计 251 字节；由 GOG 原版与 v1.0 差分提取，
  再映射到 Steam 地址。目标表本身含差分地址与基线信息，同样不进入仓库。
- 四个 Steam 界面字体以 Steam 原始文件为底保留原字形，从 208 槽扩为 224 槽并重建；
  其余两字体、地图、菜单、RTX 差分与 GOG v1.1 最终资产复用关系见
  [docs/FEASIBILITY.md](docs/FEASIBILITY.md) 与 [docs/BUILDING.md](docs/BUILDING.md)。

## 2. 字幕默认开关（`SYSTEM.INI`）

Steam 原版 `SYSTEM.INI` 中 `dialog_print_text=0`（字幕关闭），GOG 原版为 `=1`。
Steam 手册也说明默认字幕为 OFF；[Redguard Preservation 文档](https://michidk.github.io/redguard-preservation/engine/subtitles.html)
记录 `dialog_print_text = 0` 时对话槽位保持计时但“不绘制任何内容”。

为避免要求用户手动进入设置页，本补丁在负载中携带一份最小改动的 `SYSTEM.INI`：

- 仅将唯一一处 `dialog_print_text=0` 改为 `dialog_print_text=1`；大小仍为 5,230 字节，
  其余每个字节（含换行、其他设置、结尾）不变；
- 补丁后 SHA-256：`d4b6ea79413eb24ff0e9f0d092117dd41c7c1a232067064afeb7ca02b5a2600a`；
- 安装器先按 manifest 的 `original_files` 校验原版 `SYSTEM.INI` 哈希
  `6dae947b…f898`，再随其他负载一起备份、替换和还原。

## 3. 最终私有产物哈希

| 产物 | 大小（字节） | SHA-256 |
| --- | ---: | --- |
| `RG.EXE` | 4,241,144 | `9a59665d9fe8e1d8144a279e185a87ee553fd3b489026dec5932eecadf6b60e1` |
| `MENU.INI` | 43,037 | `fb631d689b88eb72fbf66d34ce9364d05033e4fbcdbf344f2a4c7fe128945d32` |
| `KEYS.INI` | 2,740 | `f7ab2be30fd3d5039b8de76391b7d867f5f7f40ed4a26b6e69eceecdc0ea822c` |
| `SYSTEM.INI` | 5,230 | `d4b6ea79413eb24ff0e9f0d092117dd41c7c1a232067064afeb7ca02b5a2600a` |
| `fonts/FONTSEL.FNT` | 75,525 | `2604e51d394c3dd0f8207b9b31a113a73c16b354bd8d35462348ed590f4b3d14` |
| `fonts/FONTNORM.FNT` | 66,176 | `0ab3727d94076490d13d09a3da88c7fbac63177dc9260ba096d8eac51f01bbeb` |
| `fonts/FONTSELS.FNT` | 35,539 | `620d3fc14600a74c2a11bdd20e9056de52895078f91861c0b87d7dee2793a9c0` |
| `fonts/FONTNORS.FNT` | 23,001 | `e5dac3a1273ec04195b3f63c2993dd76ba93515ad9d6d4a4ed40c4bdb6301ffc` |
| `fonts/REDSEL.FNT` | 1,071,155 | `c7c4f0938beb72709348baa7e1c7f44b0ff63c1502dfc3659201765fd66e9f3a` |
| `system/STARTUP2.GXA` | 308,048 | `bd5947aa4f1821f5adef5b727536fa5d7de483e3be9cdaca6a33b7db3a18b267` |
| `system/MAPMAP.GXA` | 308,048 | `1758bf3e0a3810d71fa63c89da6472aedd8e2bc28cb221cbb9728f06f8bb910c` |
| `rtx/ENGLISH.RTX.rtxp` | 99,230,118 | `e031bd7b132887e11d9160b00866ce13342102affd21fec49be0afb90d74aec2` |

RTX 最终目标为 `ENGLISH.RTX` 283,697,346 字节，SHA-256
`25d53e6eba413af14c98b8120bcf5c2a2e0ae676e3f4ff4d48431c2b79b6c6d9`。

当前发布包 `Redguard_CN_Steam_v1.0.1_20270102.zip`：**67,293,046 字节**，SHA-256
`e0577b23f28afe29612c4b2757fc9139bdea29928c0432362a9a19e9dcdb13eb`，共 23 个文件。
ZIP 与解压后的完整包只存放在作者私有工作区。

已被取代的 v1.0 包 `Redguard_CN_Steam_v1.0_20270101.zip` 为 67,292,431 字节，SHA-256
`02238921777315c9ffc839e6588d7ed1aa56fe59183bc2842de4ebc7fd557d0f`；其负载与 v1.0.1
完全相同，但安装器在缺少部分盘符的机器上无法自动探测，请使用 v1.0.1。

### 标题调色板说明

GOG v1.1 最终 `STARTUP2.GXA`（新 255 色调色板，哈希 `c5f2509a…f737e6`）在 Steam 自带
DOSBox 0.73 下显示为黑屏；Steam 原版标题可显示。最终 Steam 标题保留 Steam 原始
`STARTUP2.GXA` 的 BPAL 字节，将中文源图量化到该调色板后重建，输出哈希
`bd5947aa…b267`。该文件已在实机显示中文标题“红卫传”。

## 4. 安装器自动探测修复（v1.0.1）

v1.0 的安装器与卸载器共用 `redguard_ui_common.ps1`。旧版 `Get-SteamLibraryRoots` 把硬编码的
`D:\SteamLibrary`、`E:\SteamLibrary` 等路径全部加入候选，随后直接执行
`Join-Path $lib $rel`。在缺少 D:/E: 等盘符的机器上，Windows PowerShell 5.1 会抛出
`Cannot find drive. A drive with the name 'D' does not exist.`；由于脚本设置了
`$ErrorActionPreference='Stop'`，自动探测立即终止，双击 `install.bat` / `uninstall.bat`
就会失败。显式 `-GameDir` 不经过自动探测，因此可以绕过。

修复内容（仅安装器/卸载器公共脚本）：

- `Get-SteamLibraryRoots` 先规范化路径并以 `[System.IO.Directory]::Exists` 确认目录存在，
  再纳入硬编码路径、注册表根与 `libraryfolders.vdf` 中的库；不存在的盘符或失效库被安全跳过。
- 候选路径拼接改用 `[System.IO.Path]::Combine`，不再让 PowerShell 在构造候选路径时校验盘符。
- `Resolve-RedguardInstallDir` 改用 .NET `File.Exists` / `Directory.Exists` 并捕获异常；
  不存在的路径返回 `$null` 而不是抛错。有效 Steam 库与显式 `-GameDir` 的行为保持不变。
- 安装器与卸载器都调用同一个 `Resolve-RedguardGameDir`；不传 `-GameDir` 时自动探测现在可安全
  跳过缺失盘符，`-GameDir` 仍可显式指定。

回归验证（Windows PowerShell 5.1，`$ErrorActionPreference='Stop'`）：

- 本机无 D:/E: 盘；修复前脚本复现 `THREW: Cannot find drive. A drive with the name 'D' does not exist.`
  （位于旧版 `Join-Path $lib $rel`）。
- 解压最终 ZIP 得到的 `redguard_ui_common.ps1`：`Get-RedguardGameDirs` 不再抛错，找到真实
  Steam 库 `J:\SteamLibrary\steamapps\common\The Elder Scrolls Adventures Redguard\Redguard`；
  不带 `-GameDir` 的 `Resolve-RedguardGameDir` 返回同一路径。
- 在隔离的仿真 Steam 库 `N:\RG_Steam_Work\auto_test_lib` 下，把库根限定为该目录、文件系统
  盘符限定为 `N:\` 后，不带 `-GameDir` 的 `Resolve-RedguardGameDir` 自动返回
  `...\auto_test_lib\steamapps\common\The Elder Scrolls Adventures Redguard\Redguard`。
  这验证了安装器与卸载器共用的自动探测函数；为避免触碰真实 Steam，完整安装/卸载回归使用
  `-GameDir` 指向隔离副本。

## 5. v1.0.1 最终包安装、卸载与负向验证

环境：Windows PowerShell 5.1（`powershell.exe`），游戏为从 Steam 基线复制的全新隔离副本
`N:\RG_Steam_Work\auto_test_lib\steamapps\common\The Elder Scrolls Adventures Redguard\Redguard`
（robocopy 排除 `SAVEGAME`），安装包由 v1.0.1 最终 ZIP 解压得到。

| 项目 | 结果 |
| --- | --- |
| 安装（显式 `-GameDir` 指向隔离副本） | 退出码 0；11 个负载文件 + `ENGLISH.RTX` 共 **12/12** 个目标哈希与预期完全一致 |
| 备份 | 创建 `Redguard_Steam_CN_backup_20270102_230309`；备份内原版 `SYSTEM.INI` 为 `6dae947b…`、`RG.EXE` 为 `43450fb0…` |
| 安装记录 | `Redguard_Steam_CN.installed.json` 已生成，版本为 `1.0.1`，记录同一备份目录 |
| 卸载 | 退出码 0；**12/12** 个目标恢复为原版大小与哈希（含 `SYSTEM.INI` 回到 `6dae947b…`）；安装记录移除，备份保留 |
| 负向：`SYSTEM.INI` 改为 `d4b6ea79…`（同大小、错哈希） | 退出码 1，提示“原版文件哈希/大小不受支持：SYSTEM.INI”；未创建备份，未写入任何文件 |
| 负向：`RG.EXE` 翻转一个字节（同大小） | 退出码 1，提示 RG.EXE 不受支持；未创建备份或安装记录 |
| 负向：`STARTUP2.GXA` 换成 GOG 最终标题 `c5f2509a…` | 退出码 1，提示原版文件不受支持；未写入，文件保持被拒时的哈希 |

## 6. 实机运行验证范围

实机环境为 Steam 自带的 DOSBox 0.73，运行打过补丁的隔离测试副本（游戏文件未改动真实
Steam 目录）：

- **已取得画面证据 1：中文标题。** 启动后显示“上古卷轴冒险 / 红卫传 / 汉化 by Oreman”，
  原版标题调色板正常工作。证据：`runtime_v1.0/DOSBox-0.73/capture/rg_000.png`，
  640×480，212,017 字节，SHA-256
  `848f2fc8e06b52be9caf402bf5a3f4ad5013ee1cfd1a6a2762a7b63987cb9fbe`。
- **已取得画面证据 2：中文书本式主菜单。** 显示中文“读取 / 新游戏 / 设置 / 影片 / 退出”及
  菜单页中文项目。证据：`runtime_surface/DOSBox-0.73/capture/rg_005.png`，640×480，
  100,331 字节，SHA-256
  `eba3b7b6613b2741fbc40d4b425f30127e26cbc509bd9a1f937794f95aed033c`。
  该张菜单截图取自验证副本，仅把 DOSBox 测试配置的 `output=ddraw` 临时改为 `surface`
  以避开截屏热键注入；游戏文件与补丁负载未因此改变，最终发布包仍使用 Steam 原配置。
- 打补丁后的游戏可完成启动、字体加载、片头影片播放并正常退出；`EXIT.LOG` 记录正常清理。
- **尚未取得画面级确证：** 中文字幕（影片 320 行及游戏内对话）与游戏内 HUD/物品文字的
  实际渲染。相关链路已做静态验证（Steam 地址补丁、3 字节解码器、扩展字库、`MENU.INI`
  字幕数据、RTX 差分、`dialog_print_text=1` 默认开关），但验证过程中未捕获到可确认的
  中文字幕或游戏内文字画面。因此本版本应表述为“中文标题与主菜单实机验证通过；字幕与
  游戏内文字完成构建一致性与静态验证，画面级验证未完成”，而不是“全流程实机验证通过”。

## 7. 安全边界

- 真实 Steam 目录与真实 GOG 目录只做了读取/哈希校验，未写入、未替换、未删除任何文件。
- 所有安装、卸载与运行测试都在 `N:\RG_Steam_Work` 下的隔离副本进行，副本均排除
  `SAVEGAME`；没有读取或复制真实存档内容。
- 公开仓库不包含：译文、字幕表、字体/GXA/RTX 差分、最终 `RG.EXE`、完整游戏资产、
  发布 ZIP、私有 `ui_targets_steam.json`、测试脚本或截图。

复现构建、安装与测试的命令见 [docs/BUILDING.md](docs/BUILDING.md)。
