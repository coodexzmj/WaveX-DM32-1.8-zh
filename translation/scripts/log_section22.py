# -*- coding: utf-8 -*-
doc = r'C:\Users\Zhang minjun\WorkBuddy\2026-12-11-20-58-37\github\WaveX-DM32-1.8-zh\translation\汉化经验-v1.8.md'
text = open(doc, encoding='utf-8').read().rstrip() + '\n\n' + '''
## 22. 2027-01-01 混排英文缩到中文字高 + 长按 * 直达信道 EDIT

- **混排还是一大一小**：16 px 单档后中文顶到字库上限（数据闪存字体区 491,520 B 只装得下 16 px 全库，17 px 需 85 B/槽 × 7,614 = 647 KB 放不下），而 f_med/f_big 的英文大写高 19/24 px，信道名「上海2」仍一眼看出中文小。
- **解法**：不动中文字库，把**含中文的字符串里的英文/数字缩到中文绘制高度**。`zh.c` 新增 `zh_mix(f, s)`：s 经 `zh_tr` 后含可用 GB2312 字即返回 `zh_target(f)`（否则 0）；`gfx.c` 的 `gfx_text_w`/`gfx_text`/`gfx_text_row` 对该字符串的 latin 字形按 k = E/f->asc 盒式均值缩小（`gl_sample`，与中文同一套采样思想），宽高与步进同步缩，纵向在 f->h 内居中，与中文的 (f->h-E)/2 对齐。纯英文串不受影响（呼号、频率仍是原大字号）。列表行合成路径 `gfx_text_row` 同步改，菜单里「步进 5.0K」等中英混排同样受益。
- **长按 * 直达信道 EDIT**：原 * 短按 A/B 切换、长按 0.8 s 监听（`dual_star_tick`）。现改为：信道模式下长按 * 调 `ched_open_current()`（新公共接口，radio_zone()+radio_index() 定位当前信道开 `ched_open`），进不去（不在信道上）回退监听；VFO 模式长按仍为监听。短按 A/B 不变。
- **坑**：v18m 与 v18nm 的 `channel_views.c` 有 TRUNK 差异（无 P25 树没有 `chm_trunk`），不能整文件复制，需按 5 处删减同步。
- **坑 2**：csky gcc 的 cc1.exe 依赖 libgmp/libmpfr/libmpc/libisl/libz/libzstd/libwinpthread/libiconv（MSYS2 mingw64 的 DLL）；新开的终端 PATH 不含 /c/msys64/mingw64/bin 时 cc1 报 0xC0000135 静默退出。构建命令：`PATH=/c/msys64/mingw64/bin:$PATH TC=/c/csky/bin/csky-elf-gcc.exe bash build.sh`。
- **产物**：主固件 838,944 B（余 62,176）、无 P25 827,964 B（余 73,156），0 警告；合并页 8,089,150 B sha `043c3db55d…649818`。需重刷固件（字库没变，不用重传）。
'''
open(doc, 'w', encoding='utf-8', newline='\n').write(text)
print('appended')
