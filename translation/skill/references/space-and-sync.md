# 空间预算与刷机页同步

## 空间预算

- 应用区上限 `0xDC000 = 901,120 B`。编译器报 region overflow 就先砍字库，再砍功能。
- 单字 2bpp 12/15/19 px = 36/60/95 B。新字 225 个约 43 KB；436 条译文的 rodata 另算。
- 已知腾空间手段（按代价从小到大）：

| 手段 | 释放 | 代价 |
| --- | --- | --- |
| 4bpp → 2bpp | 约 51 KB（492 字） | 边缘过渡从 16 级变 4 级；19/15 px 观感接近 |
| 删游戏区 | +7,948 B，RAM bss −1,272 B | 游戏功能没了 |
| 取消 12 px 字模 | +17.7 KB | 12 px 中文退回英文 |
| 1bpp | 492 字 54,612 B | 笔画糊，需真机确认 |

## 刷机页/包同步清单

用户明确要“重做刷机包”时才执行。四处必须一致：

1. `README-zh.md` 的文件名、体积、sha。
2. `work/make_overview17.py` 中的体积/sha（生成总览 HTML）。
3. zip 内的四个刷机 HTML（cn / zh / full / backupcodec）+ 其内嵌 `WAVEX.sha256`。
4. `work/verify_codec050_pack.py` 的期望值。

验证：`python work/verify_codec050_pack.py`；任何一处 sha 不一致，页面会提示“固件已损坏”。

## b64 细节

- 页面 `WAVEX.b64` 与 `PRECODEC` 的长度可能 mod4=2 且没有 `=`，解码前要补 `=`。
- `PRECODEC` 槽来自原机备份；`mkfull.py <含codec的文件> <cn页> <full页>` 可重复生成，不要手改页面 hash。

## 已交付基线（供对照）

| 文件 | 体积 | sha256 前 16 |
| --- | --- | --- |
| `WaveX-DM32-1.7-中文版刷机包.zip` | 5,704,038 | `c17fbc606748b99e` |
| `v17/wavex-dm32-1.7-cn-full-installer.html` | 1,447,411 | `275e6f7cca9085a8` |
| `v17/src/build/wavex-dm32.bin`（4bpp 基线） | 899,772 | `d8f91e8c60546448` |
| `WaveX-DM32-模拟器-2bpp.html` | 2,997,384 | `0513acb5d0b14567` |

注意：2bpp 固件当前仅重编到 `v17/src/build/wavex-dm32.bin`（900,744 B），**四个刷机页和 zip 未重打**， sha 与上表不一致是预期的。
