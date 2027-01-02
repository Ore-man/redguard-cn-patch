# Steam v1.0.1 构建与验证说明

公开仓库只包含构建源码、文档和哈希；译文、游戏原文件、最终 EXE/字体/GXA/RTX 差分与发布 ZIP
属于私有输入/输出，不提交。以下命令在仓库根目录运行，路径示例使用本机工作区。

## 1. 环境

- Windows + PowerShell 5.1 或更新；
- Python 3.12（作者环境）；
- 依赖：`capstone>=5.0`、`Pillow>=10`、`fontTools>=4.50`、`numpy>=1.26`、`opencv-python-headless>=4.8`；
- 如果依赖在单独目录，设置环境变量 `REDGUARD_BUILDDEPS`（本机为 `N:\RG_Tools\builddeps`）。

## 2. 私有输入

1. **真实 Steam 基线的隔离只读副本**（以 `N:\RG_Steam_Work\baseline` 为例，已排除 `SAVEGAME`）：
   - `Redguard\RG.EXE`：4,241,144 字节，SHA-256 `43450fb0fa82091fe4e4e9ad73e16fc35586c1091a25f11cec07d18078255097`；
   - 以及 Steam v1.0 基线 `ENGLISH.RTX`、`MENU.INI`、`KEYS.INI`、`SYSTEM.INI`、`fonts\FONT*.FNT`、`fonts\REDSEL.FNT`、`system\STARTUP2.GXA`、`system\MAPMAP.GXA`。
2. **GOG 原版 `RGFX.EXE`**：SHA-256 `5cae667f…c07d2`，只读自合法 GOG 安装（本机 `H:\GOG Galaxy\games\Redguard\Redguard`）。
3. **GOG v1.0 payload `RGFX.EXE`**：SHA-256 `34bfed65…2417`，位于仓库公开 `payload/RGFX.EXE`；用于提取 v1.0 界面串差分。
4. **GOG v1.1 私有输入**：从最终交付包的重建输入归档解压，含 `Redguard_UI_工作区/ui_charset.json`、`final_assets/KEYS.INI`、`人工翻译图片/_title4CN.png`、`MaShanZheng-Regular.ttf` 等。
5. **GOG v1.1 最终资源**：`final/REDSEL.FNT`、`final/MAPMAP.GXA`、`final/MENU_v1.1.INI`、`final/ENGLISH.RTX.rtxp`、`final/ENGLISH.RTX.rtxp.summary.json`。

本次构建私有输入/输出均位于 `N:\RG_Steam_Work`，没有读取真实 `SAVEGAME`。

## 3. 生成私有界面串目标表

```powershell
$env:REDGUARD_BUILDDEPS = 'N:\RG_Tools\builddeps'
python steam\tools\extract_ui_targets_steam.py `
  --gog-original 'N:\RG_Steam_Work\gog_RGFX_original.EXE' `
  --gog-v10 'payload\RGFX.EXE' `
  --steam-original 'N:\RG_Steam_Work\baseline\Redguard\RG.EXE' `
  --out 'N:\RG_Steam_Work\private\ui_targets_steam.json'
```

输出 18 个等长槽位，合计 251 字节。生成器会断言三份输入 SHA-256，构建器会断言目标表的
Steam 基线哈希。

## 4. 生成负载

```powershell
python steam\tools\build_steam_assets.py `
  --steam-game 'N:\RG_Steam_Work\baseline\Redguard' `
  --rebuild-inputs 'N:\RG_Steam_Work\rebuild_inputs' `
  --gog-final 'N:\DS工作区\Redguard_v1.1_最终版\final' `
  --ui-targets 'N:\RG_Steam_Work\private\ui_targets_steam.json' `
  --out-dir 'N:\RG_Steam_Work\out_payload_v1.0.1' --clean
```

脚本产物（私有）：

| 文件/目录 | 说明 |
| --- | --- |
| `RG.EXE` | Steam 专用补丁后的 EXE，哈希 `9a59665d…60e1` |
| `MENU.INI` | GOG v1.1 最终菜单（非文本行与 Steam 逐字节一致检查） |
| `KEYS.INI` | Steam 绑定 + GOG v1.0 中文按键名 |
| `SYSTEM.INI` | Steam 原版仅把唯一一处 `dialog_print_text=0` 改为 `=1`，其余字节不变，哈希 `d4b6ea79…c6a0a` |
| `fonts/FONTSEL.FNT` 等四字体 | 从 Steam 原字体重建，208→224 槽位 |
| `fonts/REDSEL.FNT` | GOG v1.1 最终 2547 字形字体 |
| `system/STARTUP2.GXA` | 保留 Steam 原始 BPAL 的中文标题，哈希 `bd5947aa…b267` |
| `system/MAPMAP.GXA` | GOG v1.1 最终地图（原地图调色板），哈希 `1758bf3e…910c` |
| `rtx/ENGLISH.RTX.rtxp` | GOG v1.1 最终差分，哈希 `e031bd7b…aec2` |
| `build_info.json`、`RG_manifest.json` | 私有构建摘要（不入 Git） |

`build_steam_assets.py` 会执行以下强校验：Steam 所有基线哈希、字体重建后可复现哈希、
标题调色板原样保留且大小为 308,048、包内文件哈希。标题若生成非预期哈希会停止。

## 5. 手工应用（仅开发诊断）

```powershell
python steam\tools\patch_rg_steam.py `
  'N:\RG_Steam_Work\baseline\Redguard\RG.EXE' `
  'N:\RG_Steam_Work\private\RG_Steam_v1.0.1.EXE' `
  --ui-targets 'N:\RG_Steam_Work\private\ui_targets_steam.json' `
  --manifest 'N:\RG_Steam_Work\private\RG_Steam_v1.0.1_manifest.json'
```

`patch_rg_steam.py` 安装 172 字节解码器到 `0x115a80`、84 字节 INI 桩到 `0x115b2c`、把代码对象
扩到 `0x106000`、末尾 BSS 对象 4 扩到 `0x110000`、OpenFont 临时缓冲放到 `0x5c0000`，
保持 3 处内联解码块首条重定位指令不被覆盖，并验证最终 69 个字体数组访问全部改写。

## 6. 组装发布包

```powershell
python steam\tools\build_release_steam.py `
  --payload-dir 'N:\RG_Steam_Work\out_payload_v1.0.1' `
  --out-root 'N:\RG_Steam_Work\release' `
  --rtx-summary 'N:\DS工作区\Redguard_v1.1_最终版\final\ENGLISH.RTX.rtxp.summary.json'
```

生成 `Redguard_CN_Steam_v1.0.1_20270102.zip`（含私有负载和 Steam 专用安装/卸载器）及
`manifest.json`、`SHA256SUMS.txt`。公开仓库不提交该 ZIP。

## 7. 安装/卸载

测试用 Windows PowerShell 5.1 的 `powershell.exe`（安装包内的 `.ps1` 以 UTF-8 BOM + CRLF 写出）：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\install_redguard_ui.ps1 `
  -GameDir 'N:\RG_Steam_Work\final_test\Redguard' -Force
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\uninstall_redguard_ui.ps1 `
  -GameDir 'N:\RG_Steam_Work\final_test\Redguard' -Force
```

安装器只接受 manifest 中的 `original_rg_exe`（Steam `RG.EXE` 大小/哈希）和全部
`original_files`、原始 `ENGLISH.RTX`；GOG `RGFX.EXE` 或未知版本会在备份/写入前拒绝。
备份目录前缀 `Redguard_Steam_CN_backup_`，安装记录 `Redguard_Steam_CN.installed.json`。
最终包在干净副本上安装后 12/12 个目标哈希一致，卸载后 12/12 个原版哈希恢复；
错误 `SYSTEM.INI`、错误 `RG.EXE` 与 GOG 标题均被拒绝。完整记录见 [../STATUS.md](../STATUS.md)。

### 自动探测回归（v1.0.1）

`redguard_ui_common.ps1` 的自动探测只把**实际存在**的目录加入 Steam 库候选；路径拼接改用
`[System.IO.Path]::Combine`，存在性检查改用 .NET `File.Exists` / `Directory.Exists`，因此
注册表、`libraryfolders.vdf` 或硬编码列表中不存在的盘符（如无 E: 盘时的 `E:\SteamLibrary`）
会被安全跳过，不会在 `$ErrorActionPreference='Stop'` 下中止。回归测试需在 Windows
PowerShell 5.1 下、缺少部分盘符的机器上以 `$ErrorActionPreference='Stop'` 执行
`Get-RedguardGameDirs` 与不带 `-GameDir` 的 `Resolve-RedguardGameDir`，并确认能在隔离的
仿真 Steam 库目录下返回正确的 `Redguard` 路径。完整测试记录见 [../STATUS.md](../STATUS.md)。
