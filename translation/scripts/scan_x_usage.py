# -*- coding: utf-8 -*-
"""Map every saved.x[] byte used by firmware (literal refs, xbits ranges, slot() rows)."""
import io, os, re, glob
SRC = r"C:/Users/Zhang minjun/WorkBuddy/2027-01-01-17-21-36/wavex-v19/v18m/src/src"
X = 1861
use = {i: [] for i in range(255)}
files = glob.glob(SRC + '/**/*.[ch]', recursive=True)
for p in files:
    if '/build/' in p: continue
    rel = os.path.relpath(p, SRC)
    s = io.open(p, encoding='utf-8', errors='replace').read()
    for i, line in enumerate(s.splitlines(), 1):
        if line.strip().startswith('//'): continue
        for m in re.finditer(r'saved\.x\[(\d+)\]', line):
            use[int(m.group(1))].append('%s:%d' % (rel, i))
        for m in re.finditer(r'xbits(?:_set)?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)', line):
            at, b, n = int(m.group(1)), int(m.group(2)), int(m.group(3))
            for k in range(at, at + (b + n + 7) // 8):
                if k < 255: use[k].append('%s:%d xbits(%d,%d,%d)' % (rel, i, at, b, n))

# slot() rows (mirrors preferences.c)
ph = io.open(SRC + '/ui/preferences.h', encoding='utf-8').read()
keys = re.findall(r'\b(SET_\w+)\b', re.search(r'enum\s*\{\s*(SET_MODE[\s\S]*?)NSET\s*\}', ph).group(1))
def slot_x(i):
    if i == 84: return None  # SET_BEEPLVL
    if i == 85: return None  # SET_KISSF
    if i == 86: return None  # SET_ZCARD
    if i >= 95: return 184 + i - 95
    if i >= 87: return 173 + i - 87
    if i < 19: return None
    if i < 28: return 32 + i
    if i < 40: return 160 + i
    if i < 65: return 165 + i
    return 86 + i
for i, k in enumerate(keys):
    x = slot_x(i)
    if x is not None and 0 <= x < 255:
        use[x].append('slot(%d)=%s' % (i, k))

print('=== x[180..254] usage ===')
for i in range(180, 255):
    u = sorted(set(use[i]))
    print('x[%3d] off=%4d : %s' % (i, X + i, '; '.join(u) if u else 'FREE'))
print('=== free runs ===')
run = []
for i in range(255):
    if not use[i]: run.append(i)
    else:
        if run: print('x[%d..%d] off=%d..%d (%d bytes)' % (run[0], run[-1], X+run[0], X+run[-1], len(run)))
        run = []
if run: print('x[%d..%d] off=%d..%d (%d bytes)' % (run[0], run[-1], X+run[0], X+run[-1], len(run)))
