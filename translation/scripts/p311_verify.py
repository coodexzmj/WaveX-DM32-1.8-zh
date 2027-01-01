# -*- coding: utf-8 -*-
import io, os, re

root = r'C:/Users/Zhang minjun/WorkBuddy/2026-12-11-20-58-37/dm32-wavex-zh/v18/src'
work = r'C:/Users/Zhang minjun/WorkBuddy/2026-12-11-20-58-37/dm32-wavex-zh/work'

# 1) no leftover Hungarian / untranslated enum
bad = []
for dp, _, fs in os.walk(root):
    for f in fs:
        if f.endswith(('.c', '.h', '.inc')):
            try: s = io.open(os.path.join(dp, f), encoding='utf-8').read()
            except UnicodeDecodeError: continue
            if 'UI_LANG_HU' in s or 'hungarian' in s:
                bad.append(os.path.join(dp, f))
print('leftover HU refs:', bad)

# 2) zh.inc strict GB2312, and keys match en.inc
en = io.open(os.path.join(root, 'src/ui/languages/en.inc'), encoding='utf-8').read()
zh_b = open(os.path.join(root, 'src/ui/languages/zh.inc'), 'rb').read()
zh_s = zh_b.decode('gb2312')
en_keys = re.findall(r'LANG_TEXT\(\s*([A-Za-z0-9_]+)\s*,', en)
zh_keys = re.findall(r'LANG_TEXT\(\s*([A-Za-z0-9_]+)\s*,', zh_s)
print('en keys', len(en_keys), 'unique', len(set(en_keys)), '| zh keys', len(zh_keys), 'all in en:', set(zh_keys) <= set(en_keys))
vals = re.findall(r'LANG_TEXT\(\s*[A-Za-z0-9_]+\s*,\s*"((?:[^"\\]|\\.)*)"\s*\)', zh_s)
for v in vals:
    assert v.encode('gb2312'), v
print('zh.inc bytes', len(zh_b), 'all GB2312-valid')

# 3) glyph coverage for zh.inc chars in 13px full GB2312 (and 16/11 subset)
font = open(os.path.join(work, 'zhfont.bin'), 'rb').read()
sub = re.findall(r'static const uint16_t zh_sub\[ZH_NSUB\] = \{(.*?)\};',
                 io.open(os.path.join(root, 'src/zh_data.h'), encoding='utf-8').read(), re.S)[0]
subs = set(int(x, 16) for x in re.findall(r'0x([0-9A-Fa-f]{4})', sub))
chars = set()
for v in vals:
    b = v.encode('gb2312')
    i = 0
    while i < len(b):
        if b[i] >= 0xA1: chars |= {((b[i] << 8) | b[i+1])}; i += 2
        else: i += 1
missing = [c for c in chars if c not in subs]
print('zh.inc glyphs', len(chars), 'missing in 16/11 subset (fallback 13px):', len(missing),
      ''.join(chr(c) for c in sorted(missing)))

# 4) preserve checks
src = io.open(os.path.join(root, 'src/zh.c'), encoding='utf-8').read()
port = io.open(os.path.join(root, 'src/port.c'), encoding='utf-8').read()
flash = io.open(os.path.join(root, 'src/flash.c'), encoding='utf-8').read()
rf = io.open(os.path.join(root, 'src/rf.c'), encoding='utf-8').read()
print('preserved:', 'ZH_DEFAULT gate' if 'UI_LANG_ZH' in src else 'MISSING',
      '| z cmd' if "case 'z'" in port else '| NO z cmd',
      '| FLASH_FONT' if 'FLASH_FONT' in flash else '| NO FLASH_FONT',
      '| PR263 floor' if 'rf.floor' in rf else '| NO PR263')
