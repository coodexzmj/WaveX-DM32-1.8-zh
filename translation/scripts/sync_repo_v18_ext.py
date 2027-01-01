# -*- coding: utf-8 -*-
"""Sync the external-font build deliverables into the repo folder + SHA256SUMS + source/translation copies."""
import hashlib, os, shutil

ROOT = r"C:/Users/Zhang minjun/WorkBuddy/2026-12-11-20-58-37/dm32-wavex-zh"
REPO = r"C:/Users/Zhang minjun/WorkBuddy/2026-12-11-20-58-37/github/WaveX-DM32-1.8-zh"
FW = os.path.join(REPO, "firmware")
os.makedirs(FW, exist_ok=True)

files = [
    (ROOT + "/WaveX-DM32-1.8-中文版模块刷机页.html", "WaveX-DM32-1.8-中文版模块刷机页.html"),
    (ROOT + "/WaveX-DM32-1.8-字库上传.html", "WaveX-DM32-1.8-字库上传.html"),
    (ROOT + "/WaveX-DM32-1.8-中文版简易刷机页.html", "WaveX-DM32-1.8-中文版简易刷机页.html"),
    (ROOT + "/WaveX-DM32-1.8-中文版全量刷机页.html", "WaveX-DM32-1.8-中文版全量刷机页.html"),
    (ROOT + "/WaveX-DM32-1.8-中文版刷机页.html", "WaveX-DM32-1.8-中文版刷机页.html"),
    (ROOT + "/work/zhfont.bin", "zhfont.bin"),
    (ROOT + "/work/ext_font_preview.png", "ext_font_preview.png"),
    (ROOT + "/v18/src/build/wavex-dm32.bin", "wavex-dm32-1.8-zh.bin"),
    (ROOT + "/v18/src/build/wavex-dm32-zh-baofeng.bin", "wavex-dm32-1.8-zh-baofeng.bin"),
    (ROOT + "/v18n/src/build/wavex-dm32.bin", "wavex-dm32-1.8-zh-nop25.bin"),
    (ROOT + "/v18n/src/build/wavex-dm32-zh-baofeng.bin", "wavex-dm32-1.8-zh-nop25-baofeng.bin"),
    (ROOT + "/work/wavex-dm32-1.8-official-en.bin", "wavex-dm32-1.8-official-en.bin"),
]
lines = []
for src, name in files:
    dst = os.path.join(FW, name)
    shutil.copyfile(src, dst)
    b = open(dst, "rb").read()
    sha = hashlib.sha256(b).hexdigest()
    lines.append("%s *firmware/%s" % (sha, name))
    print("%-44s %9d  %s" % (name, len(b), sha[:16]))
open(os.path.join(FW, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")

# source tree: the files the external-font build changed
for f in ["zh.c", "zh.h", "zh_data.h", "gfx.c", "flash.c", "flash.h", "port.c"]:
    shutil.copyfile(ROOT + "/v18/src/src/" + f, os.path.join(REPO, "source", "src", f))
for f in ["gen_ext_font.py", "preview_ext_font.py", "make_font_uploader.py", "sync_v18n_ext.py", "test_uploader.js"]:
    shutil.copyfile(ROOT + "/work/" + f, os.path.join(REPO, "translation", "scripts", f))
shutil.copyfile(ROOT + "/work/zh_pairs_v18.tsv", os.path.join(REPO, "translation", "zh_pairs_v18.tsv"))
shutil.copyfile(ROOT + "/work/make_module_installer_v18.py", os.path.join(REPO, "translation", "scripts", "make_module_installer_v18.py"))
print("synced source + scripts")
