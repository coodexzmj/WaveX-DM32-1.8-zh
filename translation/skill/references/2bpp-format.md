# 2bpp 字库格式与解码（v1.8：11/13/16 px）

## 字节布局

- 每个字号 `s` 独立一套点阵：`zh_b{s}[ZH_NGLYPH * s * ((s+3)//4)]`，`h = s`（方形格子）。
- 每行 `stride = (s+3)//4` 字节；4 个像素/字节；MSB 优先。像素 k 的 2-bit index 在 `byte >> (6 - 2*(k%4)) & 3`。
- 量化 index → 4-bit alpha：`0 -> 0, 1 -> 5, 2 -> 10, 3 -> 15`（`zh_a4[4]`）。再交给 `gfx_blend()` / `zh_blend_row()` 与 RGB565 调色板混色。
- 量化阈值（v1.8）：gamma 后 coverage 0–15，`<=2→0, <=7→1, <=12→2, else 3`。

## 字号映射（v1.8 的关键变化）

`zh_data.h` 导出：

```c
typedef struct { uint8_t asc, size; const uint8_t *bits; } zh_size_t;
static const zh_size_t zh_sizes[ZH_NSIZE] = {
    { 12, 11, zh_b11 }, { 15, 13, zh_b13 }, { 19, 16, zh_b16 },
};
```

- `zh.c zh_face(f)`：取第一个 `zh_sizes[i].asc >= f->asc` 的档；`f_tiny(asc 12)→11`、`f_small/f_pill(15/17)→13`、`f_med/f_big(19/24)→16`。
- 生成表 `SIZES = [(px, asc, font, gamma)]`：`[(11,12,BOLD,0.78), (13,15,BOLD,0.80), (16,19,BOLD,0.80)]`。
- 改字号 = 同时改 `SIZES` 与 `zh_face()` 的 asc 新档（v1.7 为 12/15/19，每字 36/60/95 B）。

## 生成参数

- 字体：微软雅黑粗体 `C:\Windows\Fonts\msyhbd.ttc`（v1.8 三档全用粗体，gamma 0.78/0.80/0.80）；常规体 `msyh.ttc` 仅 v1.7 大字用。
- 预渲染在 `size+2` 画布（2 倍大 `P*2`）上居中，裁 ink 后按 `size-1` 限幅 LANCZOS 缩放，再居中贴入 `size×size`，避免笔画被切。

## 体积账本（v1.8 实测）

| 项 | 4bpp（推算） | 2bpp |
| --- | --- | --- |
| 11 px / 字 | 66 B | 33 B |
| 13 px / 字 | 104 B | 52 B |
| 16 px / 字 | 128 B | 64 B |
| 521 字合计 | ≈155 KB | **77,629 B** |

- `zh_pairs` 额外开销：每条约 `8 + en字节 + 1 + zh UTF-8字节 + 1` B；码表 `zh_cp` 2 B/字。
- v1.8 固件：872,036 B / 901,120 B，余 29,084 B。
- 历史对比：v1.7 12/15/19 px 36/60/95 B，492 字 93,972 B，固件 900,744 B 余 376 B。

## zh.c 必改点 / 核对点

1. 文件头注释标明 2bpp 与字号档，避免后来者误判。
2. `zh_draw()`：`stride = (w+3)//4`（w 为 size），`a = zh_a4[(v >> (6-2*(c&3))) & 3]`，`px[k] = lut[a]`。
3. `zh_blend_row()`：`rb[k>>2]`，`a = zh_a4[(v >> (6-2*(k&3))) & 3]`，`if (a) row[px] = gfx_blend(fg, row[px], a)`。
4. `zh_tr()` 整串精确匹配（strcmp 遍历 758 对）；`zh_adv()` 返回 `face->size`。
5. `gfx.c` 三处钩子：`gfx_text_w()`、`gfx_text()`、`gfx_text_row()` 各先 `zh_tr(s)`，并 `#include "zh.h"`。

## 验证顺序

1. `grep -nE "zh_a4|6-2\*" v18/src/src/zh.c` 两处解码都在。
2. `python work/generate_zh2_v18.py` 后检查 `ZH_NPAIR=758`、`ZH_NGLYPH=521`、`zh_b11/zh_b13/zh_b16` 数组长度 = 521×33 / 52 / 64。
3. 编译后确认 `zh_data.h` 被重新生成、bin ≤ 901,120、`grep -ci warning` = 0。
4. `python work/preview_v18.py` 出图，肉眼确认中文不是方框、无半字节错位；`preview_appsB.py` 核对宫格。
