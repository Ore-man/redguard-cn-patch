# Steam 软件渲染版中文补丁可行性验证

验证日期：2027-01-01。分支：`steam版`。目标版本：**v1.0**（当前发布 v1.0.1；仅修复安装器自动探测，未改动游戏负载）。
结论：**可行，但必须做 Steam 专用移植，不能把 GOG 的 `RGFX.EXE`、地址或界面资产改名套用。**

## 1. 基线核对

真实 Steam 目录仅做只读检查；所有写入测试都在 `N:\RG_Steam_Work` 的隔离副本中完成。

| 文件 | 大小 | SHA-256 | 与 GOG 原版 |
| --- | ---: | --- | --- |
| `Redguard\RG.EXE` | 4,241,144 | `43450fb0fa82091fe4e4e9ad73e16fc35586c1091a25f11cec07d18078255097` | 不同；Steam 软件渲染版，GOG 为 `RGFX.EXE` 1,899,256 字节 |
| `ENGLISH.RTX` | 184,687,877 | `af94a5a70ef5965a7e5d949a767a13c70943b95df1a314baa181c9cc6f35a56c` | **相同** |
| `MENU.INI` | 42,023 | `f44d2d267e0edd37e6be299f92fee15542b8d3d978a71c7e9ffc3368f0b16c0a` | 不同 |
| `KEYS.INI` | 3,034 | `a3cf874dc74345fe387d28d96880453f6ed2f3c323f24c85bc48bd28bce9ed51` | 不同 |
| `fonts\FONTSEL.FNT` | 36,020 | `e6ebf92f34283342aced485fdf0da835a9d3ae270559de400ebad6d2cbecc4f8` | 不同 |
| `fonts\FONTNORM.FNT` | 33,509 | `d7bb58a8d1cf3da4d307b516c5e51d6e9f3762981be8c42875b33eae0d6ae54a` | 不同 |
| `fonts\FONTSELS.FNT` | 13,632 | `302d53c84380d3d20cf2f823d27b057c3aed39097c1e5649e57ce702379b4289` | 不同 |
| `fonts\FONTNORS.FNT` | 11,346 | `67dc704d64e5aac5a7f1d15ef1d5025ea3794b72df8194778faa87f400be29d9` | 不同 |
| `fonts\REDSEL.FNT` | 34,108 | `c68b5bb5d88ac8df7ae0a861aa9ad1d1651a932370cab487ae6fdd4ef8e1ccbb` | **相同** |
| `system\STARTUP2.GXA` | 308,048 | `6835d526521bafe119d32beaae0732e53e22e0fea43389c242358550ce1a3518` | **相同** |
| `system\MAPMAP.GXA` | 308,048 | `9841086f776cb28e7a689ab5e631be5a49c1a326b12d45cb78b94ad77d876bce` | **相同** |

真实 Steam 的 `SAVEGAME` 目录有 `SAVEGAME.001`、`temp.txt`；复制基线时排除整个 `SAVEGAME`，
未读取或修改真实存档。英文基线在 Steam 自带 DOSBox 0.73 窗口化启动成功。

## 2. 可移植的函数级证据

GOG `RGFX.EXE` 与 Steam `RG.EXE` 都是 LE 可执行文件，e_lfanew 均为 `0x3178`，但对象布局不同：
GOG 有 7 个对象，Steam 只有 4 个；Steam 代码对象为 `0x10000..0x115a3c`，数据对象为
`0x120000..0x36d3d0`，字符串在 `0x370000..0x4b3380`，末尾 BSS 对象在 `0x4c0000`
（`0xedc` 字节）。不能硬编码 GOG 地址。

通过逐字节/逐指令比对，找到以下关键对应关系（均为 Steam VA）：

| 部件 | GOG VA | Steam VA | 验证 |
| --- | --- | --- | --- |
| `OpenFont` | `0x2822a` | `0xa731b` | 指令序列同构；Steam 栈帧为 `0xe74`（GOG `0xe78`），临时字体对象偏移相应调整 |
| 共享字符解码函数 | `0xc0112` | `0x187f8` | 原函数完整对应，5 字节入口可直接改为跳转 |
| MENU 规范化/行读取 | `0x43ffc` / `0x44556` | `0x853eb` / `0x85945` | 地址差 `0x413ef`，`0x441bd→0x855ac` 等模式一致 |
| 89d19 文本函数 | `0x89d19` | `0x3423f` | 3 处字体数组访问和 1 处内联解码对应 |
| 8a1a8 文本函数 | `0x8a1a8` | `0x346c4` | 3 处字体数组访问、1 处内联解码对应 |
| 9ad6e 文本函数 | `0x9ad6e` | `0x42edd` | 3 处字体数组访问、1 处内联解码对应 |
| af007 文本函数 | `0xaf007` | `0x76e98` | Steam 版本被扩展，数组访问从 3 处增至 18 处 |
| af17a 文本函数 | `0xaf17a` | `0x77185` | 3 处字体数组访问 |
| bfbbf/bff0f/c0177 | GOG 同名函数 | `0x182af` / `0x185ff` / `0x1885d` | 各 3 处数组访问 + 1 处内联绘制 |
| c08de | `0xc08de` | `0x18fbf` | 2 处数组访问 |
| bde12 软件字形绘制入口 | `0xbde12` | `0x34483b` / `0x3450ba` | Steam 将共享绘制体拆成多个可调用入口 |

Steam 的 `OpenFont` 调用者不是 GOG 的“模板克隆”路径，而是 `0x6610e`/`0x66515` 直接多次调用
`OpenFont`；Steam 代码中不存在第二组 `0xe50` 立即数（仅 `OpenFont` 自身 3 处）。因此
GOG 的 8 处启动克隆 + 4 处字体克隆修补在 Steam 上不适用，也不应硬造不存在的站点。

Steam 也没有 GOG 的 `0xd48` 项、`0x7c` 字节步进固定字形缓存管理器：在 Steam 代码中
不存在 `0xd48` 容量比较、`imul ..., 0x7c` 缓存索引或缓存管理器函数对应体。Steam 使用
共享软件字形绘制函数，无需也不应套用 GOG 的缓存迁移修补。已记录为平台差异。

## 3. 必须重写的实现

### 3.1 解码器与字体数组

- 共享解码器 172 字节移到 Steam 代码对象 1 的页尾零填充区 `0x115a80`；对象 1 `vsize`
  从 `0x105a3c` 扩到 `0x106000`，与 `npages=262` 相符。
- 紧随解码器的 84 字节 INI 控制字节桩放在 `0x115b2c..0x115b7f`，重定向目标改为 Steam 地址。
- 3 处内联解码块首条 `mov eax,[global]` 带有 LE 重定位记录。补丁保留这 5 个字节不被覆盖，
  只改写后面的 21 字节为 `mov eax,[ebp-x]; call decoder; mov [ebp-y],eax` 加 NOP。
  这避免了加载器把重定位值写入新指令而破坏代码。
- Steam 实际存在的字体数组访问共 **69 处**（不是 GOG 的 64 处），分布在 15 个区间：
  `0x182af(3), 0x185ff(3), 0x1885d(3), 0x18fbf(2), 0x190d1(2), 0x3423f(3), 0x346c4(3),
  0x42edd(3), 0x55e59(2), 0x56021(2), 0x76e98(18), 0x77185(3), 0x84982(1), 0xa731b(19), 0xa7935(2)`。
  Steam 额外出现的 `0x55e59`/`0x56021` 文本入口和 `0x190d1` 辅助函数调用共享解码器，
  属于 Steam 文本路径；`0x23860`、`0x44899/0x44a62/0x44b8f`、`0xcd45d` 等仅因结构位移
  巧合命中，不属于字体对象，未修改。
- 偏移映射（N=2547，`delta=2*(2547-256)=0x11e6`）：
  `0x24e→0x1434, 0x250→0x1436, 0x44e→0x281a, 0x450→0x281c, 0x64e→0x3c00,
  0x650→0x3c02, 0x84e→0x4fe6, 0x850→0x4fe8, 0xa50→0x63ce`。
- OpenFont 中将 3 处 `0xe50` 字号改为 `0x8b9a`，2 处 `0x100` 字形数限制改为 `0x9f3`。

### 3.2 界面资源

- 四个 Steam 界面字体原始仅 208 个槽位；中文 legacy 映射使用 224 个槽位
  （`character_start=32`）。以 Steam 原字体为底、保留原字形、追加空白槽位至 224，
  再用 `legacy_ids`（122 个常用字）光栅化重建。重建后四个文件的 SHA-256 与 GOG v1.1
  最终字体相同，说明 Steam 未替换的 ASCII/符号字形与 GOG 原字体一致。
- `KEYS.INI` 不直接复制 GOG 文件：Steam 的按键码（方向键、快捷键等）和末尾结构不同。
  只从 GOG v1.0 中文键文件中按 `key[n]` / `waiting_message` 索引提取 141 个显示名，
  保留 Steam 原版所有绑定值、换行和结尾。
- `MENU.INI`：对 GOG v1.1 最终菜单与 Steam 原菜单逐行比较，去掉 65 个 `text[]` 和
  320 个 `movie*_text[]` 后，其余 **512 行完全一致**。汉化后的标签使用同一 `legacy_ids`
  编码，且字幕使用 v1.1 三字节编码，因此最终菜单与 Steam 原版结构兼容；仍经过安装前
  的 Steam 原 `MENU.INI` 哈希校验。
- `REDSEL.FNT`、`MAPMAP.GXA`、`ENGLISH.RTX` 的 Steam 原始文件哈希与 GOG 原版相同，
  复用已验证的 GOG v1.1 最终资产/RTX 差分。

### 3.3 Steam 标题调色板问题（运行时发现并解决）

直接复用 GOG v1.1 最终 `STARTUP2.GXA` 时，Steam 自带 DOSBox 0.73 实机表现为**黑屏**；
换回原始 `STARTUP2.GXA` 后，同一份修补后的 `RG.EXE` 能显示原版标题，说明二进制可执行文件
可正常启动，问题是 GXA/调色板平台差异。进一步分析：

- 原版标题 GXA 使用索引 `0..255`；GOG v1.1 标题改用了全新 255 色调色板（索引 `1..255`）；
- Steam 的软件标题呈现依赖原版调色板/索引环境，GOG 的新调色板不能直接复用；
- Steam 版因此以**原始 Steam `STARTUP2.GXA` 的 BPAL 字节原样保留**，把 `_title4CN.png`
  量化映射到原调色板，保持 640×480、容器结构、压缩方式与大小 308,048 字节不变。
  生成文件 SHA-256：`bd5947aa4f1821f5adef5b727536fa5d7de483e3be9cdaca6a33b7db3a18b267`。
- 在隔离副本中确认中文标题“红卫传”正常显示。最终 Steam 标题不是 GOG 的
  `c5f2509a…`；脚本会校验新的哈希。

## 4. 界面字符串

GOG v1.0 对 `RGFX.EXE` 数据段的 21 组界面字符串做了 v1.0 编码。直接用 GOG 原版/v1.0
payload 的差分抽取到 18 个 Steam 槽位（共 251 字节替换内容），全部为等长槽位；
其中 `DELETE GAME?`、`<NEW SAVE GAME>` 在 GOG 中已是 legacy 编码，而 Steam 用英文，
抽取器使用 GOG v1.0 的最终编码字节并补零；`Game Saved.` 保留 Steam 自己的两字节控制前缀。
产物为私有 `ui_targets_steam.json`，不进入公开仓库。

## 5. 结论

Steam 版在函数级、资源级和安装器级均可行。`steam版` 分支实现了：
`patch_rg_steam.py`（Steam 专用）、`build_steam_assets.py`（字体/菜单/标题/KEYS）、
`extract_ui_targets_steam.py`（由 GOG v1.0 差分导出界面串）和独立 Steam 安装器/卸载器。
真实 Steam/GOG 目录、真实存档未改动。
