# WaveX DM-32 汉化工程经验总结（1.3 → 1.7）

> 固件汉化、刷机页、声码器、上游 bug、空间账本与校验流水线 —— 可复用的踩坑记录。
> 整理：2026-12-21 · 对应 1.7 终版（镜像 899,772 B）

## 0. 一页结论

| 维度 | 结论 |
|---|---|
| 难在哪 | 不是翻译，是 **8 位字库装不下中文**；必须「译表 + 点阵字库 + 渲染钩子」三件套，缺一不可 |
| 最大瓶颈 | Flash 应用区上限 `0xDC000`（901,120 B）。1.7 官方已 804,056 B，中文版 899,772 B，只剩 **1,348 B** |
| 最隐蔽的坑 | 1.7 列表/卡片改走 `gfx_text_row()`（RAM 组行再推屏），绕过 `gfx_text()` 钩子 → 首版只有菜单中文，列表仍英文 |
| 最容易误判 | YSF「No voice codec installed」不是汉化问题（声码器槽没装）；dPMR 死机是上游 1.7 回归（issue #213） |
| 最该守的纪律 | 每次重打包**同步 4 处 sha**（README / 总览脚本 / zip / 页面内 `WAVEX.sha256`），否则刷机页判「固件已损坏」 |

## 1. 汉化三件套（原理）

WaveX 字体是 8 位字库（`glyph_t.ch` 是 `uint8_t`，95 个 ASCII 字形）。中文没有对应字节，直接塞 UTF-8 会逐字节查表、整段丢失 → 屏幕什么都不显。汉化 = 三件事：

1. **字符串映射**：英文串 → 中文串，在 `work/zh_pairs.tsv`。运行时 `zh_tr()` **精确匹配**，查不到原样返回英文（新文案没进词表 = 必然英文，不报错）。
2. **点阵字库**：按 UI 实际字号覆盖度点阵，`generate_zh2.py` 从 tsv 生成 `src/zh_data.h`。1.7 因空间只烤 **12 / 15 / 19 px 三档**，每字 345 B；原 17/19/24 px 统一落到 19 px。
3. **渲染钩子**：`gfx_text()` / `gfx_text_w()` 加 UTF-8 解析与 CJK 分支（`src/zh.c`）。1.7 还要钩 `gfx_text_row()`（见 §2.1）。

1.7 译表口径：

| 项 | 数量 | 说明 |
|---|---|---|
| 沿用 1.4 仍存活 | 210 条 | 英文原文未改写 |
| 删已改写旧文案 | 78 条 | 原文变了，旧译文成死条目 |
| 新增 | 53 条 | 快捷设置 / 更多设置 / DIGITAL、REPEATERS、IMAGES、MESSAGES 等 |
| 合计 | 255 条 / 267 汉字 | 1.7 新增长句提示与部分档位值仍英文 |

经验：译表要跟上游英文原文走。改一个标点/空格旧译文就失效，且不报错 —— 升级先 diff 英文字符串表，再删/补。

## 2. 1.7 的四个坑（最值钱）

### 2.1 列表行绕过 gfx_text 钩子
1.7 把列表/卡片/弹窗改成 `gfx_text_row()`：先在 RAM 拼一行像素缓冲再推屏（issue #74）。不走 `gfx_text()` → 首版刷入只有菜单名中文、列表全英文。修法：在 `gfx_text_row()` 里加 `zh_blend_row()`（`zh_tr()` + UTF-8 + 行缓冲混色）。首版 895,204 B → 修复 895,376 B。

### 2.2 全 -Os 让热路径变慢
官方 `Makefile` 把 `FAST` 列表用 `-O2 -fno-tree-loop-distribute-patterns` 编，防止 DSP 循环退化成 `mini.c` 的逐字节 memset/memcpy。首版 `build.sh` 全 `-Os`，实时路径明显偏慢。修法：`fsk4.c / ysf.c / ysftx.c / conceal.c / gfx.c` 改回 `-O2`，其余受 `0xDC000` 限继续 `-Os`（899,548 B）。

### 2.3 字库只能留 3 档
5 档字库约 239 KB，塞不进 97 KB 余量。砍到 12/15/19 px 三档后主列表与大标题比 1.4 小一号 —— **空间换字号**。小字号用粗体 + 低阈值，否则细笔画落到 1/15 覆盖度就看不见。

### 2.4 编译入口细节
- `build.sh` 的 `TC` 必须传**绝对路径**（脚本会 `cd` 到 `v17/src`）。
- 工具链：C-SKY GCC 13.3.0（`csky-elfabiv2-gcc`），位于 `tc/csky-gnu-win64/bin`。
- 核对补丁是否真链接：`csky-elfabiv2-objdump -d build/wavex-dm32.elf` 再 grep 目标函数名。

```bash
TC="/绝对路径/tc/csky-gnu-win64/bin/csky-elfabiv2-gcc" bash build.sh
```

## 3. 空间账本

| 项 | 数值 | 说明 |
|---|---|---|
| 应用区上限 | 0xDC000 = 901,120 B | 再往上是声码器槽 `0x030E8000` |
| 官方 1.7 镜像 | 804,056 B | 基线 |
| 中文版镜像（终版） | 899,772 B | 含 dPMR 门控补丁（+224 B） |
| 应用区余量 | 1,348 B | 约 3.9 个汉字，几乎不能加功能 |
| cn-full 合并镜像 | 996,856 B | 上限 `0xF4000` = 999,424 B（img + 0xFF 填充 + 槽@0xDC000） |
| 删「游戏」释放 | 7,948 B | 实测 899,772 → 891,824 B；text −7,940、data −8；RAM bss −1,272 B |

删游戏代价：GAMES 入口消失（23→22），贪吃蛇/俄罗斯方块/Flappy/吃豆人全没；译表「游戏」条目不用删，不占空间。
换算：7,948 B ≈ 26 个汉字（345 B/字），或让几个 `-Os` 热路径文件改 `-O2`（dstar 约 1.6 KB、m17 约 1 KB、p25 约 0.9 KB、dpmrtx 约 0.8 KB）。

## 4. 刷机页机制

| 环节 | 要点 |
|---|---|
| 固件嵌入 | `WAVEX.b64` + `WAVEX.sha256`。**重打包必须同时改写页内 sha**，否则判「固件已损坏」拒绝刷入 |
| base64 坑 | 页面 b64 长度可能 `mod 4 = 2`（无 `=`），解码需 `b64 + '=' * (-len(b64) % 4)` 补齐 |
| 页面翻译 | `zh_page.py` 按 HTML 文本节点（1.7: 176 条）+ JS 字符串（101 条）双索引替换；页面结构同构性高 |
| 升级模式路径 | 只写 img（`0x0300C000` 起），**不经** `SLOT_AT` → 单刷 cn 页时声码器要另选 stock 01.048 |
| 无按键/boot ROM 路径 | 才合并 `full = img + 0xFF 填充 + slot`（`SLOT_AT=0xDC000`）；`MAX_APP=0xF4000` |
| 四件套 | cn-full（内置 050，首选）、cn（中文界面，声码器另选）、zh（中文固件+英文页）、官方 1.7（回滚） |

流程：`repack.py --repack` → `zh_page.py` → `mk_backupcodec_page17.py` → `mkfull17_050.py`。

## 5. 声码器（YSF「No voice codec installed」）

根因：`radio_ptt()` 数字分支 `if (!vw && !codec_ready()) { why = "No voice codec installed"; return 0; }`。VW 全速率不需要声码器，DN 需要；`codec_start()` 在 `main()` 启动时加载槽 `0x030E8000`，没内容就失败。

| 声码器槽（050） | 值 |
|---|---|
| 槽文件 | 95,736 B，tag ` NRFB 050`（宝锋 DM32 原厂 01.050，取自用户 11-30 备份） |
| 结构 | code_len `0x14600`、table_len `0x2F78`、run `0x16CDC`、table_ram `0x18000EB0`、reloc `[0x1AD4, 0x1AD8, 0x2E8C]` |
| 校验 | magic `WXCODEC1`；长度上限；重定位后 `w[0]==0x152514D8 && w[1]==0x74C776CD` |
| 050 vs 048 | 仅差 8 字节槽头版本串（` NRFB 050` vs ` L01 048`），偏移 93–100 一带 |
| 内置方式 | cn-full 的 `const PRECODEC = "…"`（base64），解码后与 `codec_050.slot.bin` 逐字节一致 |

分清：备份里的「校准」cal 是**发射** PA/驱动表（136 MHz 起），与声码器无关。

## 6. 非汉化 bug：dPMR 卡死（上游 #213）

- 现象：切 dPMR 模式（无信号频点 / VFO 切模式 / 选 dPMR 信道）按键、旋钮、屏幕全卡，电源键也不响。
- 判断：解压官方源码逐字节 `cmp` 相关文件全一致 → 非汉化问题；搜上游 issue → #213、#237。
- 根因：1.7 新加「同步确认」，`fsk4.c` 在空信道对每个采样跑 `hunt()`，CK803S 吃满 → 主循环饿死。

| 文件 | 改动 |
|---|---|
| `fsk4.c/h` | 加 `fsk4_idle(on)`：空闲不 `hunt()`，在读帧仍读完 |
| `rf.c/h` | 导出 `rf_noise_now()`（读 `fd_rd(0x65)`）与 `rf_sq_thr(sq)` |
| `radio.c` | 加 `dpmr_gate(ms)`：噪声 < `rf_sq_thr(sq)+6` 或 1 s hang 内才开猎；SQ=0 / Monitor / 无 RF 段常开 |
| `sim/sim_hw.c` | stub（`rf_noise_now→-1`、`fsk4_idle` 空） |

代价 +224 B；边界：阈值未真机验证，`SQ≥1` 弱信号 dPMR 接收需实测；漏收切 `SQ=0` 或调大 `+6`。

## 7. 硬件边界

| 问题 | 结论 | 依据 |
|---|---|---|
| 最低能收多少 | **16 MHz**（7 MHz 不行） | `hz < 16000000` 硬卡；`bands[]` 11 档下界 1599999（10 Hz 单位）=15.99999 MHz，上界 73999999=740 MHz；宽频只把上限开到 1300 |
| 16 MHz 怎么实现 | 同一 VHF LNA 直通，无混频 | `f=(hz+5)/10` 写 `0x38/0x39`；`hz<280 MHz` 开 `PIN_VHF_LNA`；CB/航空自动 AM，其余 FM，可手选 AM/SSB |
| 16 MHz 实际效果 | 只收不发、无出厂校准、前端不匹配 | <136 MHz 发射被拒；16–30 MHz 插损大，强台能听 |
| CB 表换短波 | **方案 A**：不改固件，CPS 导入 CSV 建「SW B26」区 40 信道 | 改 `cb_khz[]` 要重编且只剩 1,348 B；方案 A 0 字节，AM/SSB 混排、每信道独立 |
| SSB 边带 | 只有 USB，无法纯软件分离 LSB/USB | 音频是单路 8 kHz 实信号；零中频上下边带镜像重合；`0x47` bit11:8 是 AF 路由枚举不是边带档 |
| YSF 源呼号 | 全局唯一 `saved.call` | `radio.c` 发射时填源地址，≤10 字符补空格、**不带 SSID**；APRS Setup → Callsign 或列表 `*`；YSF/D-STAR/M17/APRS/CW/SSTV 共用；CPS 只读 |

## 8. 校验与流水线

- `work/verify_codec050_pack.py`：zip 13 条目、CRC、`PRECODEC` 与 `codec_050.slot.bin` 一致、`WAVEX.b64` 解码与当前 bin 一致、总览 sha 表与 zip 一致。每次改动后必跑。
- HTML 配对检查：`HTMLParser` 标签栈，`errors 0` 才交付。
- sha 同步点（4 处）：`README-zh.md`、`work/make_overview17.py`、zip 内文件、总览 HTML 内 sha 表。
- 脚本尾部残留检查会误报正文合法数字（如「从 1.4 的 22 项变成 19 项」命中「22 项」）—— 确认是正文即可。
- 文档数字要跟源码对账（说明书曾写「宽频 14–1300 MHz」，实际 16–740/1300）。
- 编译实验复制到临时目录（如 `work/ng_build`，完删），不碰交付的 `v17/src`。

下次上游发版 30 分钟流程：

```text
1. 解压新源码到 v17/src，复制 zh.c / zh.h，打 gfx_text / gfx_text_w / gfx_text_row 钩子
2. diff 英文字符串 → 更新 work/zh_pairs.tsv（删失效、补新增）
3. ZH_SRC=v17/src/src python work/generate_zh2.py
4. TC="绝对路径 csky-elfabiv2-gcc" bash build.sh，看 map 余量（上限 0xDC000）
5. repack.py --repack → zh_page.py → mk_backupcodec_page17.py → mkfull17_050.py
6. 更新 README / make_overview17.py 的体积与 sha → python work/make_overview17.py
7. python work/mkzip17.py → python work/verify_codec050_pack.py
```

## 9. 踩坑速查

| 现象 | 原因 | 处理 |
|---|---|---|
| 只有菜单中文，列表/卡片英文 | 1.7 `gfx_text_row()` 绕过 `gfx_text()` | 补 `zh_blend_row()` |
| 部分文字突然变英文 | 新字符串不在 zh_pairs.tsv | 补译并重生成 `zh_data.h` |
| YSF 发射提示 `No voice codec installed` | 声码器槽未加载（DN 需要，VW 不需要） | cn-full 重刷；查自检 Codec 行 |
| 刷机页报「固件已损坏」 | `WAVEX.sha256` 没同步 | 重跑 repack，别手改 bin |
| 解码 b64 报 `Incorrect padding` | b64 无 `=`，长度 mod 4 ≠ 0 | `b64 + '=' * (-len(b64) % 4)` |
| `build.sh` 找不到编译器 | `TC` 需绝对路径 | 传绝对路径 |
| 切 dPMR 死机 | 上游 1.7 回归 #213 | 打门控补丁（§6） |
| 7 MHz 输不进去 | 固件下限 16 MHz + bands[] 无档 | 无解，前端也无 HF 通路 |
| 体积/哈希对不上 README | 忘了同步 4 处 sha | 跑 `verify_codec050_pack.py` |
| 说明书写「14–1300 MHz 宽频」 | 文档没跟源码对账 | 改回 16–740 / 16–1300 |

## 10. 路径速查

| 路径 | 用途 |
|---|---|
| `dm32-wavex-zh/README-zh.md` | 工程总账：版本、体积、sha、已知问题 |
| `dm32-wavex-zh/v17/` | 1.7 构建树（`src/`、`build.sh`、4 个刷机页） |
| `dm32-wavex-zh/work/` | 生成/校验脚本：`zh_pairs.tsv`、`generate_zh2.py`、`repack.py`、`zh_page.py`、`map17.py`、`mkfull17_050.py`、`make_docs17.py`、`make_overview17.py`、`mkzip17.py`、`verify_codec050_pack.py` |
| `dm32-wavex-zh/shortwave/` | 方案 A：短波频道 CSV + 频道表 |
| `cps/` | 汉化 CPS 离线版；`raw/wx-core.js` CSV 解析可 Node 复用 |
| `.learnings/KNOWLEDGE.md` | 更细实验记录：FD6818 寄存器、SSB 探针结论、串口协议、键码 |
