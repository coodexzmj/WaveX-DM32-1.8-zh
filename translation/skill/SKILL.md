---
name: wavex-dm32-2bpp-zh
description: WaveX DM-32 v1.8 固件深度汉化：最小侵入汉化层（zh.c/h/data.h + gfx.c 三处钩子）、2bpp 字库 11/13/16 px 三档、译表增量合并、Apps 宫格改版、P1/P2 静噪修复、真实像素预览页与单按钮中文刷机页生成。触发词："WaveX DM-32 汉化"、"DM-32 子菜单中文"、"2bpp 字库"、"改字号"、"字库压缩"、"菜单预览"、"继续翻译未译串"、"刷机页 sha 同步"、"P1 P2 静噪"。
agent_created: true
version: 2.0.0
---

# WaveX DM-32 · v1.8 2bpp 汉化与预览

## 适用场景

- 工程：`dm32-wavex-zh/`，当前目标 `v18/src/`（WaveX DM-32 1.8，C-SKY CK803S，应用区上限 `0xDC000 = 901,120 B`）。
- 旧树 `v17/` 仍可用旧脚本（`scripts/*.py` 为 v1.7 版：12/15/19 px、691 条/492 字/93,972 B），仅作历史参考。
- 任务：子菜单继续汉化、缩字号/重算字库、看真实渲染预览、改 Apps 宫格、修静噪、合上游 PR、出中文刷机页。
- 用户偏好：**够用且快**；交付物单文件、零外部依赖、可直接双击打开的 HTML。

## 现状基线（v1.8，2026-12-27）

| 项 | 值 |
| --- | --- |
| 源码结构 | `src/ui.c` 拆成 `src/ui/` 约 80 文件，无大 `.inc`；`f_freq`(42 px)、`icons_small[]`(20 px) 已内置 |
| 汉化层 | 新增 `zh.h`/`zh.c`/`zh_data.h` + `gfx.c` 三处钩子（`gfx_text_w`/`gfx_text`/`gfx_text_row`） |
| 字号档 | `f_tiny→11`、`f_small/f_pill→13`、`f_med/f_big→16`（按 `asc`：12→11、15/17→13、19/24→16；v1.7 为 12/15/19） |
| 字库 | 758 条 / 521 字形 / 77,629 B；每字 11/13/16 px = 33/52/64 B（2bpp，`stride=(w+3)//4`） |
| 固件 | `v18/src/build/wavex-dm32.bin` 872,036 B（余 29,084 B），0 warnings，sha `83b2bf2d…4be1e087` |
| 含宝峰头版 | `wavex-dm32-1.8-zh-baofeng.bin` 872,292 B |
| 刷机页 | 简易 1,407,844 B / 全量 1,411,359 B / 纯固件 1,283,327 B / 预览 131,757 B（`github/WaveX-DM32-1.8-zh/firmware/`） |

## 先给判断和边界

| 决策 | 已知数据 |
| --- | --- |
| 文字接入点 | v1.8 所有文本最终过 `gfx_text_w/gfx_text/gfx_text_row`，**不改任何 ui/*.c 字符串**、不改原版逻辑 |
| 动态拼接行 | `"OK P2: next ... " + 值` 运行时拼接，`zh_tr()` 整串精确匹配不到 → 仍英文，如实说明 |
| 缩字号 | 12/15/19 → 11/13/16 每字省 3/8/31 B（合计 42 B），521 字共省 21,882 B；改 `SIZES` 与 `zh_face()` 的 asc 即可回退 |
| 空间 | 4bpp 需近 2 倍；当前余 29,084 B，可再装约 100 条新译文 |
| PR262/263 | 已合入（`p25p2.c` 在 `FAST` 不在 `SRC`，见坑）；未真机验证 |

## 工作流（9 步）

1. **备份现状**：`zh.c/h`、`zh_data.h`、`gfx.c`、`work/zh_pairs_v18.tsv`、生成脚本。现成备份模板：`work/v18_pre_262_263_backup/`、`work/v18_pre_sqfix_backup/`、`v18_pre_262_263_backup/src/ui/launcher.c.preB/.preC`。
2. **抽未译串**：从 `v18/src/src/` 全部 `.c` 抽字符串字面量，与 `work/zh_pairs_v18.tsv` 做差集；正则用 `(?:static )?const font_t`（v1.8 去掉了 `static`）。优先菜单标签与选项值。
3. **入表**：新译文写进 `work/make_pairs_v18.py` 的增量列表（可重放），跑它产出 `work/zh_pairs_v18.tsv`；脚本校验 key 确实存在于源码字面量并估算新增字数/rodata。
4. **生成字库**：`python work/generate_zh2_v18.py` → 写 `v18/src/src/zh_data.h`（`ZH_NPAIR/ZH_NGLYPH/ZH_NSIZE`、`zh_sizes[asc,size,bits]`）与 `work/zh_bitmaps_v18.pkl`。
   - 字号表：`SIZES = [(11,12,BOLD,0.78),(13,15,BOLD,0.80),(16,19,BOLD,0.80)]`；改档只改这里 + `zh.c zh_face()`（取 `asc>=f->asc` 的第一个）。
5. **编译**：`TC="<abs>/csky-gnu-win64/bin/csky-elfabiv2-gcc" bash v18/build.sh`。
   - 必须在项目根执行（`cd "$BASE"`），否则 `src/imbe/*.c` 通配不展开。
   - `work/mk_src_v18.py` 展开 Makefile 的 `SRC` / `UI_SRC` / **`FAST`**；`imbe/*.c` 拼单文件 `-O2`；`FAST` 用 `-O2 -fno-tree-loop-distribute-patterns`，其余 `-Os`。
   - 查 `grep -ci warning` = 0、bin ≤ 901,120。
6. **预览**：
   - 静态逐屏：`python work/preview_v18.py` → `WaveX-DM32-1.8-汉化预览.html`（真实 `zh_data.h`/`fonts.h`/`icons.h`、RGB565、行高边距）。
   - 宫格核对：`python work/preview_appsB.py` → `work/appsB_preview.png`。
7. **合上游 PR（仅需要时）**：`git apply --include='src/*' --include='Makefile' work/prNNN.patch`，多 commit 补丁先在临时 git 仓库 `git apply --check`；CRLF 正规化后再 diff；确认没碰 `zh.c/zh.h/gfx.c`。
8. **刷机页（仅用户要求时）**：
   - 全量：`python work/make_installer_v18.py` → 替换 `WAVEX.b64`/`WAVEX.sha256` + 注入 `PRECODEC`（`work/codec_050.slot.bin`，95,736 B，`WXCODEC1`，code sha `cd0820a1…`、tables sha `10684c33…`）。
   - 简易中文：`python work/make_simple_installer_v18.py` → 单按钮「开始刷机」+ 官网备份卡；隐藏 DOM 不删节点、`goGate()` 只查 `"serial" in navigator`、`HOW()` 恒返 `"nokeys"`。
9. **验收**：见下；打包 zip 时同步全部 sha（`references/space-and-sync.md`）。

## 验收清单（每轮必跑）

1. `build.sh` 0 warnings；`size` 文本段 ≤ 901,120 B。
2. `sha256sum` 裸 bin 与宝峰头版；刷机页内嵌 `WAVEX.sha256` == 裸 bin sha（不同步会被页面判"固件损坏"）。
3. `diff -rq` 仅预期文件改动。
4. `node --check` 刷机页/预览页内嵌 JS；base64 解码回二进制比 sha。
5. 新树改路径重建 → 产物 sha 与原树逐字节相同。

## 关键坑

- **`FAST` 漏编**：PR262 的 `p25p2.c` 只进 Makefile `FAST` 不进 `SRC`，`mk_src_v18.py` 必须同时展开 `FAST`；`build.sh` 的 FAST 串加 `src/p25p2.c`。
- **`imbe` 通配不展开**：在错误目录（`source/src`）执行 build 会静默漏编；先 `cd "$BASE"`。
- **CRLF**：`git apply` 在 Windows 写出 CRLF → 整文件变红；`b.replace(b'\r\n', b'\n')` 后 diff。
- **动态提示行**：真机也英文，不要修饰预览，文档如实写。
- **`zh.c` 双解码点**：`zh_draw()` / `zh_blend_row()` 必须同版本（`zh_a4[4]={0,5,10,15}`、`(v>>(6-2*(k&3)))&3`），生成头/解码不一致必乱码。
- **刷机页声码器**：官方页默认不内嵌；注入 `PRECODEC` 后须保持 `what=wavex` 才走内嵌路径；简易页删节点会挂 `goGate()`。
- **b64**：页面 `WAVEX.b64`/`PRECODEC` 长度可能 mod4=2 且无 `=`，解码前补 `=`。
- **上游 patch 端点**：`/pull/N.patch` 偶尔空 → `patch-diff.githubusercontent.com/raw/<owner>/<repo>/pull/N.patch`；不要自写 hunk 匹配器。
- **11 px 风险**：真机小屏偏细；回退改 `SIZES` + `zh_face()`；12 px 是最小可读档。
- **未译英文名**：APRS/CB/FM 9 字符在 13 px 超 73 px 槽宽，汉化覆盖是宫格成立前提。
- **HTML 注入**：批量替换用 `__PLACEHOLDER__`，base64 直接塞对象，不手拼字符串。

## 可选改版记录（详见 `references/` 与仓库 `translation/汉化经验-v1.8.md`）

- **Apps 宫格**（`src/ui/launcher.c` `tile()`/`apps_page()`）：44×44 r12、槽宽 73、图标 `icons_small[]` 20 px 起点 `row[17+q]`、中文名 `f_med`(16 px)/英文名 `f_small`(13 px)、徽章 `row+35`、名 `y+44`、空槽清理高 `49+f_med.h`。
- **P1/P2 静噪**：`radio_sq_step(dir)`；自建区写回 `chans_set`，只读区用会话级 override（`sq_over_val/z/i`），`sq_now()` 先查 override；返回 1 时 `ui/core.c` 直接 return。
- **PR263 静噪卡住**：`rf.c` 新增 `sq_empty`，连续 2 s（100×20 ms）无静噪则释放。
- **PR262 P25 trunking**：新增 `p25p2.c/.h/_tab.h`、`p25p2sig.c`、每信道 Trunk 设置、Phase 2、加密通话静音。

## 资源

- `scripts/v18/generate_zh2_v18.py`：11/13/16 px 2bpp 字库 + 译表生成（产出 `zh_data.h` + pkl）。
- `scripts/v18/make_pairs_v18.py`：增量译文入表 + key 校验 + 体积估算。
- `scripts/v18/mk_src_v18.py`：展开 `SRC`/`UI_SRC`/`FAST`。
- `scripts/v18/preview_v18.py` / `preview_appsB.py`：真实字模静态预览 / 宫格 PNG。
- `scripts/v18/make_installer_v18.py` / `make_simple_installer_v18.py`：全量页 / 简易中文页生成。
- `scripts/*.py`：v1.7 旧脚本（`generate_zh2_2bpp.py`、`merge_pairs.py`、`render_menu_preview.py`、`build_simulator.py`）。
- `references/2bpp-format.md`：位格式、字号映射、量化参数、体积账本、`zh.c` 必改点。
- `references/space-and-sync.md`：空间预算、刷机页/sha 同步清单、b64 细节、基线表。

## 交付话术

先给结论 + 数字（条数/字数/字号/字库字节/固件余量/sha）+ 文件路径；再列未覆盖项与下一步选项。不主动重打包，除非用户明确要求。
