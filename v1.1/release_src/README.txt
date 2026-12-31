Redguard 中文汉化补丁 v1.1.1（GOG Glide 版，2027-01-01）
==================================================

一、简介
把《The Elder Scrolls Adventures: Redguard》（上古卷轴冒险：红卫）GOG Glide 版汉化为简体中文。
v1.1 在 v1.0 界面汉化基础上，加入全量官方 ENGLISH.RTX 可显示文本、320 行影片字幕、
中文标题画面与完整中文地图。
v1.1.1 是安装器加固修订：沿用 v1.1 的汉化内容，安装前新增对原始 RGFX.EXE 的大小和
SHA-256 校验，明确拒绝未知版本及 Steam 软件渲染版。旧 v1.1 包没有这项保护，请勿使用。

本补丁不包含完整游戏，也不包含完整的 ENGLISH.RTX；安装器会在你机器上的原始
ENGLISH.RTX 上应用差分补丁。

二、汉化范围
- 主菜单、存档/读取/设置/控制等菜单与书页、按键显示名、存档相关对话框。
- 游戏内 HUD 交互提示、HUD 状态提示、物品名称、物品描述。
- ENGLISH.RTX 中全部 4,831 条可显示文本：4,435 条对话/旁白/提示等正文，以及
  396 条界面文本。35 条声效/声音标签保留原文。
- 影片字幕：5 部影片共 320 行字幕。
- 标题画面 system\STARTUP2.GXA 与地图 system\MAPMAP.GXA 使用用户提供的
  完整中文图片重制；v1.0 中保留英文地图文字的双语方案由完整中文地图替代。
- 统一使用最终术语：赛瑞斯、阿'托尔亲王、亲王、王权派亲王、斯特罗斯·姆'凯、
  圣洛阿·姆'凯（Stros M'Kai 的尤库达语别称）等。

不纳入 v1.1：
- 游戏内嵌在 TEXBSI 等贴图中的书籍/书信正文；已转录的 13 篇文字未写入贴图。
- 9 个加载画面 GXA、CREDITS.TXT；LOGBOOK.TXT 运行时记录不改。
- SAVEGAME 与 SYSTEM.INI 不修改。

三、系统要求
- Windows，自带 Windows PowerShell 5.1 或更新版本。
- 英文 GOG Glide 版 Redguard。游戏目录中应有 RGFX.EXE、ENGLISH.RTX、fonts、
  system\MAPMAP.GXA、system\STARTUP2.GXA、MENU.INI、KEYS.INI。
- 原始 RGFX.EXE 必须是下列已知的英文 GOG Glide 原版文件：
  SHA-256 = 5cae667f7b780f1f3b32af0ac2c59c26d526091c7dab1f089ef3e4a0ee7c07d2
  大小 = 1,899,256 字节
  安装器会在创建备份或写入任何文件之前校验 RGFX.EXE 的大小和哈希；不符会停止。
- 不支持 Steam 软件渲染版。Steam 版使用约 4.24 MB 的 RG.EXE，与 GOG Glide 版的
  RGFX.EXE 不是同一个可执行文件；即使两者使用相同哈希的 ENGLISH.RTX，也不能互换。
  请不要将 RG.EXE 改名或复制为 RGFX.EXE，安装器会拒绝该文件。
- 安装前请关闭游戏。
- 本补丁的 RTX 差分要求 ENGLISH.RTX 为原始未修改版本：
  SHA-256 = af94a5a70ef5965a7e5d949a767a13c70943b95df1a314baa181c9cc6f35a56c
  若哈希不符，安装器会停止，不覆盖任何文件。
- 若已安装 v1.0 或旧版 v1.1，请先运行对应版本的 uninstall.bat 还原英文版，再安装此版本。
  本版本不支持直接覆盖安装旧版补丁。
- 安装时会创建约 190 MB 的回滚备份；另需约 284 MB 用于修改后的 ENGLISH.RTX。
  请确保游戏目录所在磁盘有足够空间。
- 若游戏目录在 Program Files 等受保护位置，请以管理员身份运行安装器。
- 安装时会用补丁自带的 MENU.INI / KEYS.INI 替换当前菜单和按键配置；如已有自定义设置
  或按键绑定，请先自行备份，安装后需手动合并。

四、安装
1. 将本补丁包完整解压到任意目录（不要只复制其中几个文件）。
2. 关闭 Redguard。
3. 双击 install.bat。
   安装器会自动查找游戏目录；若找不到或找到多个，会提示你输入/选择包含 RGFX.EXE 的游戏文件夹。
4. 也可在 PowerShell 中运行（路径按实际修改）：
   powershell -NoProfile -ExecutionPolicy Bypass -File .\install_redguard_ui.ps1 -GameDir "H:\GOG Galaxy\games\Redguard\Redguard"
   如只想跳过确认提示，可加 -Force。
5. 安装器会先校验安装包、原始 RGFX.EXE 和游戏文件，全部通过后才写入：
   - 在游戏目录创建备份文件夹 Redguard_UI_CN_backup_<时间戳>；
   - 替换 RGFX.EXE、字体、STARTUP2.GXA、MAPMAP.GXA、MENU.INI、KEYS.INI；
   - 在 ENGLISH.RTX 上应用差分补丁；
   - 逐个校验安装后文件的哈希；
   - 写入安装记录 Redguard_UI_CN.installed.json。
   （安装记录与备份文件夹前缀沿用 v1.0 命名。）
6. 完成后启动游戏即可。

五、卸载 / 回滚
- 双击 uninstall.bat，或运行：
  powershell -NoProfile -ExecutionPolicy Bypass -File .\uninstall_redguard_ui.ps1 -GameDir "H:\GOG Galaxy\games\Redguard\Redguard"
- 在提示时确认（或加 -Force）。卸载器会先校验备份完整性，再把安装前文件逐个还原并校验，最后移除安装记录。
- 请勿在卸载前删除游戏目录里的 Redguard_UI_CN_backup_* 文件夹。
- 卸载完成后备份文件夹仍会保留；确认无误后可手动删除。
- 如安装过程中出错，安装器会尽量自动回滚；若自动回滚失败，错误信息会指出备份目录。

六、安装器会修改/替换的文件
- RGFX.EXE（全文本 DBCS 解码器、2547 字形支持、8192 项字形缓存修复）
- ENGLISH.RTX（以差分补丁修改；不是整文件替换）
- system\STARTUP2.GXA（中文标题画面）
- system\MAPMAP.GXA（完整中文地图）
- fonts\REDSEL.FNT（2547 字形扩展字体）
- fonts\FONTSEL.FNT
- fonts\FONTNORM.FNT
- fonts\FONTSELS.FNT
- fonts\FONTNORS.FNT
- MENU.INI（中文菜单与 320 行中文字幕）
- KEYS.INI（中文按键显示名）
安装器不会修改 SAVEGAME、SYSTEM.INI、其他加载画面和 CREDITS.TXT。

七、字体许可
游戏内的中文点阵字体派生自 Ma Shan Zheng Regular，使用 SIL Open Font License 1.1 许可。
Copyright 2018 The Ma Shan Zheng Project Authors (https://github.com/googlefonts/mashanzheng)
官方字体页面：https://fonts.google.com/specimen/Ma+Shan+Zheng
许可全文见 LICENSE_MaShanZheng_OFL.txt；修改说明见 FONT_NOTICE.txt。

八、验证说明
- 在隔离游戏副本中验证了 v1.1 中文标题画面、完整中文地图、主菜单/书本菜单、
  物品界面中文显示及全量文本字体加载。
- 在隔离游戏副本中验证了英文原字幕回归、单字“亲”（字形 id 306）、完整 320 行
  中文字幕，以及最长的三行中文长句；字幕按预期显示且不越出画面。
- 相对于 v1.0，v1.1 REDSEL 的字形数由 859 增至 2547；字形缓存容量由 0x1400 增至
  0x2000，并把 OpenFont 的约 35 KB 临时结构移至 BSS，避免大字体撑破游戏栈。
- 修正了字体对象后续数组的位移计算（旧构建累计偏移 10 字节，现按每字形 14 字节
  紧密布局），并修正了 MENU.INI 读取时过滤三字节字幕控制字节的问题。
- 影片字幕使用游戏中文字体；中文长句已按游戏字幕换行函数插入断行空格，避免整句居中
  溢出屏幕。
- 地图保留原版 BPAL 调色板，并只使用原地图实际使用的 62 个安全索引，避免地图屏幕
  动态调色区导致噪点。
- 保留原始 RTX 音频负载；差分补丁重建后的 ENGLISH.RTX 与最终文件哈希一致。

九、故障排查
- “RGFX.EXE 的版本不受本补丁支持”：目标目录不是已知的英文 GOG Glide 原版，或
  RGFX.EXE 已被其他程序修改。Steam 软件渲染版使用 RG.EXE，不受支持；把 RG.EXE
  改名或复制为 RGFX.EXE 也无法安装。安装器此时不会创建备份、不会覆盖任何文件。
- “找不到 GOG Glide 版 RGFX.EXE”：请确认选择的是包含原始 RGFX.EXE 的 GOG Glide
  游戏目录；如果目录里只有 RG.EXE，那是 Steam 软件渲染版，不受本补丁支持。
- “ENGLISH.RTX 的版本不受本补丁支持”：你的游戏版本/语言与目标版本不一致，或
  ENGLISH.RTX 已被其他补丁修改；请先还原原始文件。
- 已安装记录存在：先运行对应版本的 uninstall.bat，再重新安装。
- 权限错误：关闭游戏，确认游戏目录可写；必要时以管理员身份运行。
- 杀毒软件/SmartScreen 拦截 PowerShell：可改用命令行运行并加 -ExecutionPolicy Bypass；
  或检查解压后的脚本属性并解除锁定。
- 安装中断：保留备份目录 Redguard_UI_CN_backup_*，可运行 uninstall.bat 或按备份清单手动还原。

十、文件完整性
manifest.json 记录了每个负载文件、RTX 补丁与整包版本；安装器会用它校验。
请勿手动修改 payload 目录内的文件，否则安装器会拒绝安装。
