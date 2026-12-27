---
name: wavex-dm32-2bpp-zh
description: WaveX DM-32 固件深度汉化：把英文字符串批量翻成中文，把 4bpp 点阵字库压到 2bpp，生成真实像素预览页和按键可操作的单文件真机模拟器，并在 901,120 B 应用区限制下完成编译、体积核算与刷机页同步。触发词："WaveX DM-32 汉化"、"DM-32 子菜单中文"、"2bpp 字库"、"字库压缩"、"真机模拟器"、"菜单预览"、"继续翻译未译串"、"刷机包 sha 同步"。
agent_created: true
---

# WaveX DM-32 · 2bpp 深度汉化与预览

## 适用场景

- 工程：`dm32-wavex-zh/`，WaveX DM-32 1.7，C-SKY CK803S，应用区上限 `0xDC000 = 901,120 B`。
- 任务：子菜单继续汉化、4bpp→2bpp 压缩、看真实渲染预览、做可交互真机 Demo、刷机页/压缩包同步。
- 用户偏好：**够用且快**；交付物单文件、零外部依赖、可直接双击打开的 HTML。

## 先给判断和边界，再动手

| 决策 | 已知数据 |
| --- | --- |
| 4bpp → 2bpp | 同字数字库省一半；12/15/19 px 每字 36/60/95 B，4bpp 为 72/120/190 B |
| 当前规模 | 691 条译表 / 492 字 / 93,972 B 字库；固件 900,744 B，余 376 B |
| 全译 1,986 条 | 约需 600–800 新字、160–200 KB；**2bpp 仍不够** |
| 再腾空间 | 删游戏区 +7,948 B；取消 12 px 字模约 +17.7 KB（12 px 中文退回英文） |
| 动态提示行 | `"OK P2: next ... #: " + 当前值` 是运行时拼接，`zh_tr()` 整串精确匹配不到，需改 `ui.c` |

## 工作流

1. **备份现状**：`work/generate_zh2.py`、`v17/src/src/zh.c`、`work/zh_pairs.tsv`、`v17/src/src/zh_data.h` 各存一份 `.bak`。
2. **抽取未译串**：从 `v17/src/src/ui.c` + `*.inc` 抽字符串字面量，与 `work/zh_pairs.tsv` 做差集；按标签/提示行/长句分类，优先菜单标签与选项值。
3. **批量翻译**：写入 `work/zh_pairs_batch17.tsv`（英文 TAB 中文），用 `scripts/merge_pairs.py` 合并；它会自动去重、报源码中不存在的 key、估算新字数和 rodata。
4. **生成 2bpp 字库**：`ZH_SRC=<src目录> ZH_SIZES=12,15,19 python scripts/generate_zh2_2bpp.py`。
   - 量化：4-bit coverage → 0/5/10/15，存 2-bit index；stride `(w+3)//4`，MSB 优先。
5. **改渲染器**：`v17/src/src/zh.c` 必须同步改两处解码（`zh_draw()`、`zh_blend_row()`），并加 `static const uint8_t zh_a4[4] = {0,5,10,15}` 映射。先核对 `zh.c` 顶部注释标明 2bpp，避免生成头和解码不匹配。
6. **编译**：`TC=/abs/path/to/csky-elfabiv2-gcc bash v17/build.sh`。TC 必须是绝对路径；检查 `wavex-dm32.bin` 体积是否 ≤ 901,120。
7. **生成预览/模拟器**：
   - 静态逐屏：`scripts/render_menu_preview.py` → `WaveX-DM32-汉化预览-2bpp.html`
   - 交互真机：`scripts/build_simulator.py` → `WaveX-DM32-模拟器-2bpp.html`
   - 脚本复用 `preview_zh2_menus.py` 的渲染器（真实 `zh_data.h` / `fonts.h` / `icons.h`、RGB565、行高、边距）。
8. **验收**：Node 检查内嵌 JS 语法；用 Chrome headless 截图；按键交互在 Node 里模拟验证；记录 bin 体积与 sha。
9. **仅用户要求时打包**：重打四个刷机页 + 总览 + zip；同步 `README-zh.md`、`make_overview17.py`、`verify_codec050_pack.py` 中所有 sha（页内 `WAVEX.sha256` 不同步会判固件损坏）。

## 关键坑

- **生成头与解码必须同版本**：4bpp 头 + 2bpp 解码会整屏乱码；2bpp 头 + 4bpp 解码会字节错位。
- **预览脚本读旧头**：本项目 `work/preview_2bpp.py` 已改为读 `work/zh_data17.4bpp.bak.h`；新预览走 2bpp 头。
- **list vs settings 行结构**：`settings_screen` 每行 4 元组 `(name, value, icon, color)`；`list_screen` 每行 2 元组 `(left, right)`。模拟器里先用 `kind` 统一补齐，否则 `ValueError: not enough values to unpack`。
- **HTML 双引号/占位符**：批量替换用 `__PLACEHOLDER__`，生成的 base64 直接塞进 JS 对象，不手拼字符串。
- **Node 验证 keydown**：`m` 键要先映射再小写化；数字键原样保留；否则 `M` 打开主菜单失效。
- **动态提示行**：真机也显示英文，预览不要修饰；报告中如实写明。

## 资源

- `scripts/generate_zh2_2bpp.py`：2bpp 字库生成，输出 `zh_data.h` + `zh_bitmaps.pkl`。
- `scripts/merge_pairs.py`：译表增量合并、去重、key 校验、体积估算。
- `scripts/render_menu_preview.py`：按真实字模渲染 8 屏静态预览页。
- `scripts/build_simulator.py`：预渲染 190 个状态，生成按键可操作的单文件模拟器。
- `references/2bpp-format.md`：字库位格式、解码映射、体积账本。
- `references/space-and-sync.md`：空间预算、刷机页 sha 同步清单。

## 交付话术

先给结论 + 数字（条数/字数/字库字节/固件余量）+ 文件路径；再列未覆盖项与下一步选项。不要主动重打包，除非用户明确要求。
