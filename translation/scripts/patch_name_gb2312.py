# -*- coding: utf-8 -*-
"""Allow GB2312 bytes (>= 0xA1) through firmware name decoding.

chans.c / contacts.c replace every non-ASCII byte in flash-stored names with '?'
before our gfx zh layer ever sees them, so a CPS-written Chinese channel name
shows as four question marks. Keep bytes >= 0xA1 (GB2312 lead/trail range);
0xFF padding and other control bytes still become '?'.
"""
import glob, io, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PAT = re.compile(r"([A-Za-z_]\w*(?:\[[^\]]+\])?) >= 32 && \1 < 127 \? \1 : '\?'")

def fix(path):
    s = io.open(path, encoding='utf-8', newline='').read()
    out, n = PAT.subn(lambda m: "((%s >= 32 && %s < 127) || %s >= 0xA1 ? %s : '?')" % ((m.group(1),) * 4), s)
    if n:
        io.open(path, 'w', encoding='utf-8', newline='').write(out)
    print(os.path.relpath(path, ROOT), '->', n, 'sites')

for tree in ('v18m', 'v18nm'):
    for fn in ('chans.c', 'contacts.c'):
        fix(os.path.join(ROOT, tree, 'src', 'src', fn))
