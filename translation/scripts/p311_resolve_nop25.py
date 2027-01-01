# -*- coding: utf-8 -*-
import io, os, shutil, re

nop = r'C:/Users/Zhang minjun/WorkBuddy/2026-12-11-20-58-37/work_pr311/base_nop25'
m = r'C:/Users/Zhang minjun/WorkBuddy/2026-12-11-20-58-37/dm32-wavex-zh/v18m/src'

def rd(p): return io.open(os.path.join(nop, p), encoding='utf-8', newline='').read()
def wr(p, s): io.open(os.path.join(nop, p), 'w', encoding='utf-8', newline='').write(s)

def resolve(path, picks, transforms=None):
    lines = rd(path).splitlines(True)
    out, i, n = [], 0, 0
    while i < len(lines):
        if lines[i].startswith('<<<<<<<'):
            j = i + 1
            ours = []
            while not lines[j].startswith('======='): ours.append(lines[j]); j += 1
            sep = j + 1
            theirs = []
            while not lines[sep].startswith('>>>>>>>'): theirs.append(lines[sep]); sep += 1
            ch = ''.join(ours if picks[n] == 'ours' else theirs)
            if transforms and n in transforms: ch = transforms[n](ch)
            out.append(ch); i = sep + 1; n += 1
        else:
            out.append(lines[i]); i += 1
    assert n == len(picks), (path, n, len(picks))
    wr(path, ''.join(out))
    print('resolved', path, n)

gfx_t = lambda s: s.replace('find(f, (char)cp)', 'find(f, cp)')
resolve('src/gfx.c', ['ours', 'ours', 'ours'], {0: gfx_t, 1: gfx_t, 2: gfx_t})

diag = lambda s: (s.replace('put_s(t, "Signal ")', 'put_s(t, ui_tr(TXT_DIAG_SIGNAL))')
                   .replace('put_s(p, "  quiet ")', 'put_s(p, ui_tr(TXT_DIAG_QUIET))')
                   .replace('put_s(p, "  raw ")', 'put_s(p, ui_tr(TXT_DIAG_RAW))'))
resolve('src/ui/diagnostics.c', ['ours'], {0: diag})

def la0(k): return '#include "zh.h"\n#include "language.h"\n'
def la1(k):
    return ('\tconst char *name = ui_tr(APP(i).name_id);\n'
            '\tconst font_t *nf = (unsigned char)name[0] >= 0x80 ? &f_med : &f_small;\t// Chinese names one size up; APRS / CB / FM stay small\n'
            '\tgfx_text_box(nf, cx - 36, y + 44, 73, nf->h, 36 - gfx_text_w(nf, name) / 2, 0, name, sel ? C_TEXT : C_DIM, under);\n')
resolve('src/ui/launcher.c', ['ours', 'ours'], {0: la0, 1: la1})

# Sync identical framework files from the P25 build
same = [
    'src/gfx.c', 'src/gfx.h', 'src/fonts.h', 'src/zh.c', 'src/zh.h', 'src/zh_data.h',
    'src/port.c', 'src/ui/diagnostics.c', 'src/ui/launcher.c',
    'src/ui/language.c', 'src/ui/language.h', 'src/ui/settings_view.c', 'src/ui/clock.c',
    'src/ui/languages/en.inc', 'src/ui/languages/zh.inc',
]
for f in same:
    shutil.copyfile(os.path.join(m, f), os.path.join(nop, f))
print('synced', len(same), 'files from v18m')
