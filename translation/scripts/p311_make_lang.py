# -*- coding: utf-8 -*-
import io, os, re

root = r'C:/Users/Zhang minjun/WorkBuddy/2026-12-11-20-58-37/work_pr311/base'
work = r'C:/Users/Zhang minjun/WorkBuddy/2026-12-11-20-58-37/dm32-wavex-zh/work'

pairs = {}
for line in io.open(os.path.join(work, 'zh_pairs_v18.tsv'), encoding='utf-8'):
    line = line.rstrip('\n')
    if '\t' in line:
        en, zh = line.split('\t', 1)
        pairs[en] = zh

en = io.open(os.path.join(root, 'src/ui/languages/en.inc'), encoding='utf-8').read()
keys = re.findall(r'LANG_TEXT\(\s*([A-Za-z0-9_]+)\s*,\s*"((?:[^"\\]|\\.)*)"\s*\)', en)
print('en.inc keys', len(keys))

out = ['// Simplified Chinese (GB2312) for #311 key-based localization.',
       '// Keys absent here fall back to English via ui_tr().',
       '// Generated from work/zh_pairs_v18.tsv; glyphs live in the external WXGF pack at 0x748000.']
hit = 0
bad = []
for key, val in keys:
    zh = pairs.get(val)
    if zh is None:
        continue
    try:
        zh.encode('gb2312')
    except UnicodeEncodeError as e:
        bad.append((key, zh))
        continue
    out.append('LANG_TEXT(%-44s, "%s")' % (key, zh))
    hit += 1
path = os.path.join(root, 'src/ui/languages/zh.inc')
io.open(path, 'w', encoding='gb2312', newline='\n').write('\n'.join(out) + '\n')
print('zh.inc translated', hit, 'non-GB2312 skipped', len(bad))
if bad:
    print('bad:', bad[:10])

# language.h: EN + ZH
lh = os.path.join(root, 'src/ui/language.h')
s = io.open(lh, encoding='utf-8').read()
s = s.replace('    UI_LANG_HU,\n', '    UI_LANG_ZH,\n')
io.open(lh, 'w', encoding='utf-8', newline='\n').write(s)

# language.c: chinese instead of hungarian
lc = os.path.join(root, 'src/ui/language.c')
s = io.open(lc, encoding='utf-8').read()
s = s.replace('// Hungarian translations\nstatic const char *const hungarian[TXT_COUNT] = {\n#define LANG_TEXT(key, value) [TXT_##key] = value,\n#include "languages/hu.inc"\n#undef LANG_TEXT\n};',
              '// Simplified Chinese translations (GB2312, external glyph pack)\nstatic const char *const chinese[TXT_COUNT] = {\n#define LANG_TEXT(key, value) [TXT_##key] = value,\n#include "languages/zh.inc"\n#undef LANG_TEXT\n};')
s = s.replace('    if (ui_language_get() == UI_LANG_HU)\n        text = hungarian[id];\n    else\n        text = english[id];',
              '    if (ui_language_get() == UI_LANG_ZH)\n        text = chinese[id];\n    else\n        text = english[id];')
assert 'hungarian' not in s and 'UI_LANG_HU' not in s, 'language.c leftovers'
io.open(lc, 'w', encoding='utf-8', newline='\n').write(s)
print('language.h/.c updated')

# zh.c: gate zh_tr on UI_LANG_ZH (English mode must not translate legacy strings)
zc = os.path.join(root, 'src/zh.c')
s = io.open(zc, encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in s else '\n'
s = s.replace('#include "flash.h"', '#include "flash.h"\n#include "ui/language.h"'.replace('\n', nl), 1)
old = 'const char *zh_tr(const char *en)\n{\n\tif (!zh_ready()) return en;'
new = 'const char *zh_tr(const char *en)\n{\n\tif (ui_language_get() != UI_LANG_ZH || !zh_ready()) return en;'
assert old.replace('\n', nl) in s
s = s.replace(old.replace('\n', nl), new.replace('\n', nl), 1)
io.open(zc, 'w', encoding='utf-8', newline='').write(s)
print('zh.c gated')
