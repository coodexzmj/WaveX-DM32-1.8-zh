# -*- coding: utf-8 -*-
import io, os, re

root = r'C:/Users/Zhang minjun/WorkBuddy/2026-12-11-20-58-37/dm32-wavex-zh/v18m/src'
def rd(p): return io.open(os.path.join(root, p), encoding='utf-8', newline='').read()
def wr(p, s): io.open(os.path.join(root, p), 'w', encoding='utf-8', newline='').write(s)

# 1) gfx.c: utf8_next unused in our GB2312 hook path -> mark unused
p = 'src/gfx.c'; s = rd(p)
s = s.replace('static uint32_t utf8_next(const char **s)', 'static uint32_t __attribute__((unused)) utf8_next(const char **s)', 1)
wr(p, s)

# 2) launcher.c: single name/nf before the loop; delete leftover f_tiny name box
p = 'src/ui/launcher.c'; s = rd(p)
old = '\tconst font_t *nf = (unsigned char)zh_tr(APP(i).name)[0] >= 0x80 ? &f_med : &f_small;\t// Chinese names one size up; APRS / CB / FM stay small\n'
assert s.count(old) == 1
s = s.replace(old, '', 1)
old2 = '\tconst uint8_t *m = icons_small[APP(i).icon];'
assert s.count(old2) == 1
s = s.replace(old2, '\tconst char *name = ui_tr(APP(i).name_id);\n\tconst font_t *nf = (unsigned char)name[0] >= 0x80 ? &f_med : &f_small;\t// Chinese names one size up; APRS / CB / FM stay small\n' + old2, 1)
old3 = '\tconst char *name = ui_tr(APP(i).name_id);\n\tconst font_t *nf = (unsigned char)name[0] >= 0x80 ? &f_med : &f_small;\t// Chinese names one size up; APRS / CB / FM stay small\n\tgfx_text_box(nf, cx - 36, y + 44, 73, nf->h, 36 - gfx_text_w(nf, name) / 2, 0, name, sel ? C_TEXT : C_DIM, under);\n\n\tgfx_text_box(\n    \t&f_tiny, cx - 36, y + 54, 73, f_tiny.h,\n    \t36 - gfx_text_w(&f_tiny, name) / 2,\n    \t0, name, sel ? C_TEXT : C_DIM, under\n\t);\n'
assert s.count(old3) == 1, 'old3'
s = s.replace(old3, '\tgfx_text_box(nf, cx - 36, y + 44, 73, nf->h, 36 - gfx_text_w(nf, name) / 2, 0, name, sel ? C_TEXT : C_DIM, under);\n', 1)
wr(p, s)

# 3) channel_views.c: keyed ef_label from PR311 + TXT_TRUNK
p = 'src/ui/channel_views.c'; s = rd(p)
m = re.search(r'(?m)^static const ui_text_id_t ef_label\[EF_N\] = \{.*?\n', s, re.S)
assert m
new = ('static const ui_text_id_t ef_label[EF_N] = { TXT_UI_NAME, TXT_PREF_RTONE, TXT_PREF_TONE, TXT_PREF_MODE, TXT_CH_WIDTH, TXT_CH_RX_TONE, TXT_CH_TX_TONE, TXT_PREF_TG, TXT_PREF_CC,\n'
       '\tTXT_PREF_TS, TXT_UI_CALL_LABEL, TXT_CH_RX_LIST, TXT_PREF_SQ, TXT_CH_POWER, TXT_VAL_SCAN,\n'
       '\tTXT_CH_MY_ID, TXT_CT_TECH_NAC, TXT_CT_TECH_TX_NAC, TXT_CH_HEAR, TXT_CT_TECH_RAN, TXT_CT_TECH_TX_RAN, TXT_PREF_CC, TXT_CT_TECH_DG_ID_TX, TXT_CT_TECH_DG_ID_RX, TXT_CH_ROOM,\n'
       '\tTXT_CT_TECH_CAN, TXT_CH_HEAR, TXT_QV_TALK_TO, TXT_CH_REFLECTOR, TXT_CH_MODULE, TXT_CH_ROUTE, TXT_QV_REPEATER, TXT_CH_UR, TXT_CH_REFLECTOR, TXT_CH_REF_NUMBER, TXT_CH_REF_MODULE, TXT_CH_VOICE, TXT_TRUNK };\n')
s = s[:m.start()] + new + s[m.end():]
wr(p, s)

# 4) clock.c & settings_view.c: UI_LANG_HU -> UI_LANG_ZH, Chinese date and language label
p = 'src/ui/clock.c'; s = rd(p)
old = ('    if (ui_language_get() == UI_LANG_HU) {\n'
       '        p = put_u(p, (uint32_t)year, 4, \'0\'); p = put_s(p, ". ");\n'
       '        p = put_s(p, ui_tr(mon[(month + 11) % 12])); *p++ = \' \';\n'
       '        p = put_u(p, (uint32_t)day, 1, \' \'); return put_s(p, ".");\n'
       '    }\n')
new = ('    if (ui_language_get() == UI_LANG_ZH) {\n'
       '        p = put_u(p, (uint32_t)year, 4, \'0\'); p = put_s(p, ui_tr(TXT_CLOCK_DATE_Y));\n'
       '        p = put_u(p, (uint32_t)month, 1, \' \'); p = put_s(p, ui_tr(TXT_CLOCK_DATE_M));\n'
       '        p = put_u(p, (uint32_t)day, 1, \' \'); return put_s(p, ui_tr(TXT_CLOCK_DATE_D));\n'
       '    }\n')
assert old in s
s = s.replace(old, new, 1)
old2 = ('            if (ui_language_get() == UI_LANG_HU) {\n'
        '                p = clock_date_text(p, 2000 + clock.year, clock.month, clock.day);\n'
        '                p = put_s(p, ", "); p = put_s(p, weekday);\n'
        '            } else {\n'
        '                p = put_s(p, weekday); *p++ = \' \';\n'
        '                p = clock_date_text(p, 2000 + clock.year, clock.month, clock.day);\n'
        '            }\n')
new2 = ('            if (ui_language_get() == UI_LANG_ZH) {\n'
        '                p = put_s(p, weekday); *p++ = \' \';\n'
        '                p = clock_date_text(p, 2000 + clock.year, clock.month, clock.day);\n'
        '            } else {\n'
        '                p = put_s(p, weekday); *p++ = \' \';\n'
        '                p = clock_date_text(p, 2000 + clock.year, clock.month, clock.day);\n'
        '            }\n')
assert old2 in s
s = s.replace(old2, new2, 1)
wr(p, s)

p = 'src/ui/settings_view.c'; s = rd(p)
s = s.replace('[UI_LANG_HU] = "Magyar"', '[UI_LANG_ZH] = ui_tr(TXT_LANG_ZH_NAME)', 1)
wr(p, s)

# 5) add the 5 new keys to en.inc and zh.inc (GB2312)
p = 'src/ui/languages/en.inc'; s = rd(p)
extra = ('LANG_TEXT(CLOCK_DATE_Y, "年")\n'
         'LANG_TEXT(CLOCK_DATE_M, "月")\n'
         'LANG_TEXT(CLOCK_DATE_D, "日")\n'
         'LANG_TEXT(LANG_ZH_NAME, "简体中文")\n')
if 'LANG_TEXT(CLOCK_DATE_Y,' not in s:
    s = s.rstrip('\n') + '\n' + extra
wr(p, s)
p = 'src/ui/languages/zh.inc'
s = io.open(os.path.join(root, p), encoding='gb2312', newline='').read()
if 'LANG_TEXT(CLOCK_DATE_Y,' not in s:
    s = s.rstrip('\n') + '\n' + extra
io.open(os.path.join(root, p), 'w', encoding='gb2312', newline='').write(s)
print('fixed')
