# -*- coding: utf-8 -*-
"""Embed the v1.8 Simplified Chinese firmware into the official single-file flash page."""
import base64, hashlib, io, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, 'work')
BIN = os.path.join(ROOT, 'v18', 'src', 'build', 'wavex-dm32.bin')
SRC = os.path.join(WORK, 'wavex-dm32-1.8-installer.html')
OUT = os.path.join(ROOT, 'WaveX-DM32-1.8-中文版刷机页.html')

img = open(BIN, 'rb').read()
b64 = base64.b64encode(img).decode('ascii')
sha = hashlib.sha256(img).hexdigest()
s = io.open(SRC, encoding='utf-8').read()
s, n = re.subn(r'(const WAVEX = \{ version: "1\.8", b64: ")[^"]*(", sha256: ")[^"]*("\s*\})',
               lambda m: m.group(1) + b64 + m.group(2) + sha + m.group(3), s, count=1)
assert n == 1, 'WAVEX object not found'
s = s.replace('<title>', '<title>[中文版 1.8 · 小字号 2bpp] ', 1)
s = s.replace('<body>', '<body>\n<div style="background:#0d47a1;color:#fff;padding:10px 18px;font:600 15px sans-serif;text-align:center">'
              '本页已内嵌 WaveX DM-32 1.8 简体中文 2bpp 固件（小字号 11/13/16 px，含 PR262 P25 集群与 PR263 静噪修复，'
              f'{len(img):,} B，SHA-256 {sha[:16]}…）；点 Install WaveX 即刷入中文版。</div>', 1)
with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    f.write(s)
print('wrote', OUT, os.path.getsize(OUT), 'bytes | bin', len(img), '| sha256', sha)

# Full installer: also embed the voice codec carved from Baofeng DM32 NRFB 050 (sha matches CODEC in v1.8).
CODEC = os.path.join(WORK, 'codec_050.slot.bin')
slot = open(CODEC, 'rb').read()
assert slot[:8] == b'WXCODEC1', 'bad codec slot'
slot_b64 = base64.b64encode(slot).decode('ascii')
anchor = 'let codecSlot = null;'
assert anchor in s
inject = (anchor + '\n'
          '// built-in voice codec (Baofeng DM32 NRFB 050), sha256 matches v1.8 CODEC: no stock firmware file needed\n'
          'const PRECODEC = "' + slot_b64 + '";\n'
          'try { codecSlot = Uint8Array.from(atob(PRECODEC), c => c.charCodeAt(0));\n'
          '  const s = $("stStock"); if (s) { s.textContent = "已内置声码器（宝锋 DM32 NRFB 050）：数字语音可用。"; s.style.color = "var(--green)"; } } catch (e) {}')
full = s.replace(anchor, inject, 1).replace('本页已内嵌 WaveX DM-32 1.8 简体中文 2bpp 固件',
                                            '本页已内嵌 WaveX DM-32 1.8 简体中文 2bpp 固件 + 声码器', 1)
FULL = os.path.join(ROOT, 'WaveX-DM32-1.8-中文版全量刷机页.html')
with io.open(FULL, 'w', encoding='utf-8', newline='\n') as f:
    f.write(full)
print('wrote', FULL, os.path.getsize(FULL), 'bytes | codec', len(slot))
