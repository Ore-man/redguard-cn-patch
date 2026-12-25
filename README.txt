Redguard 中文 UI 补丁 v1.0（GOG Glide 版，2026-12-25 术语校对同步修订）
==================================================

一、简介
把《The Elder Scrolls Adventures: Redguard》（上古卷轴冒险：红卫）GOG Glide 版的界面汉化为简体中文。
本补丁不包含完整游戏，也不包含完整的 ENGLISH.RTX；安装器会在你机器上的原始 ENGLISH.RTX 上应用差分补丁。

二、汉化范围
- 主菜单、存档/读取/设置/控制等菜单与书页、按键显示名、存档相关对话框。
- 游戏内 HUD 交互提示、HUD 状态提示、物品名称、物品描述。
- 游戏内地图：在英文地图像素上叠加中文地名，保留英文和版权署名。
- 不修改/不翻译：标题画面 STARTUP2.GXA、9 个加载画面 GXA、CREDITS.TXT；对话、影片字幕、书籍正文不在本轮范围内。
- 不修改 SAVEGAME 与 SYSTEM.INI。安装器会替换 MENU.INI、KEYS.INI 并先备份；安装后对菜单设置/按键绑定的修改会被还原（卸载时）。

三、系统要求
- Windows，自带 Windows PowerShell 5.1 或更新版本。
- 英文 GOG Glide 版 Redguard。游戏目录中应有 RGFX.EXE、ENGLISH.RTX、fonts、system\MAPMAP.GXA、MENU.INI、KEYS.INI。
- 安装前请关闭游戏。
- 本补丁的 RTX 差分要求 ENGLISH.RTX 为原始未修改版本：
  SHA-256 = af94a5a70ef5965a7e5d949a767a13c70943b95df1a314baa181c9cc6f35a56c
  若哈希不符，安装器会停止，不覆盖任何文件。
- 安装时会创建约 190 MB 的回滚备份；游戏目录所在磁盘需要足够空间。
- 若游戏目录在 Program Files 等受保护位置，请以管理员身份运行安装器。
- 安装时会用补丁自带的 MENU.INI / KEYS.INI 替换当前菜单和按键配置；如已有自定义设置或按键绑定，请先自行备份，安装后需手动合并。

四、安装
1. 将本补丁包完整解压到任意目录（不要只复制其中几个文件）。
2. 关闭 Redguard。
3. 双击 install.bat。
   安装器会自动查找游戏目录；若找不到或找到多个，会提示你输入/选择包含 RGFX.EXE 的游戏文件夹。
4. 也可在 PowerShell 中运行（路径按实际修改）：
   powershell -NoProfile -ExecutionPolicy Bypass -File .\install_redguard_ui.ps1 -GameDir "H:\GOG Galaxy\games\Redguard\Redguard"
   如只想跳过确认提示，可加 -Force。
5. 安装器会先校验安装包和游戏文件，然后：
   - 在游戏目录创建备份文件夹 Redguard_UI_CN_backup_<时间戳>；
   - 替换 RGFX.EXE、字体、MAPMAP.GXA、MENU.INI、KEYS.INI；
   - 在 ENGLISH.RTX 上应用差分补丁；
   - 逐个校验安装后文件的哈希；
   - 写入安装记录 Redguard_UI_CN.installed.json。
6. 完成后启动游戏即可。

五、卸载 / 回滚
- 双击 uninstall.bat，或运行：
  powershell -NoProfile -ExecutionPolicy Bypass -File .\uninstall_redguard_ui.ps1 -GameDir "H:\GOG Galaxy\games\Redguard\Redguard"
- 在提示时确认（或加 -Force）。卸载器会先校验备份完整性，再把安装前文件逐个还原并校验，最后移除安装记录。
- 请勿在卸载前删除游戏目录里的 Redguard_UI_CN_backup_* 文件夹。
- 卸载完成后备份文件夹仍会保留；确认无误后可手动删除。
- 如安装过程中出错，安装器会尽量自动回滚；若自动回滚失败，错误信息会指出备份目录。

六、安装器会修改/替换的文件
- RGFX.EXE（界面字符串、双字节字体引擎、字形缓存容量修复）
- ENGLISH.RTX（以差分补丁修改；不是整文件替换）
- system\MAPMAP.GXA（双语地图）
- fonts\REDSEL.FNT（859 字形扩展字体）
- fonts\FONTSEL.FNT
- fonts\FONTNORM.FNT
- fonts\FONTSELS.FNT
- fonts\FONTNORS.FNT
- MENU.INI（中文菜单）
- KEYS.INI（中文按键显示名）
安装器不会修改 SAVEGAME、SYSTEM.INI、起始画面、加载画面和 CREDITS.TXT。

七、字体许可
游戏内的中文点阵字体派生自 Ma Shan Zheng Regular，使用 SIL Open Font License 1.1 许可。
Copyright 2018 The Ma Shan Zheng Project Authors (https://github.com/googlefonts/mashanzheng)
官方字体页面：https://fonts.google.com/specimen/Ma+Shan+Zheng
许可全文见 LICENSE_MaShanZheng_OFL.txt；修改说明见 FONT_NOTICE.txt。

八、验证说明
本补丁在隔离的完整游戏副本中做过实际启动和游戏内验证，包括：
- 主菜单、读取页面、加载城镇存档；
- 进入钟楼（HUD 交互提示）；
- 加载存档后按 F6 打开书本控制页，以及连续多次开关书本；
- 游戏内再次读取存档后打开书本；
- 按 M 打开地图屏，确认中英文地名叠加显示。
- 解决的关键问题：扩展后的 859 字形 REDSEL 会使原游戏固定大小的字形缓存溢出，在“读取存档后打开书本”时崩溃。补丁扩大了该缓存容量并完成重定位，实测所有书本字体可正常加载，重复打开不再崩溃。
- 2026-12-25 术语校对同步修订：统一 里克顿、暗精灵、卡吉特、精灵神器·卷三、红卫人：英雄与历史、无休同盟、伊萨拉归来 等界面译名（发布包文件名沿用 Redguard_UI_CN_v1.0_20261216）。

九、故障排查
- “ENGLISH.RTX 的版本不受本补丁支持”：你的游戏版本/语言与目标版本不一致，或 ENGLISH.RTX 已被其他补丁修改；请先还原原始文件。
- 已安装记录存在：先运行 uninstall.bat，再重新安装。
- 权限错误：关闭游戏，确认游戏目录可写；必要时以管理员身份运行。
- 杀毒软件/SmartScreen 拦截 PowerShell：可改用命令行运行并加 -ExecutionPolicy Bypass；或检查解压后的脚本属性并解除锁定。
- 安装中断：保留备份目录 Redguard_UI_CN_backup_*，可运行 uninstall.bat 或按备份清单手动还原。

十、文件完整性
manifest.json 记录了每个负载文件、RTX 补丁与整包版本；安装器会用它校验。
请勿手动修改 payload 目录内的文件，否则安装器会拒绝安装。
