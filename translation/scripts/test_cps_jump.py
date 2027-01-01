# -*- coding: utf-8 -*-
"""Prepare the jump-test copy and check headless-Chrome DOM dumps."""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, 'work')
mode = sys.argv[1]
if mode == 'prep':
    s = io.open(os.path.join(ROOT, 'WaveX-DM32-1.8-中文版模块刷机页.html'), encoding='utf-8').read()
    inject = '<script>setTimeout(function(){ document.getElementById("btnCps").click(); }, 100);</script>\n</body>'
    assert s.count('</body>') == 1
    s = s.replace('</body>', inject)
    io.open(os.path.join(WORK, '_cps_jump_test.html'), 'w', encoding='utf-8', newline='\n').write(s)
    print('prepared jump test copy', len(s))
elif mode == 'check':
    for fn in ['_cps_dom.html', '_jump_dom.html', '_flash_dom.html']:
        p = os.path.join(WORK, fn)
        if not os.path.exists(p):
            continue
        s = io.open(p, encoding='utf-8', errors='replace').read()
        print('==', fn, len(s), '==')
        for k in ['连接你的电台', '频道配置', '备份与撤销', '__backFlash', '打开中文 CPS', '未连接', 'id="btnCps"']:
            print(' ', k, k in s)
