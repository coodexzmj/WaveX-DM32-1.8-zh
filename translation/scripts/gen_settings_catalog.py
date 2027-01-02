# -*- coding: utf-8 -*-
"""Generate the 1.8.1zh settings catalog for the pre-flash configuration page.

Parses the C sources directly so menu names, option lists, defaults, groups and
saved_t byte offsets always match the firmware that is embedded in the page.
"""
import io, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'v18m', 'src', 'src')
OUT = os.path.join(ROOT, 'work', 'settings_catalog.json')

def read(p, enc='utf-8'):
    return io.open(p, encoding=enc, errors='replace').read()

zh = dict(re.findall(r'LANG_TEXT\(\s*(\w+)\s*,\s*"([^"]*)"\s*\)', read(os.path.join(SRC, 'ui', 'languages', 'zh.inc'), 'gb2312')))
ph = read(os.path.join(SRC, 'ui', 'preferences.h'))
pc = read(os.path.join(SRC, 'ui', 'preferences.c'))
sv = read(os.path.join(SRC, 'ui', 'settings_view.c'))
lc = read(os.path.join(SRC, 'ui', 'launcher.c'))

FIX = {'APP_FM': 'FM 收音机', 'SETTINGS_FM': 'FM', 'VAL_HOTSPOT': '热点',
       'VAL_NMEA_OUT': 'NMEA 输出', 'VAL_PC_LINK': '电脑连接'}
def zh_of(key):
    key = key[4:] if key.startswith('TXT_') else key
    return zh.get(key, FIX.get(key, key))

# ---- enum order / ids ----
m = re.search(r'enum\s*\{\s*(SET_MODE[\s\S]*?)NSET\s*\}', ph)
enum_keys = re.findall(r'\b(SET_\w+)\b', m.group(1))
ids = {k: i for i, k in enumerate(enum_keys)}
assert len(enum_keys) == len(set(enum_keys)) and ids['SET_ROGERAPRS'] == len(enum_keys) - 1
NSET = len(enum_keys)

# ---- value tables ----
def split_top(s):
    out, cur, depth, q = [], [], 0, False
    for ch in s:
        if ch == '"':
            q = not q
        if not q:
            if ch == '(': depth += 1
            elif ch == ')': depth -= 1
            elif ch == ',' and depth == 0:
                out.append(''.join(cur).strip()); cur = []; continue
        cur.append(ch)
    if ''.join(cur).strip(): out.append(''.join(cur).strip())
    return [x for x in out if x]

tables = {}
for name, body in re.findall(r'static const ui_value_t\s+(v_\w+)\s*(?:\[[^\]]*\])?\s*=\s*\{([\s\S]*?)\};', pc):
    items = []
    for e in split_top(body):
        e = re.sub(r'/\*[\s\S]*?\*/|//[^\n]*', '', e).strip()
        if not e: continue
        mr = re.match(r'V_RAW\(\s*"([^"]*)"\s*\)', e)
        if mr: items.append(mr.group(1)); continue
        mt = re.match(r'V_TEXT\(\s*(\w+)\s*\)', e)
        if mt: items.append(zh_of(mt.group(1))); continue
        raise ValueError('unparsed value %r in %s' % (e, name))
    tables[name] = items

# dynamic CTCSS/DCS (209 entries) built from dcs_codes
dcs = re.search(r'dcs_codes\[104\]\s*=\s*\{([\s\S]*?)\};', pc).group(1)
codes = [int(x, 8) for x in re.findall(r'0[0-7]+|\d+', dcs)][:104]
assert len(codes) == 104
v_dcs = ['关'] + ['%03o%s' % (c, 'N' if i < 104 else 'I') for i in range(208) for c in [codes[i % 104]]]
tables['v_dcs'] = v_dcs

# key job value 0 shows the key's own built-in job (key_default_of)
kdef = dict(re.findall(r'case\s+(SET_\w+)\s*:\s*return\s+(TXT_\w+)\s*;', pc))
key_zero = {k: zh_of(v) for k, v in kdef.items()}
# cases with multiple labels (SET_P1K: case SET_P1K: case SET_P2K:) -> fill from the group line
for line in pc.splitlines():
    mm = re.search(r'case\s+(SET_\w+)(?:\s*:\s*case\s+(SET_\w+))*\s*:\s*return\s+(TXT_\w+)\s*;', line)
    if mm:
        for k in re.findall(r'SET_\w+', line.split(':return')[0]):
            key_zero[k] = zh_of(mm.group(3))

# ---- settings rows ----
row_re = re.compile(r'\[(SET_\w+)\]\s*=\s*\{\s*(TXT_\w+)\s*,[^,]+,[^,]+,\s*([^,]+),\s*(v_\w+|0)\s*,\s*(\d+)\s*\}')
rows = {}
for key, name_id, n_expr, vals, dflt in row_re.findall(pc):
    n = {'NTZ': 28, 'PORT_N': 6}.get(n_expr.strip(), None) or (25 if 'v_keyact' in n_expr else int(n_expr.strip()))
    values = tables.get(vals, [])[:n] if vals != '0' else []
    if vals == 'v_dcs': values = v_dcs
    if key in key_zero and values: values = [key_zero[key]] + values[1:]
    rows[key] = dict(id=ids[key], key=key, name=zh_of(name_id), n=n, **{'def': int(dflt), 'values': values})
# SET_HASHL has no editable row: # hold is hard-wired to the 3x3 quick-action picker
rows.setdefault('SET_HASHL', dict(id=ids['SET_HASHL'], key='SET_HASHL', name='# 长按（固定快捷指令九宫格）', n=0, **{'def': 0, 'values': []}))
assert set(rows) == set(enum_keys), (set(enum_keys) - set(rows), set(rows) - set(enum_keys))

# ---- saved_t byte offsets (mirrors slot() in preferences.c; x[] starts at 1861) ----
X = 1861
BITS = {'SET_BEEPLVL': (1906, 1, 2), 'SET_KISSF': (1906, 5, 1), 'SET_ZCARD': (1906, 6, 1)}
def offset_of(key, i):
    if key in BITS: return BITS[key]
    if i >= ids['SET_BOOTMEL']: return X + 184 + i - ids['SET_BOOTMEL'], 0, 8
    if i >= ids['SET_P1K']: return X + 173 + i - ids['SET_P1K'], 0, 8
    if i < 19: return 4 + i, 0, 8
    if i < 28: return X + 32 + i, 0, 8
    if i < 40: return X + 160 + i, 0, 8
    if i < 65: return X + 165 + i, 0, 8
    return X + 86 + i, 0, 8

for key, r in rows.items():
    off, bit, nb = offset_of(key, r['id'])
    r['off'] = off
    if nb != 8: r['bits'] = [bit, nb]

# ---- groups in the exact order of grp_rows[][18] (9 main modules) ----
grp_names = re.search(r'static const ui_text_id_t grp_name\[\]\s*=\s*\{([\s\S]*?)\};', sv).group(1)
groups_zh = [zh_of(x) for x in re.findall(r'TXT_\w+', grp_names)]
assert len(groups_zh) == 15
block = sv.split('static const int16_t grp_rows[][18] = {', 1)[1].split('#define NGRP 9', 1)[0]
raw_lines = [l.strip() for l in block.splitlines() if l.strip().startswith('{')]
assert len(raw_lines) == 16, len(raw_lines)
# raw_lines[1] is the #ifdef WAVEX_VOX branch, raw_lines[2] is the compiled #else branch
grows = [[] for _ in range(9)]
for gi, li in enumerate([0, 2, 3, 4, 5, 6, 7, 8, 9]):
    grows[gi] = re.findall(r'\b(SET_\w+)\b', raw_lines[li].split('//')[0])
# CTCSS / DCS are subpages opened from the FM group; keep them at the end of FM
sub = re.findall(r'\b(SET_\w+)\b', raw_lines[10].split('//')[0]) + re.findall(r'\b(SET_\w+)\b', raw_lines[11].split('//')[0])
grows[1] += [k for k in sub if k not in grows[1]] + ['SET_VOX']
sub_keys = set(sub)
# # hold is hard-wired to the 3x3 quick-action picker: show it right after SET_HASHK
grows[6].append('SET_HASHL')
for r in rows.values():
    r['group'] = next((i for i, g in enumerate(grows) if r['key'] in g), -1)
    if r['key'] in sub_keys: r['sub'] = 'FM 子页'
    if r['key'] == 'SET_VOX': r['inactive'] = True
assert all(r['group'] >= 0 for r in rows.values() if r['n'] > 0), [k for k, r in rows.items() if r['n'] > 0 and r['group'] < 0]
for gi, g in enumerate(grows):
    for oi, k in enumerate(g):
        if k in rows and rows[k]['group'] < 0:
            rows[k]['group'] = gi
            rows[k]['order'] = oi

# ---- extras: language, home icons mask, dock slots, trim tenths ----
apps = re.search(r'static const app_t apps\[\]\s*=\s*\{([\s\S]*?)\};', lc).group(1)
app_names = [zh_of(x) for x in re.findall(r'TXT_\w+', apps)]
assert len(app_names) == 9, app_names
dockc = re.search(r'static const app_t dock_cands\[\]\s*=\s*\{([\s\S]*?)\};', lc).group(1)
dock_names = [zh_of(x) for x in re.findall(r'TXT_\w+', dockc)]
dock0 = re.search(r'static const app_t dock0\[\]\s*=\s*\{([\s\S]*?)\};', lc).group(1)
dock_defaults = [zh_of(x) for x in re.findall(r'TXT_\w+', dock0)]
assert len(dock_defaults) == 4

extras = dict(
    language=dict(name='界面语言', off=2011, bits=[5, 3], values=['随固件默认', 'English', '简体中文'],
                  group=3, order=grows[3].index('SET_HOMEICON') + 2.5, **{'def': 0}),
    home_icons=dict(name='主页图标', off=2039, bits=[0, 9], names=app_names,
                    group=3, order=grows[3].index('SET_HOMEICON') + 0.5, **{'def': 0}),
    dock_slots=dict(name='底部菜单', off=2041, count=4, names=dock_defaults + dock_names,
                    group=3, order=grows[3].index('SET_DOCKC') + 0.5, **{'def': [0, 1, 2, 3]}),
    trim_tenths=dict(name='频偏微调 (0.1 ppm)', off=1911, bits=[0, 5], signed=True,
                     group=5, order=grows[5].index('SET_TRIM') + 0.5, **{'def': 0}),
)
# Every menu item (settings rows + saved-area extras) ordered by module and by the radio's own row order
items = [[] for _ in range(9)]
for gi, g in enumerate(grows):
    for oi, k in enumerate(g):
        if k in rows: items[gi].append((oi, 'set', k))
for ek, e in extras.items():
    items[e['group']].append((e['order'], 'extra', ek))
module_items = [[dict(kind=k, key=key) for _, k, key in sorted(g)] for g in items]

radio_default_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'radio_default.json')
if not os.path.exists(radio_default_path):
    radio_default_path = os.path.join(ROOT, 'work', 'radio_default.json')
radio_default = json.load(io.open(radio_default_path, encoding='utf-8')) if os.path.exists(radio_default_path) else {}

catalog = dict(
    version='1.8.1zh', size=2120, nset=NSET,
    groups=groups_zh[:9], group_rows=grows, module_items=module_items,
    rows=[rows[k] for k in enum_keys],
    extras=extras, radio_default=radio_default,
)
with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    json.dump(catalog, f, ensure_ascii=False, separators=(',', ':'))
print('wrote', OUT, os.path.getsize(OUT), 'bytes')
print('NSET', NSET, 'groups', groups_zh[:9])
print('rows with values', sum(1 for r in catalog['rows'] if r['n'] > 0), 'total options', sum(len(r['values']) for r in catalog['rows']))
print('app names', app_names)
print('dock cands', len(dock_names), 'defaults', dock_defaults)
