# -*- coding: utf-8 -*-
"""Keep only the combined module flash page; remove superseded v1.8 deliverables."""
import hashlib, io, os, shutil

DELIV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(DELIV)
REPO = os.path.join(ROOT, 'github', 'WaveX-DM32-1.8-zh')
FW = os.path.join(REPO, 'firmware')
KEEP = 'WaveX-DM32-1.8-中文版模块刷机页.html'

COMMON = [
    'WaveX-DM32-1.8-中文版全量刷机页.html',
    'WaveX-DM32-1.8-中文版刷机页.html',
    'WaveX-DM32-1.8-中文版简易刷机页.html',
    'WaveX-DM32-1.8-字库上传.html',
    'WaveX-DM32-1.8-汉化预览.html',
]
EXTRA_FW = [
    'ext_font_preview.png',
    'wavex-dm32-1.8-official-en.bin',
    'wavex-dm32-1.8-zh-baofeng.bin',
    'wavex-dm32-1.8-zh-nop25-baofeng.bin',
    'wavex-dm32-1.8-zh-nop25.bin',
    'wavex-dm32-1.8-zh.bin',
    'zhfont.bin',
]

src = os.path.join(DELIV, KEEP)
dst = os.path.join(FW, KEEP)
shutil.copyfile(src, dst)

targets = [(DELIV, COMMON), (FW, COMMON + EXTRA_FW)]
total = 0
print('--- delete list ---')
for d, names in targets:
    for n in names:
        p = os.path.join(d, n)
        if os.path.exists(p):
            sz = os.path.getsize(p)
            total += sz
            print('%-14s %10d  %s' % (os.path.basename(d), sz, n))
            os.remove(p)
print('total deleted: %d files, %d bytes (%.2f MiB)' % (
    sum(1 for d, names in targets for n in names if not os.path.exists(os.path.join(d, n))),
    total, total / 1048576))

b = open(dst, 'rb').read()
sha = hashlib.sha256(b).hexdigest()
with io.open(os.path.join(FW, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('%s  %s\n' % (sha, KEEP))

print('--- keep ---')
print('%s %d bytes sha256 %s' % (dst, len(b), sha))
print('SHA256SUMS.txt', os.path.getsize(os.path.join(FW, 'SHA256SUMS.txt')), 'bytes')
