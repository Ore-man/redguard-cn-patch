Redguard Steam 中文汉化补丁 v1.0.1（Steam 软件渲染版，2027-01-02）
==============================================================

一、简介
把《The Elder Scrolls Adventures: Redguard》（上古卷轴冒险：红卫）Steam 软件渲染版汉化为简体中文。
本补丁是独立的 Steam 专用版本，只修改 Steam 版 Redguard\RG.EXE，不包含、也不支持 GOG Glide 版。

汉化范围：
- 主菜单、存档/读取/设置/控制等菜单与书页、按键显示名、存档相关对话框。
- 游戏内 HUD 交互提示、状态提示、物品名称与描述。
- ENGLISH.RTX 全部 4,831 条可显示文本：4,435 条对话/旁白/提示等正文，以及 396 条界面文本；35 条声效标签保留原文。
- 5 部影片共 320 行中文字幕。
- 中文标题画面 STARTUP2.GXA（保留 Steam 原版标题调色板重建）与完整中文地图 MAPMAP.GXA。
- 2547 字形 REDSEL 字体与四个 Steam 专用界面字体。

二、Steam 专用适配
- 目标可执行文件为 Steam 软件渲染版 RG.EXE，大小必须为 4,241,144 字节，SHA-256 必须为：
  43450fb0fa82091fe4e4e9ad73e16fc35586c1091a25f11cec07d18078255097
- 补丁器按 Steam 自身布局重新安装 2/3 字节解码器、OpenFont 大字库支持与 69 处字体数组访问修补；不套用 GOG 地址。
- Steam 的标题界面使用原版调色板；GOG v1.1 的全新 255 色调色板标题在 Steam 软件渲染器上会黑屏，因此本包以 Steam 原始 STARTUP2.GXA 的 BPAL 为基底重建中文标题。
- 四个界面字体由 Steam 原始 FONT*.FNT 重建，不使用 GOG 字体文件。
- KEYS.INI 保留 Steam 原生按键绑定与文件结构，只合入中文按键显示名。
- Steam 原版 SYSTEM.INI 的 dialog_print_text=0 默认关闭对话/过场字幕；本包只把这一处改为 =1，其余设置逐字节保留，使中文字幕安装后即默认可见，无需手动操作。
- 最终 MENU.INI 与 Steam 原版结构一致（非文本行逐字节验证），使用最终中文字幕与菜单文本。
- REDSEL.FNT、MAPMAP.GXA、ENGLISH.RTX 差分使用与 Steam 原版相同基线资源的 GOG v1.1 最终资产。
- Steam 版没有 GOG 版的 0x7c 步进固定字形缓存管理器，因此不套用 GOG 的缓存扩容补丁；OpenFont 临时字体缓冲改放到扩展 BSS。
- v1.0.1 修复安装器/卸载器的 Steam 库自动探测：不存在或已失效的盘符、Steam 库目录会被安全跳过，不再因缺少 D:/E: 等盘符而终止；双击 install.bat / uninstall.bat 时无需显式指定 -GameDir。

三、系统要求
- Windows 与 Windows PowerShell 5.1 或更新版本。
- 干净的 Steam 版 Redguard，默认使用 Steam 自带 DOSBox 0.73（rg.conf 最后执行 rg）。
- 安装前请关闭游戏。
- 支持的原版校验：
  - Redguard\RG.EXE：4,241,144 字节，SHA-256 43450fb0…5097（完整值见 manifest.json）；
  - Redguard\ENGLISH.RTX：184,687,877 字节，SHA-256 af94a5a7…56c；
  - Steam 原始 MENU.INI、KEYS.INI、SYSTEM.INI、四个 FONT*.FNT、REDSEL.FNT、STARTUP2.GXA、MAPMAP.GXA 的哈希记录在 manifest.json 的 original_files 中。
- 安装器会在创建备份或写入任何文件之前校验上述基线；GOG 的 RGFX.EXE 改名或未知 Steam 版本都会被拒绝。
- 安装时会创建约 190 MB 的回滚备份，另需约 284 MB 用于修改后的 ENGLISH.RTX；请确保磁盘空间充足。
- 安装会替换 MENU.INI / KEYS.INI / SYSTEM.INI；如已有自定义设置或按键绑定，请先备份。SYSTEM.INI 仅改动字幕开关一项。

四、安装
1. 完整解压本 ZIP 到任意目录（不要只复制其中几个文件）。
2. 关闭 Redguard 与 Steam。
3. 双击 install.bat，或在 PowerShell 中运行：
   powershell -NoProfile -ExecutionPolicy Bypass -File .\install_redguard_ui.ps1 -GameDir "J:\SteamLibrary\steamapps\common\The Elder Scrolls Adventures Redguard\Redguard" -Force
   也可省略 -GameDir，由安装器从 Steam 注册表、libraryfolders.vdf 和常见 Steam 库路径自动查找。
4. 安装器校验安装包、RG.EXE、ENGLISH.RTX 及全部被替换资产后：
   - 创建备份目录 Redguard_Steam_CN_backup_<时间戳>；
   - 替换 RG.EXE、字体、STARTUP2.GXA、MAPMAP.GXA、MENU.INI、KEYS.INI、SYSTEM.INI；
   - 对 ENGLISH.RTX 应用差分补丁；
   - 校验全部安装后文件并写入 Redguard_Steam_CN.installed.json。
5. 启动游戏即可。

五、卸载 / 回滚
- 双击 uninstall.bat，或运行：
  powershell -NoProfile -ExecutionPolicy Bypass -File .\uninstall_redguard_ui.ps1 -GameDir "J:\SteamLibrary\steamapps\common\The Elder Scrolls Adventures Redguard\Redguard" -Force
- 卸载器先校验备份清单与每个备份文件，再恢复全部 12 个目标并校验，最后移除安装记录。
- 安装记录缺失、备份被修改或文件哈希不符时停止，不继续覆盖。
- 备份目录默认保留，确认无误后可自行删除。SAVEGAME 永不修改。

六、会修改的目标文件
- RG.EXE
- ENGLISH.RTX（差分应用，不整文件替换）
- system\STARTUP2.GXA
- system\MAPMAP.GXA
- fonts\REDSEL.FNT
- fonts\FONTSEL.FNT、FONTNORM.FNT、FONTSELS.FNT、FONTNORS.FNT
- MENU.INI
- KEYS.INI
- SYSTEM.INI（仅 dialog_print_text: 0 -> 1；其余字节不变）

七、字体许可
游戏内中文点阵字体派生自 Ma Shan Zheng Regular，使用 SIL Open Font License 1.1。
Copyright 2018 The Ma Shan Zheng Project Authors
https://github.com/googlefonts/mashanzheng
许可全文见 LICENSE_MaShanZheng_OFL.txt；修改说明见 FONT_NOTICE.txt。

八、验证与已知范围
- 隔离 Steam 副本启动：中文标题画面显示正常，书本式中文主菜单可操作；影片与游戏内字幕/文本的验证边界见交付说明与 STATUS.md。
- 不汉化：嵌在贴图中的书籍/信件正文、加载画面 GXA、CREDITS.TXT、LOGBOOK.TXT；不修改 SAVEGAME。
- 本补丁只针对构建号 8762689 的 Steam 英文原版（上述哈希）；未来 Steam 更新若改变 RG.EXE 或基线资产，安装器会拒绝，需重新定位后更新补丁。
- 本包不包含完整游戏或完整 ENGLISH.RTX；RTX 通过差分补丁应用到用户自己的原版文件。

九、故障排查
- “RG.EXE 的版本不受本补丁支持”：目录不是干净的 Steam 基线，或已安装其他汉化；请先用对应卸载器/Steam 校验恢复英文原版。
- “找不到 Steam 版 RG.EXE”：如果只有 RGFX.EXE，那是 GOG Glide 版，请使用 GOG 专用包。
- “未能自动找到 Steam 版 Redguard 目录”：确认 Steam 已安装并至少运行过一次、游戏位于某个 Steam 库的 `steamapps\common\The Elder Scrolls Adventures Redguard\Redguard` 下；仍无法定位时可加 `-GameDir "包含 RG.EXE 的 Redguard 目录"`。
- “原版文件哈希/大小不受支持”：单个字体、菜单、按键、标题或地图文件与 Steam 基线不符；请用 Steam 校验完整性。
- “ENGLISH.RTX 的版本不受本补丁支持”：RTX 不是原始版本或已被其他补丁修改。
- 权限不足：关闭游戏，确认游戏目录可写；必要时以管理员身份运行。
- 安装中断：保留 Redguard_Steam_CN_backup_* 备份，使用 uninstall.bat 还原或按备份清单恢复。

十、文件完整性
manifest.json 记录版本、受支持原版、每个负载文件与 RTX 差分哈希；SHA256SUMS.txt 列出包内文件。
安装器会校验这些值。请勿手动修改 payload 目录或 manifest.json。
