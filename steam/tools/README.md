# Steam 工具说明

| 脚本 | 作用 |
| --- | --- |
| `patch_rg_steam.py` | 校验 Steam 原版 `RG.EXE` 的 SHA-256，写入 2/3 字节解码器、OpenFont 大字库与栈外临时区、69 处字体数组访问、4 处内联解码/绘制和 3 处 INI 过滤桩；可选应用私有界面字符串目标表 |
| `extract_ui_targets_steam.py` | 输入 GOG 原版 `RGFX.EXE`、GOG v1.0 `payload/RGFX.EXE` 与 Steam 原版 `RG.EXE`，生成私有 `ui_targets_steam.json`（18 个槽位、251 字节） |
| `build_steam_assets.py` | 生成并校验完整负载；四个 Steam 界面字体由 Steam 原始 FNT 重建，标题由中文源图量化到 Steam 原始 BPAL，KEYS 仅替换中文标签 |
| `build_release_steam.py` | 组装最终 ZIP、manifest 和 SHA256SUMS |

所有脚本只读公开仓库源码，写入由参数显式指定。公开仓库不存放生成物或译文。
构建步骤见 [../docs/BUILDING.md](../docs/BUILDING.md)。
