# -*- coding: utf-8 -*-
"""Print the expanded SRC list from v18's Makefile (run inside src/)."""
import re, sys

def getvar(name, text, plus=False):
    out, on = [], False
    for l in text.splitlines():
        if on:
            out.append(l.strip())
            on = l.rstrip().endswith('\\')
            continue
        pat = r'^' + name + r'\s*(\+=|=)(.*)$'
        m = re.match(pat, l)
        if m and (m.group(1) == '+=' if plus else m.group(1) == '='):
            out.append(m.group(2).strip())
            on = l.rstrip().endswith('\\')
    return ' '.join(x.rstrip('\\').strip() for x in out)

text = open('Makefile', encoding='utf-8').read()
ui = getvar('UI_SRC', text)
src = (getvar('SRC', text) + ' ' + getvar('SRC', text, True)).replace('$(UI_SRC)', ui)
src = src.split()
fast = getvar('FAST', text).split()
for f in fast:
    if f.endswith('.c') and f not in src:
        src.append(f)
if 'src/m17meta.c' not in src:
    src.append('src/m17meta.c')
print(' '.join(src))
