# -*- coding: utf-8 -*-
import io, os, re

base = os.path.dirname(os.path.abspath(__file__)) + '/base'
def rd(p): return io.open(os.path.join(base, p), encoding='utf-8', newline='').read()
def wr(p, s): io.open(os.path.join(base, p), 'w', encoding='utf-8', newline='').write(s)

def resolve(path, pick, transforms=None):
    s = rd(path)
    out = []
    lines = s.splitlines(True)
    i = 0
    n = 0
    while i < len(lines):
        if lines[i].startswith('<<<<<<<'):
            j = i + 1
            ours = []
            while not lines[j].startswith('======='):
                ours.append(lines[j]); j += 1
            sep = j + 1
            theirs = []
            while not lines[sep].startswith('>>>>>>>'):
                theirs.append(lines[sep]); sep += 1
            chosen = ''.join(ours if pick[n] == 'ours' else theirs)
            if transforms and n in transforms:
                chosen = transforms[n](chosen)
            out.append(chosen)
            i = sep + 1
            n += 1
        else:
            out.append(lines[i]); i += 1
    assert n == len(pick), (path, n, len(pick))
    assert '<<<<<<<' not in ''.join(out), path
    wr(path, ''.join(out))
    print('resolved', path, n, 'hunks')

# 1) Makefile: keep our sim line (with p25p2), add #311's localization-test + PHONY
mk = rd('Makefile')
mk = re.sub(r'^\.PHONY: (.*)$', r'.PHONY: \1 localization-test', mk, flags=re.M)
wr('Makefile', mk)
resolve('Makefile', ['ours'])

# 2) gfx.c: our three ZH hooks, with uint16_t glyph_t ch -> find(f, cp)
def gfx_t(s):
    return s.replace('find(f, (char)cp)', 'find(f, cp)')
resolve('src/gfx.c', ['ours', 'ours', 'ours'], {0: gfx_t, 1: gfx_t, 2: gfx_t})

# 3) channel_views.c: our enum + their keyed ef_label (+ TXT_TRUNK); their keyed cases + our EF_TRUNK
def cv0(k):
    k = k.replace('static const char *const ef_label[EF_N] = {', 'static const ui_text_id_t ef_label[EF_N] = {')
    k = k.rstrip()
    assert k.endswith('"Trunk" };')
    k = k[:-len('"Trunk" };')] + 'TXT_TRUNK };'
    return k + '\n'
def cv1(k):
    k = k.replace('\tcase EF_M17REF:', '\tcase EF_TRUNK: put_s(b, chm_trunk(&ed_c) ? ui_tr(TXT_TRUNK_ON_CTRL) : ui_tr(TXT_VAL_OFF)); break;\n\tcase EF_M17REF:', 1)
    return k
resolve('src/ui/channel_views.c', ['ours', 'theirs'], {0: cv0, 1: cv1})

# 4) contacts_view.c: theirs
resolve('src/ui/contacts_view.c', ['theirs'])

# 5) diagnostics.c: our PR263 rf.floor logic, with #311 keys
def diag(k):
    k = k.replace('put_s(t, "Signal ")', 'put_s(t, ui_tr(TXT_DIAG_SIGNAL))')
    k = k.replace('put_s(p, "  quiet ")', 'put_s(p, ui_tr(TXT_DIAG_QUIET))')
    k = k.replace('put_s(p, "  raw ")', 'put_s(p, ui_tr(TXT_DIAG_RAW))')
    return k
resolve('src/ui/diagnostics.c', ['ours'], {0: diag})

# 6) home.c: our PR262 trunking block + their utf8_prefix_len + keyed AM strings
def home(k):
    k = k.replace('strncpy(l, t, sizeof l - 1); l[sizeof l - 1] = 0;',
                  'int n = utf8_prefix_len(t, (int)sizeof l - 1); memcpy(l, t, n); l[n] = 0;')
    k = k.replace('rv.hz < 30000000 ? "AM  CB, RX only" : rv.hz >= 108000000 && rv.hz < 137000000 ? "AM air band" : "AM  RX only"',
                  'rv.hz < 30000000 ? ui_tr(TXT_HOME_AM_CB_RX) : rv.hz >= 108000000 && rv.hz < 137000000 ? ui_tr(TXT_HOME_AM_AIR) : ui_tr(TXT_HOME_AM_RX)')
    return k
resolve('src/ui/home.c', ['ours'], {0: home})

# 7) launcher.c: include both, use name = ui_tr(APP(i).name_id), keep our Plan B layout
def la0(k):
    return '#include "zh.h"\n#include "language.h"\n'
def la1(k):
    return ('\tconst char *name = ui_tr(APP(i).name_id);\n'
            '\tconst font_t *nf = (unsigned char)name[0] >= 0x80 ? &f_med : &f_small;\t// Chinese names one size up; APRS / CB / FM stay small\n'
            '\tgfx_text_box(nf, cx - 36, y + 44, 73, nf->h, 36 - gfx_text_w(nf, name) / 2, 0, name, sel ? C_TEXT : C_DIM, under);\n')
resolve('src/ui/launcher.c', ['ours', 'ours'], {0: la0, 1: la1})

# 8) monitors.c: our PR262 P2 + enc, either keyed via TXT_P25_ENC_SHORT
def mon(k):
    return '\t\tif (p25_log[i].p2) p = put_s(p, "  P2");\n\t\tif (p25_log[i].enc) p = put_s(p, ui_tr(TXT_P25_ENC_SHORT));\n'
resolve('src/ui/monitors.c', ['ours'], {0: mon})

# add our own keys to en.inc (English canonical values), no duplicates
en = rd('src/ui/languages/en.inc')
extra = [
    ('TRUNK', 'Trunk'),
    ('TRUNK_ON_CTRL', 'On (control ch.)'),
    ('HOME_TRUNK_NO_LOCK', 'NO LOCK'),
    ('HOME_TRUNK_WEAK', 'WEAK  '),
    ('HOME_TRUNK_LOCK', 'LOCK  '),
    ('HOME_TRUNK_PH1', 'PH 1  '),
    ('HOME_TRUNK_PH2', 'PH 2  '),
]
vals = set(m.group(1) for m in re.finditer(r'LANG_TEXT\(\s*([A-Za-z0-9_]+)\s*,', en))
add = ''.join('LANG_TEXT(%s, "%s")\n' % (k, v) for k, v in extra if k not in vals)
en = en.rstrip('\n') + '\n' + add
wr('src/ui/languages/en.inc', en)
print('en.inc added', add.count('LANG_TEXT('), 'keys; total', en.count('LANG_TEXT('))
