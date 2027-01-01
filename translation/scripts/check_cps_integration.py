# -*- coding: utf-8 -*-
import base64, hashlib, io, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, 'work')
PAGE = os.path.join(ROOT, 'WaveX-DM32-1.8-中文版模块刷机页.html')
s = io.open(PAGE, encoding='utf-8').read()
js = re.search(r'<script>([\s\S]*)</script>', s).group(1)
io.open(os.path.join(WORK, '_all_check.js'), 'w', encoding='utf-8', newline='\n').write(js)

b64 = re.search(r'const CPS_B64 = "([A-Za-z0-9+/=]+)";', js).group(1)
cps = base64.b64decode(b64).decode('utf-8')
io.open(os.path.join(WORK, '_cps_decoded.html'), 'w', encoding='utf-8', newline='\n').write(cps)
scripts = re.findall(r'<script>([\s\S]*?)</script>', cps)
for i, x in enumerate(scripts):
    io.open(os.path.join(WORK, '_cps_%d.js' % i), 'w', encoding='utf-8', newline='\n').write(x)

assert 'id="btnCps"' in s
assert 'const FONTPACK =' in js
assert 'const CPS_B64 =' in js
assert '连接你的电台' in cps
assert 'window.__CPS_PHOTO__' in cps
assert 'wavex-dm32.wasm' in cps
print('page bytes', len(s.encode('utf-8')))
print('cps html bytes', len(cps.encode('utf-8')), 'sha', hashlib.sha256(cps.encode('utf-8')).hexdigest()[:16])
print('cps inline scripts', len(scripts), [len(x) for x in scripts])
