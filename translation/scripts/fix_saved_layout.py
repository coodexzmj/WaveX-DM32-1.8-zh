# -*- coding: utf-8 -*-
"""Move 1.8.1zh-added settings off upstream slots to the truly free x[173..187] range.

Upstream slot() already uses x[188..199] (rows 28..39), x[200..204] (PIN) and
x[205..229] (rows 40..64); the previous x[188..196]/x[205..210] layout collided
with them and caused settings to overwrite one another.
"""
import io, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPL = [
    ('i >= SET_BOOTMEL ? &saved.x[195 + i - SET_BOOTMEL]',
     'i >= SET_BOOTMEL ? &saved.x[184 + i - SET_BOOTMEL]'),
    ('i >= SET_P1K ? &saved.x[188 + i - SET_P1K]',
     'i >= SET_P1K ? &saved.x[173 + i - SET_P1K]'),
    ('uint8_t m = saved.x[195] % 5;', 'uint8_t m = saved.x[184] % 5;'),
    ('xbits_set(205, 0, 9, user_hide)', 'xbits_set(178, 0, 9, user_hide)'),
    ('xbits(205, 0, 9)', 'xbits(178, 0, 9)'),
    ('saved.x[207 + k]', 'saved.x[180 + k]'),
    ('// (x[195])', '// (x[184])'),
    ("// (x[196]; the status text is the APRS settings')", "// (x[185]; the status text is the APRS settings')"),
    ('the boot melody\'s kept byte (saved.x[195])', 'the boot melody\'s kept byte (saved.x[184])'),
    ('(kept at saved.x[195])', '(kept at saved.x[184])'),
    ('kept at x[188..193], slot()); 1.8.1zh new: the home icons (folder row), the dock (folder row), the boot melody (x[195]) and the APRS status sent when a transmission ends (x[196])',
     'kept at x[173..177], slot()); 1.8.1zh new: the home icons mask (x[178..179]), the dock slots (x[180..183]), the boot melody (x[184]) and the APRS status sent when a transmission ends (x[185])'),
    ('// 1.8.1zh: the six key-job rows at x[188..193] (x[194]: the APRS beacon\'s last mode); the new rows at x[195..196]; where row i is kept (x[64..121] are taken)',
     '// 1.8.1zh: the five key-job rows at x[173..177] (x[178..179]: icons mask, x[180..183]: dock, x[184]: boot melody, x[185]: roger APRS); where row i is kept (x[64..121] are taken)'),
    ('// saved.x[207..210] as index + 1, 0 the built-in one; the home icons\' hide mask at saved.x[205..206] (x[197..201]\n// were taken by the PIN at x[200..204] and old bytes)',
     '// saved.x[180..183] as index + 1, 0 the built-in one; the home icons\' hide mask at saved.x[178..179]\n// (x[173..187] were the only free contiguous bytes left by upstream slot(), PIN and the legacy waypoints)'),
    ('kept in saved.x[205..210]', 'kept in saved.x[178..183]'),
    ('// SET_BOOTMEL and SET_ROGERAPRS at x[195..196], free bytes)',
     '// SET_BOOTMEL and SET_ROGERAPRS at x[184..185], free bytes)'),
]

files = []
for tree in ('v18m', 'v18nm'):
    src = os.path.join(ROOT, tree, 'src', 'src')
    for rel in ('ui/preferences.c', 'ui/preferences.h', 'ui/launcher.c', 'boot.c'):
        files.append(os.path.join(src, rel))

for p in files:
    s = io.open(p, encoding='utf-8').read()
    orig = s
    for a, b in REPL:
        s = s.replace(a, b)
    if s != orig:
        io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
        print('patched', os.path.relpath(p, ROOT))
    assert 'x[195]' not in s and 'x[207 + k]' not in s and 'xbits(205' not in s, p
print('done')
