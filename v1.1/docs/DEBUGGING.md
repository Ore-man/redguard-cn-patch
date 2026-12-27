# 影片字幕：动态调试记录与未决问题

最后更新：2026-12-28。本章记录已完成的调试与实测数据；字幕根因尚未定位。

## 1. 现象与静态线索

- 英文原字幕正常；v1.1 完整中文字幕（320 行）不显示；单字“亲”（glyph id 306，
  3 字节 `01 12 18`）在旧 final 上会花屏/卡死，在字体布局候选上不花屏但仍不可见。
- 字幕绘制主体为 `FUN_000b53b5`。它通过 `FUN_000c0ab1` 把当前字体对象设为
  `[0x1a2de1]`（从 `REDSEL.FNT` 字体对象克隆出来的对象），并保存到当前字体全局
  `DAT_002006a4`。
- 绘制路径为 `FUN_000bfdb7` → `FUN_000c08de`（量宽）/ `FUN_000bff0f`（绘制）。
  `FUN_000bff0f` 内按字节遍历文本；`PTR_DAT_001a6fd6` 是文本指针，**不是**字体对象。
  原先静态分析中容易把它误认为字体指针。
- 当前字体对象 `DAT_002006a4` 的字段（地址相对对象基址）：
  - `+0x50`：每字形 2 字节字形可用性/属性表；
  - `+0x24E`：每字形宽度表；
  - 修正后的位图指针表偏移为 `+0x63CE`（v1.1 `N=2547`，见
    [FONT_LAYOUT_FIX.md](FONT_LAYOUT_FIX.md)）。
- 0xC0112 是进入旧字形解码函数 `FUN_000c0112` 的入口；v1.1 把它改成
  `jmp 0x13DF00`，跳到新增的 3 字节解码器。`FUN_000bff0f` 的 0xC0047 等调用点会经过
  这个入口。
- v1.1 的 3 字节编码与 `REDSEL.FNT` 已在普通界面/物品名上工作（“岛屿地图”等可正常
  显示），因此问题不是“所有中文都无法解码”。

### 计划检查的 8 个代码/运行时地址

以下地址来自前期静态分析，计划用来核对解码结果、字形 id 和绘制参数。**本轮尚未用
代码执行断点取得这些位置的寄存器/内存数据**，不能把它们当成已验证的目标。

| 编号 | 地址 |
| --- | --- |
| A | `0xC0047` |
| B | `0xC004C` |
| C | `0xC005B` |
| D | `0xC0066` |
| E | `0xC00AB` |
| F | `0xBDE12` |
| G | `0xBDE40` |
| H | `0xBDE6C` |

## 2. 调试器环境与方法（已打通）

- 调试器：`dosbox_debug.exe`（DOSBox SVN-Daum），5,696,512 字节，PE32 x86-32
  `WINDOWS_CUI`，`FileVersion 0.74.0.0`，
  SHA-256 `5032067e47432b19923ac993ba037228c08392e5b59526f2d74f5c490653a7d4`。
- 窗口：游戏窗口是 `SDL_app`（标题含 RGFX），调试器控制台是 `ConsoleWindowClass`
  （“DOSBox Debugger”），二者属于同一 `dosbox_debug` 进程。
- 暂停：聚焦游戏窗口后发送真实的 **Alt+Pause**；成功后进程 Responding=False，CPU
  时间停止增长。随后 Alt+Tab 可切到调试器控制台，用
  `ReadConsoleOutputCharacterW` 读回控制台屏幕缓冲。
- 命令注入：SendKeys / `keybd_event` 不能可靠送入调试器命令解析器。可用路径是：
  1. helper 进程 `FreeConsole()`；
  2. `AttachConsole(dosbox_debug pid)`；
  3. `CreateFileW("CONIN$")` / `CreateFileW("CONOUT$")` 取得控制台句柄；
  4. 用 `WriteConsoleInputW` 注入 `INPUT_RECORD` 的 keydown/keyup 记录。

  注意：Attach 之后 `GetStdHandle` 不一定指向目标控制台，helper 的输出也会污染目标
  控制台；必须用 `CONIN$`/`CONOUT$` 并避免向目标控制台写输出。
- 结果验证：不是只看命令出现在输入行，而是读回 Output 面板，确认 `HELP` 打印了命令
  帮助、`BPLIST` 打印了 `Breakpoint list:`。这说明命令确实进入了调试器解析流程。

## 3. 已取得的调试器数据

### 3.1 命令执行探针

- `HELP`：Output 面板出现了 `SV/LV/MEMDUMP/MEMDUMPBIN/SELINFO/INTVEC/INTHAND/CPU/
  GDT/LDT/IDT/PAGING/EXTEND/TIMERIRQ/HELP` 等命令帮助（受 Output 面板仅保留末尾约
  15 行限制，顶部内容未能在运行时读回）。
- `BPLIST`：返回空的 `Breakpoint list:`。
- 直接检查 `dosbox_debug.exe` 的只读字符串，可看到 `BPM`、`BPPM`、`BPLM` 的完整帮助
  以及 `DEBUG: Set ... memory breakpoint ...` 成功消息；随后 `BPLM` 在运行时成功建立，
  说明这个构建包含 Heavy Debug 的内存断点功能。但 `BPPM` 未做过运行验证。

### 3.2 CPU 与寄存器

同一轮暂停中注入 `CPU` 等命令后得到：

```text
CR0=00000011   CR2=00000000   CR3=00000000   CPL=0   EFLAGS=00000246
GDT base=00130010 limit=00003FFF
IDT base=00001B00 limit=000007FF

CS=0080   EIP=0000323E   SS=0098   DS=0098   ES=0168 (寄存器面板)
```

`CR0=0x11` 表示保护模式已开启（PE=1）、分页未开启（PG=0）；CPL=0。

### 3.3 SELINFO 结果与异常

```text
SELINFO CS:
  CS: b:00000000 type:1A ...
      l:FFFFFFFF dpl : 0 ...

SELINFO 0080:
  base=00168370  limit=0000B94F  type=1A  dpl=0
```

寄存器面板显示 `CS=0080`，但两条 `SELINFO` 返回的基址/限长不同。该不一致尚未解释：
可能涉及实际 EXE 与公开源码的差异、两次读取的状态，或控制台读回数据的问题。
因此：

- **目前不要据此直接使用 `BPPM 0080:...`；**
- 计划在同一个暂停状态中重新执行 `SELINFO CS`、`SELINFO 0080`、`SELINFO 80`
  并各读一次屏幕缓冲；其中 `SELINFO 80` 与同暂停复测尚未完成。

### 3.4 `BPLM 000C0047` 单地址测试

按“先只测 A 地址”的要求，注入以下命令并在每次之后读取控制台屏幕：

```text
BPDEL *
BPLM 000C0047
BPLIST
```

控制台实际返回：

```text
DEBUG: Breakpoints deleted.
DEBUG: Set linear memory breakpoint at 000C0047
Breakpoint list:
-------------------------------------------------------------------------
00. BPLM 000C0047 (00)
```

要点：

- **BPLM 建立成功**，初始比较值为 `00`。
- 发送真正的 F5 时，`WriteConsoleInputW` 只填 `wVirtualKeyCode=0x74` 不够，还必须填
  `wVirtualScanCode = MapVirtualKey(0x74, 0)`。补齐后 `WriteConsoleInputW` 返回 True、
  `written=2`，程序恢复运行。
- **第一次 F5 后立即命中**：

  ```text
  DEBUG: Memory breakpoint : 0000:C0047 - 00 -> 34
  ```

  这是创建断点后的首次采样：比较值原为 `00`，调试器读取目标字节得到 `0x34`，于是报告
  `00 -> 34` 并暂停。按约定，**这次不能算已证明的写入**。
- **第二次 F5 后**，进程显示 `(Running)`，CPU 时间继续增长。随后用真实按键尝试走
  “主菜单 → Movies → 序章 → Esc” 的字幕路径；进程保持运行，没有再次暂停，也没有新的
  `Memory breakpoint` 消息。测试时未能另行确认此时画面是否确实进入字幕段，但无论
  如何，本次没有出现第二次内存变化命中。
- 因此“目标字节确实变化时再次暂停”这一条在 `0xC0047` 上**没有达成**。`0xC0047`
  是 `FUN_000bff0f` 内的代码字节，只读执行不会改变其内容；`BPLM` 监视的是内存内容
  变化，不是代码执行。这个结果符合该解释，也说明 `BPLM` 不适合作为该地址的执行探针。
- 期间另有一次早期 `BP 0080:C0047` 尝试，但未能在 `BPLIST` 中确认断点建立，之后进程
  进入 Running 状态且原因未确认，因此不计为成功，不据此下结论。

## 4. 未决问题与下一步

1. **地址类型/执行断点**：先解决 3.3 的 SELINFO 异常，确认代码执行断点的正确地址形式
   后再使用 `BP` 监视 `0xC0047` 等代码地址；不要用 `BPLM` 监视执行。
2. **取运行时字形状态**：在字幕绘制路径取得 `FUN_000c0112` 返回的 glyph id、当前字体
   对象指针与 `+0x50`/`+0x24E`/`+0x63CE` 表中对应项的值，尤其是单字测试的 id 306
   以及禁用字形 id 2546。
3. **解释“界面中文正常、字幕中文不可见”**：检查字幕路径是否用了另一份字体对象/克隆、
   是否字符指针循环在 3 字节编码下提前结束，或绘制参数/坐标被跳过。目前这些都只是
   待验证假设，尚无数据支持某一种为最终原因。
4. **修复后回归**：重新生成 RGFX/字体/MENU，至少验证英文原字幕、单字“亲”、完整 320 行
   中文、普通界面中文与地图/标题；通过前不得把候选或历史包标为最终版。

调试器命令输入与屏幕读回工具、测试进程截图、原始屏幕缓冲转储保存在作者工作区，
不在本分支中。
