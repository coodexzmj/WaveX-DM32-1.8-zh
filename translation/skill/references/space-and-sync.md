# 空间预算与刷机页同步（v1.8）

## 空间预算

- 应用区上限 `0xDC000 = 901,120 B`。编译器报 region overflow 就先砍字库，再砍功能。
- v1.8 实测：字库 77,629 B（521 字 × 11/13/16 px 33/52/64 B）；固件 872,036 B，**余 29,084 B**。
- 余量可再装约 100 条新译文（或 1 档小字号扩充约 70–90 字）。
- 已知腾空间手段（按代价从小到大）：

| 手段 | 释放 | 代价 |
| --- | --- | --- |
| 4bpp → 2bpp | 约一半字库 | alpha 16 级→4 级；13/16 px 观感接近 |
| 字号降档 12/15/19 → 11/13/16 | 21,882 B（521 字） | 11 px 真机偏细；改 `SIZES` + `zh_face()` 回退 |
| 删游戏区 | +7,948 B，RAM bss −1,272 B | 游戏功能没了 |
| 1bpp | 约再省一半 | 笔画糊，需真机确认 |

## 刷机页/包同步清单

用户明确要“重做刷机包/刷机页”时才执行。以下几处必须一致：

1. 刷机页内嵌 `WAVEX.b64` 与 `WAVEX.sha256` —— sha 必须等于裸 bin sha（`wavex-dm32.bin`）。
2. `github/WaveX-DM32-1.8-zh/firmware/SHA256SUMS.txt` 与 README 中的体积/sha。
3. 全量页 `PRECODEC` 必须与 `work/codec_050.slot.bin` 逐字节一致（95,736 B）。
4. 历史 v1.7 资产：`README-zh.md`、`work/make_overview17.py`、`work/verify_codec050_pack.py`（仅重打 v1.7 包时才需同步）。

验证：base64 解码回二进制比 sha256；`node --check` 页面内嵌 JS；`PRECODEC` 与原文件逐字节比对。

## 刷机页生成要点（v1.8）

- 官方 `wavex-dm32-1.8-installer.html` 只内嵌主固件；声码器不默认内嵌（用户另选宝峰原厂固件时才 carve）。
- 全量页 `work/make_installer_v18.py`：替换 `WAVEX.b64`/`WAVEX.sha256`，注入 `PRECODEC`，保持 `what=wavex`。
- 简易页 `work/make_simple_installer_v18.py`：保留隐藏 DOM（`what=wavex`、`how=nokeys`、`agree`、`betaOk`、PC link 放 `display:none`），`goGate()` 只查 `"serial" in navigator`，`HOW()` 恒返 `"nokeys"`，只留一个「开始刷机」按钮 + 官网备份卡（`wavexradio.com/dm32/backup`、`/dm32/`、`/dm32/install`）。
- 页面 `WAVEX.b64` 与 `PRECODEC` 长度可能 mod4=2 且无 `=`，解码前补 `=`。

## 已交付基线（2026-12-27，`github/WaveX-DM32-1.8-zh/firmware/`）

| 文件 | 体积 | sha256 前 16 |
| --- | --- | --- |
| `wavex-dm32-1.8-zh.bin` | 872,036 | `83b2bf2d2bd7612f` |
| `wavex-dm32-1.8-zh-baofeng.bin` | 872,292 | `3badc57d302db91d` |
| `WaveX-DM32-1.8-中文版简易刷机页.html` | 1,407,844 | `c9c7a2ae33c48c6f` |
| `WaveX-DM32-1.8-中文版全量刷机页.html` | 1,411,359 | `0ef8e4741df6aa5f` |
| `WaveX-DM32-1.8-中文版刷机页.html`（不含声码器） | 1,283,327 | `f442c328ed41b579` |
| `WaveX-DM32-1.8-汉化预览.html` | 131,757 | `676107a8b7de1c87` |

旧基线（v1.7，仅对照）：`WaveX-DM32-1.7-中文版刷机包.zip` 5,704,038 B `c17fbc606748b99e`；`v17/src/build/wavex-dm32.bin` 900,744 B。
