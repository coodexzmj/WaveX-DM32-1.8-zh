# -*- coding: utf-8 -*-
import io, re
roots = [r'C:/Users/Zhang minjun/WorkBuddy/2026-12-11-20-58-37/dm32-wavex-zh/v18m/src',
         r'C:/Users/Zhang minjun/WorkBuddy/2026-12-11-20-58-37/work_pr311/base']
for root in roots:
    p = root + '/src/ui/settings_view.c'
    s = io.open(p, encoding='utf-8', newline='').read()
    s = s.replace('    \tstatic const char *const names[UI_LANG_COUNT] = {', '    \tconst char *const names[UI_LANG_COUNT] = {')
    io.open(p, 'w', encoding='utf-8', newline='').write(s)

    p = root + '/src/ui/channel_views.c'
    s = io.open(p, encoding='utf-8', newline='').read()
    m = re.search(r'(?m)^static const ui_text_id_t ef_label\[EF_N\] = \{.*?\n(?=\t"Timeslot")', s, re.S)
    assert m, root
    new = ('static const ui_text_id_t ef_label[EF_N] = { TXT_UI_NAME, TXT_PREF_RTONE, TXT_PREF_TONE, TXT_PREF_MODE, TXT_CH_WIDTH, TXT_CH_RX_TONE, TXT_CH_TX_TONE, TXT_PREF_TG, TXT_PREF_CC,\n'
           '\tTXT_PREF_TS, TXT_UI_CALL_LABEL, TXT_CH_RX_LIST, TXT_PREF_SQ, TXT_CH_POWER, TXT_VAL_SCAN,\n'
           '\tTXT_CH_MY_ID, TXT_CT_TECH_NAC, TXT_CT_TECH_TX_NAC, TXT_CH_HEAR, TXT_CT_TECH_RAN, TXT_CT_TECH_TX_RAN, TXT_PREF_CC, TXT_CT_TECH_DG_ID_TX, TXT_CT_TECH_DG_ID_RX, TXT_CH_ROOM,\n'
           '\tTXT_CT_TECH_CAN, TXT_CH_HEAR, TXT_QV_TALK_TO, TXT_CH_REFLECTOR, TXT_CH_MODULE, TXT_CH_ROUTE, TXT_QV_REPEATER, TXT_CH_UR, TXT_CH_REFLECTOR, TXT_CH_REF_NUMBER, TXT_CH_REF_MODULE, TXT_UI_VOICE, TXT_TRUNK };\n')
    s = s[:m.start()] + new + s[m.end():]
    io.open(p, 'w', encoding='utf-8', newline='').write(s)
    print('fixed', root)
