# WaveX DM-32 1.8 简体中文版（小字号 2bpp 汉化）

基于上游 [uv32-wavex/wavex-dm32](https://github.com/uv32-wavex/wavex-dm32) **v1.8**（2026-12-23 发布）制作的第三方简体中文固件：
2bpp 点阵中文字库 + 小字号（11/13/16 px）+ 758 条译文，应用区上限 `901,120 B` 内完成，固件 **872,036 B**（余 29,084 B）。

> 非 WaveX 官方发行版；上游代码按 **GPL-3.0** 授权，本仓库源码与汉化层同样以 GPL-3.0 提供。

---

## 固件与刷机文件

| 文件 | 大小 | SHA-256 | 说明 |
| --- | ---: | --- | --- |
| `firmware/WaveX-DM32-1.8-中文版简易刷机页.html` | 1,407,844 | `c9c7a2ae…54020b` | **推荐**。单文件：中文固件 + 数字语音声码器已内嵌，仅一个「开始刷机」按钮、默认免按键，附官网备份链接 |
| `firmware/WaveX-DM32-1.8-中文版全量刷机页.html` | 1,411,359 | `0ef8e474…83718` | 官方全量页中文化版：固件 + 声码器内嵌，可选刷回官方/按键写频 |
| `firmware/WaveX-DM32-1.8-中文版刷机页.html` | 1,283,327 | `f442c328…3a649c` | 不含声码器：适合机器上已留声码器槽（或只做界面汉化）时使用 |
| `firmware/wavex-dm32-1.8-zh.bin` | 872,036 | `83b2bf2d…1e087` | 裸固件镜像（`0x0300C000`），供其他工具使用 |
| `firmware/wavex-dm32-1.8-zh-baofeng.bin` | 872,292 | `3badc57d…dc1fc74` | 宝峰 `BFUV32-V2` 头版本 |
| `firmware/WaveX-DM32-1.8-汉化预览.html` | 131,757 | `676107a8…86602d` | 浏览器离线预览：8 屏真实像素渲染 + 3× 放大 + 译文表 |

刷机：电脑 Chrome/Edge 打开刷机页 → 插写频线 → 点「开始刷机」选串口 → 关机→**正常开机**（不按按键）→ 等待 1–2 分钟。
从 v1.7/官方 v1.8 升级会保留信道、区域、联系人与设置。刷前务必自备备份（页面内有官网备份入口）。免按键写频为上游 beta，个别写频线不兼容时会报错且不写入任何数据。

---

## 相对上游 v1.8 的改动

| 项 | 内容 |
| --- | --- |
| **汉化层** | 新增 `src/zh.c`、`src/zh.h`、`src/zh_data.h`（2bpp 字库，521 个字形 / 77,629 B）；仅在 `src/gfx.c` 三个文本入口（`gfx_text_w` / `gfx_text` / `gfx_text_row`）加钩子；`zh_tr()` 整串精确匹配 758 条译文（521 个字形，含 516 个汉字） |
| **小字号** | v1.7 的 12/15/19 px 降为 **11/13/16 px**（`f_tiny→11`、`f_small/f_pill→13`、`f_med/f_big→16`），比 v1.7 省约 17 KB 且保留完整英文字模 |
| **Apps 宫格** | `src/ui/launcher.c`：方块 54→44 px（r12），图标 30→20 px（内置 `icons_small[]`），中文 App 名升 `f_med` 16 px，图标/文字对中槽位，徽章同步移位 |
| **静噪 P1/P2** | `src/radio.c` `radio_sq_step()` + `src/ui/core.c`：信道带自有静噪时 P1/P2 直接调该值（自有信道区写回 flash，只读区会话内覆盖），不再只改全局并弹 `This channel has its own squelch` |
| **PR #262** | P25 trunking（每信道 Trunk 设置、Phase 2 接收、加密通话静音），上游未合入，本仓库已合入并汉化新增文案 |
| **PR #263** | 修复 FM 静噪保持卡住（噪声信道 SQ9 也关不掉），`src/rf.c`，上游未合入 |

未改动：游戏、其他 App 功能逻辑、菜单结构、上游原有文件格式；汉化仅追加源码/三处文本钩子。

---

## 源码

`source/` = 官方 v1.8 发布源码 + 上述补丁 + 汉化层，可直接编译复现同一固件：

```bash
cd source
TC=/abs/path/to/csky-elfabiv2-gcc bash build.sh   # 工具链 csky-elfabiv2-gcc 13.3.0
# 产物：build/wavex-dm32.bin（872,036 B，sha256 83b2bf2d…1e087）
#       build/wavex-dm32-zh-baofeng.bin（872,292 B）
```

- `build.sh` 通过 `mk_src_v18.py` 展开 Makefile 的 `UI_SRC` / `SRC` / `FAST` / `UI_SRC +=` 列表，`FAST` 列表源文件按 `-O2` 编译（含 `src/p25p2.c`）。
- 2bpp 字库生成：`translation/scripts/generate_zh2_v18.py`（读 `translation/zh_pairs_v18.tsv`，输出 `zh_data.h`）。

---

## 汉化资料

| 路径 | 内容 |
| --- | --- |
| `translation/zh_pairs_v18.tsv` | 译表：758 条 `英文<TAB>中文`（v1.7 基线 697 条 + v1.8 新增与 PR262/263 文案） |
| `translation/汉化经验-v1.8.md` | v1.8 移植经验（字体映射、钩子点、FAST 漏编、宫格几何、静噪修复、PR 校验） |
| `translation/WaveX-DM32-汉化经验总结.md` | v1.7 2bpp 汉化完整经验总结 |
| `translation/skill/` | 可复用的汉化 Skill（工作流、位格式、空间账本、脚本） |
| `translation/scripts/` | 本仓库实际使用的字库生成、译表扩展、预览与刷机页生成脚本 |

字库格式：2bpp 四级量化（coverage → 0/5/10/15 → 2-bit index），stride `(w+3)//4`，MSB 优先；每字 11/13/16 px 分别 33/52/64 B（4bpp 需近 2 倍）。`zh.c` 解码处与 `zh_data.h` 头必须同为 2bpp 版本。

---

## 已知边界

- 社区 PR #262 / #263 未经上游维护者合入与真机长期验证；本机无 gcc，上游 PC 单测未运行，仅完成 C-SKY 交叉编译（0 警告）。
- 动态拼接提示行（`"…" + 当前值`）为运行时拼接，`zh_tr()` 整串匹配不到，仍显示英文（v1.7 同样）。
- 758 条覆盖菜单标签、选项值、设置项与新功能文案；长篇说明句、部分深层提示仍为英文。
- v1.8 官方 v1.8 `ui/` 模块化拆分后的非 `gfx.c` 绘制路径未发现绕过；未真机验证宫格/静噪改动在不同固件批次上的表现。

## 参考

- 上游：<https://github.com/uv32-wavex/wavex-dm32> · <https://wavexradio.com/dm32/>
- 相关 issue/PR：#262（P25 trunking）、#263（静噪保持）、#259（用户报告）、#274（YSF 呼号）
