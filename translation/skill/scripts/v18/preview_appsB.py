# -*- coding: utf-8 -*-
"""Render the Apps grid (launcher.c scheme B: 44x44 tiles, 20px icons_small, f_small names) to PNG."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import preview_v18 as pv
from PIL import Image

C = pv
APPS = [
    ('DIGITAL', 17, 'purple'), ('SCOPE', 1, 'green'), ('SCAN', 2, 'red'),
    ('CONTACTS', 4, 'blue'), ('ZONES', 6, 'teal'), ('CHANNELS', 7, 'green'),
    ('RECENT', 5, 'orange'), ('APRS', 9, 'green'), ('SAT', 10, 'orange'),
]
DOCK = [('CALL', 20, 'green'), ('TEXT', 3, 'purple'), ('RADIO', 0, 'blue'), ('SETUP', 15, 'gray')]
COL = dict(purple=pv.C_PURPLE, green=pv.C_GREEN, red=pv.C_RED, blue=pv.C_BLUE, teal=pv.C_TEAL,
           orange=pv.C_ORANGE, gray=pv.C_GRAY)

def name(en):
    return pv.ZMAP.get(en, en)

def draw(theme='dark'):
    sc = pv.Screen(theme)
    pv.status_bar(sc)
    ring = pv.C_WHITE
    for i, (en, ic, co) in enumerate(APPS):
        k = i % 3
        cx = 37 + k * 73
        y = 27 + (i // 3) * 73
        sel = (i == 0)
        t = 3 if sel else 1
        c = COL[co]
        x0 = cx - 22
        sc.rrect(x0, y - 1, 44, 44, 12, ring if sel else sc.bg)
        sc.rrect(x0 + t, y - 1 + t, 44 - 2 * t, 44 - 2 * t, 12 - t, c)
        sc.icon(x0 + 12, y - 1 + 12, ic, c, c)
        nm = name(en)
        f = pv.FONTS['med'] if any(ord(ch) > 0x7F for ch in nm) else pv.FONTS['small']
        w = sc.text_w(f, nm)
        sc.text(f, cx - w // 2, y + 44, nm, sc.tx if sel else sc.dim)
    # docks
    sc.rrect(7, 261, 206, 46, 14, sc.group)
    for k, (en, ic, co) in enumerate(DOCK):
        cx = 30 + k * 160 // 3
        y = 266
        sc.rrect(cx - 19, y - 1, 38, 38, 10, sc.group)
        sc.rrect(cx - 19 + 1, y, 36, 36, 9, COL[co])
        sc.icon(cx - 19 + 9, y - 1 + 9, ic, COL[co], COL[co])
    for p in range(3):
        sc.rrect(pv.SAFE_W // 2 - 18 + p * 12 + 3, 250, 6, 6, 3, sc.tx if p == 0 else sc.sep)
    return sc.image()

im = draw('dark').resize((480, 640), Image.NEAREST)
out = os.path.join(HERE, 'appsB_preview.png')
im.save(out)
print('wrote', out, os.path.getsize(out), 'apps names:', [name(a[0]) for a in APPS], [name(d[0]) for d in DOCK])
