# Redguard Steam 软件渲染版中文补丁 v1.0.1

《The Elder Scrolls Adventures: Redguard》（上古卷轴冒险：红卫）**Steam 软件渲染版**
的独立简体中文补丁。分支：`steam版`；版本：**1.0.1**；日期：2027-01-02。
（v1.0 首次发布于 2027-01-01；v1.0.1 仅修复安装器/卸载器的 Steam 库自动探测。）

> 本补丁与 Bethesda Softworks / ZeniMax Media 无关，是爱好者制作的非官方补丁。
> 公开仓库不包含游戏本体、完整译文、最终二进制或发布 ZIP；这些文件只存在于作者私有工作区。

## 当前状态

| 项目 | 状态 |
| --- | --- |
| Steam 基线定位与只读校验 | 通过（Steam build 8762689，`RG.EXE` 4,241,144 字节） |
| Steam 专用 `RG.EXE` 移植 | 通过静态断言；108 条补丁记录、69 处字体数组访问、18 处界面字符串 |
| 隔离副本安装/卸载 | 通过；安装退出 0，卸载后 12 个目标哈希全部恢复（含新增的 `SYSTEM.INI` 字幕开关） |
| 安装器负向校验 | 通过；错误 RG.EXE 哈希、错误标题资产均在写入前拒绝 |
| 安装器/卸载器自动探测 | v1.0.1 修复：缺少 D:/E: 等盘符时不再中止；不存在或失效的 Steam 库路径被安全跳过 |
| 实机运行 | 中文标题与书本式中文主菜单已在 Steam 自带 DOSBox 0.73 中显示；中文字幕与游戏内文字仅完成静态验证、尚无画面级证据，详见 [STATUS.md](STATUS.md) |

完整记录与最终哈希见 [STATUS.md](STATUS.md)。技术可行性与地址定位见
[docs/FEASIBILITY.md](docs/FEASIBILITY.md)，构建步骤见 [docs/BUILDING.md](docs/BUILDING.md)。

## 为什么需要独立 Steam 版

- Steam 用自带 DOSBox 0.73 启动 `Redguard\RG.EXE`（4,241,144 字节），GOG 用 Glide 版
  `RGFX.EXE`（1,899,256 字节）。两者的地址、对象布局和渲染路径不同，不能改名套用。
- Steam 的四个界面字体原始只有 208 个槽位；本补丁以 Steam 原始字体为底重建为 224 槽位。
- GOG v1.1 最终标题使用全新的 255 色调色板，在 Steam 软件渲染下显示为黑屏；本补丁用
  **Steam 原始 `STARTUP2.GXA` 的 BPAL** 重建中文标题，已修复。
- Steam 不包含 GOG 的固定大小字形缓存管理器，因此不套用 GOG 的缓存扩容补丁；这一点在
  [docs/FEASIBILITY.md](docs/FEASIBILITY.md) 中有代码级证据。
- `KEYS.INI` 保留 Steam 自己的按键绑定，仅合入中文显示名。
- Steam 原版 `SYSTEM.INI` 默认 `dialog_print_text=0`（字幕关闭）；安装负载只把该键改为 1，
  其余字节不变，保证安装后字幕默认可见。

## 资源与哈希（v1.0.1 私有构建；负载资产与 v1.0 相同）

| 产物 | 大小（字节） | SHA-256 |
| --- | ---: | --- |
| 补丁后 `RG.EXE` | 4,241,144 | `9a59665d9fe8e1d8144a279e185a87ee553fd3b489026dec5932eecadf6b60e1` |
| `KEYS.INI`（Steam 绑定 + 中文名） | 2,740 | `f7ab2be30fd3d5039b8de76391b7d867f5f7f40ed4a26b6e69eceecdc0ea822c` |
| `SYSTEM.INI`（仅启用默认字幕） | 5,230 | `d4b6ea79413eb24ff0e9f0d092117dd41c7c1a232067064afeb7ca02b5a2600a` |
| `MENU.INI`（最终汉化菜单） | 43,037 | `fb631d689b88eb72fbf66d34ce9364d05033e4fbcdbf344f2a4c7fe128945d32` |
| `STARTUP2.GXA`（Steam 原调色板中文标题） | 308,048 | `bd5947aa4f1821f5adef5b727536fa5d7de483e3be9cdaca6a33b7db3a18b267` |
| `MAPMAP.GXA`（最终中文地图） | 308,048 | `1758bf3e0a3810d71fa63c89da6472aedd8e2bc28cb221cbb9728f06f8bb910c` |
| `fonts\REDSEL.FNT`（2547 字形） | 1,071,155 | `c7c4f0938beb72709348baa7e1c7f44b0ff63c1502dfc3659201765fd66e9f3a` |
| `fonts\FONTSEL.FNT` | 75,525 | `2604e51d394c3dd0f8207b9b31a113a73c16b354bd8d35462348ed590f4b3d14` |
| `fonts\FONTNORM.FNT` | 66,176 | `0ab3727d94076490d13d09a3da88c7fbac63177dc9260ba096d8eac51f01bbeb` |
| `fonts\FONTSELS.FNT` | 35,539 | `620d3fc14600a74c2a11bdd20e9056de52895078f91861c0b87d7dee2793a9c0` |
| `fonts\FONTNORS.FNT` | 23,001 | `e5dac3a1273ec04195b3f63c2993dd76ba93515ad9d6d4a4ed40c4bdb6301ffc` |
| `ENGLISH.RTX.rtxp`（RTX 差分） | 99,230,118 | `e031bd7b132887e11d9160b00866ce13342102affd21fec49be0afb90d74aec2` |

RTX 目标（应用差分后）为 `ENGLISH.RTX` 283,697,346 字节，SHA-256
`25d53e6eba413af14c98b8120bcf5c2a2e0ae676e3f4ff4d48431c2b79b6c6d9`。

## 仓库目录

| 路径 | 内容 |
| --- | --- |
| `tools/patch_rg_steam.py` | 直接作用于 Steam 原版 `RG.EXE` 的移植补丁器（只接受已知 SHA-256） |
| `tools/extract_ui_targets_steam.py` | 从 GOG v1.0 与原版的差分提取 Steam 界面串槽位（不内嵌译文） |
| `tools/build_steam_assets.py` | 生成 RG.EXE、Steam 字体、KEYS、原调色板中文标题并校验全部负载 |
| `tools/build_release_steam.py` | 组装私有发布目录、manifest、SHA256SUMS 与 ZIP |
| `release_src/` | Steam 专用 PowerShell 安装器/卸载器、说明与字体声明 |
| `docs/` | 可行性、构建与验证文档 |

## 公开仓库不包含

- 完整译文、字幕表、`ui_targets_steam.json` 或含译文的中间文件；
- 原版游戏文件、补丁后的 `RG.EXE`、重建字库、GXA、最终 RTX/RTXP 与发布 ZIP；
- 真实 Steam / GOG 安装目录或任何真实存档。

如需使用发布包，请使用作者私有工作区生成的 `Redguard_CN_Steam_v1.0.1_20270102.zip`；
完整包也不会随本分支上传 GitHub。

## 许可

代码沿用仓库根目录的 [LICENSE](../LICENSE)。游戏内中文字体派生自 Ma Shan Zheng Regular，
使用 SIL Open Font License 1.1，见发布包内 `LICENSE_MaShanZheng_OFL.txt` 与 `FONT_NOTICE.txt`。
