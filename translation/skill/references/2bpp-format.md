# 2bpp 字库格式与解码

## 字节布局

- 每个字号 `s` 独立一套点阵：`zh_b{s}[ZH_NGLYPH * s * ((s+3)//4)]`。
- 每行 `stride = (s+3)//4` 字节；4 个像素/字节；MSB 优先。像素 k 的 2-bit index 在 `byte >> (6 - 2*(k%4)) & 3`。
- 量化 index → 4-bit alpha：`0 -> 0, 1 -> 5, 2 -> 10, 3 -> 15`（`zh_a4[4]`）。再交给既有 `gfx_blend()` / `zh_blend_row()` 与 RGB565 调色板混色。

## 生成参数

- 字体：微软雅黑常规 `C:\Windows\Fonts\msyh.ttc`，粗体 `msyhbd.ttc`；12/15/17 px 用粗体 + gamma 0.78–0.82，24 px 用常规 + gamma 0.95。
- 预渲染在 `size+2` 画布上居中，再裁 ink、按 `size-1` 限幅缩放，避免大字底部被切。
- v17 当前只启用 12/15/19 三档；`ZH_SIZES=12,15,19`。

## 体积账本（本项目实测）

| 项 | 4bpp | 2bpp |
| --- | --- | --- |
| 12 px / 字 | 72 B | 36 B |
| 15 px / 字 | 120 B | 60 B |
| 19 px / 字 | 190 B | 95 B |
| 492 字合计 | 187,944 B | 93,972 B |

- `zh_pairs` 额外开销：每条约 `8 + en字节 + 1 + zh UTF-8字节 + 1` B；码表 2 B/字。
- 2bpp 固件：900,744 B / 901,120 B，余 376 B。
- 1bpp 极端档：24/30/57 B/字，492 字合计 54,612 B，但 12 px 小字可读性风险高。

## zh.c 必改点

1. 文件头注释改成 2bpp，避免后来者误判。
2. `zh_draw()`：`stride = (w+3)//4`，`a = zh_a4[(v >> (6-2*(c&3))) & 3]`，`px[k] = lut[a]`。
3. `zh_blend_row()`：`stride = (h+3)//4`，同上取 2-bit index 映射到 `a`，`if (a) row[px] = gfx_blend(fg, row[px], a)`。

## 验证顺序

1. `grep -n "zh_a4\\|>> (6-2" v17/src/src/zh.c` 看两处解码都在。
2. `python scripts/generate_zh2_2bpp.py` 后检查 `ZH_NGLYPH` 与 `zh_b12/zh_b15/zh_b19` 数组长度。
3. 编译后先看 `zh_data.h` 是否被重新生成，再看 bin 体积。
4. 用 `scripts/render_menu_preview.py` 出图，肉眼确认中文不是方框、没有半字节错位。
