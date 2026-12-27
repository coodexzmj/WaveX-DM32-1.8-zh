# -*- coding: utf-8 -*-
"""Merge work/zh_pairs_batch17.tsv into work/zh_pairs.tsv (add-only, skips existing keys and duplicates).
Also reports keys not found in the v17 sources, and estimates the new glyph count."""
import io, os, glob, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'v17', 'src', 'src')

base = []
seen = set()
for l in io.open(os.path.join(HERE, 'zh_pairs.tsv'), encoding='utf-8'):
    l = l.rstrip('\n')
    if '\t' not in l:
        continue
    en, zh = l.split('\t', 1)
    if en in seen:
        continue
    seen.add(en)
    base.append((en, zh))

# all string literals in the v17 sources (rough check that a key is really used)
src_all = ''
for p in glob.glob(os.path.join(SRC, '*.c')) + glob.glob(os.path.join(SRC, '*.h')) + glob.glob(os.path.join(SRC, '*.inc')):
    src_all += io.open(p, encoding='utf-8', errors='replace').read()

batch = []
for l in io.open(os.path.join(HERE, 'zh_pairs_batch17.tsv'), encoding='utf-8'):
    l = l.rstrip('\n')
    if '\t' not in l:
        continue
    en, zh = l.split('\t', 1)
    if not en or not zh:
        continue
    batch.append((en, zh))

add, dup_in_batch, already, notfound = [], set(), [], []
for en, zh in batch:
    if en in seen or en in dup_in_batch:
        already.append(en)
        continue
    dup_in_batch.add(en)
    # quoted literal present?
    if ('"' + en.replace('\\', '\\\\').replace('"', '\\"') + '"') not in src_all and (en + '\\n') not in src_all:
        notfound.append(en)
    add.append((en, zh))

chars_old = {c for _, zh in base for c in zh if ord(c) > 0x7F}
chars_new = {c for _, zh in add for c in zh if ord(c) > 0x7F}
new_glyphs = chars_new - chars_old
chars_all = chars_old | chars_new
print('base pairs', len(base), 'batch', len(batch), 'add', len(add), 'skipped dup', len(already))
print('new glyphs', len(new_glyphs), 'total glyphs', len(chars_all))
print('not found in source (%d):' % len(notfound))
for s in notfound:
    print('  ', repr(s))

# rewrite sorted by en bytes, dedupe
allp = base + add
allp.sort(key=lambda p: p[0].encode('utf-8'))
with io.open(os.path.join(HERE, 'zh_pairs.tsv'), 'w', encoding='utf-8', newline='\n') as f:
    for en, zh in allp:
        f.write(en + '\t' + zh + '\n')
print('wrote zh_pairs.tsv with', len(allp), 'pairs')
# rough size estimate for 2bpp: glyph 36+60+95=191 +2 cp; pair ~8 + en+1 + zh*3?  zh utf-8 bytes +1
g = 191 * len(chars_all) + 2 * len(chars_all)
p = sum(8 + len(en.encode()) + 1 + len(zh.encode()) + 1 for en, zh in allp)
print('rough rodata: pairs %d B, glyphs %d B, total %d B' % (p, g, p + g))
