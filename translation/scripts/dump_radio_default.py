# -*- coding: utf-8 -*-
"""Read the radio's current saved settings block and emit a config JSON for the installer page."""
import json, os, sys, serial

HERE = os.path.dirname(os.path.abspath(__file__))
CAT = json.load(open(os.path.join(HERE, 'settings_catalog.json'), encoding='utf-8'))
SIZE = CAT['size']
PORT = sys.argv[1] if len(sys.argv) > 1 else 'COM12'
OUT = os.path.join(HERE, 'radio_default.json')

def frame(cmd, payload=b''):
    n = len(payload)
    f = bytes([0xAB, 0xCD, cmd, n & 255, n >> 8]) + payload
    return f + bytes([sum(f[2:]) & 255])

def read_frame(ser, want_ms=5000, want=None):
    import time
    t0 = time.monotonic()
    buf = bytearray()
    while time.monotonic() - t0 < want_ms / 1000:
        chunk = ser.read(4096)
        if chunk: buf += chunk
        while True:
            i = 0
            while i + 1 < len(buf) and not (buf[i] == 0xAB and buf[i + 1] == 0xCD): i += 1
            if i: del buf[:i]
            if len(buf) < 6: break
            n = buf[3] | (buf[4] << 8)
            if n > 1030: del buf[0]; continue
            if len(buf) < 6 + n: break
            f = bytes(buf[:6 + n]); del buf[:6 + n]
            if (sum(f[2:5 + n]) & 255) != f[5 + n]: continue
            rc, p = f[2], f[5:5 + n]
            if want is None or rc == (want | 0x80): return rc, p
        if not chunk: time.sleep(0.01)
    return None, None

def cmd(ser, c, payload=b'', ms=5000, tries=3):
    for k in range(tries):
        if k: ser.reset_input_buffer()
        ser.write(frame(c, payload))
        rc, p = read_frame(ser, ms, c)
        if rc == (c | 0x80): return p
    raise RuntimeError('serial timeout on 0x%02X' % c)

def get_byte(blk, off, bit, n):
    v = 0
    for i in range(n):
        b = bit + i
        v |= ((blk[off + (b >> 3)] >> (b & 7)) & 1) << i
    return v

ser = serial.Serial(PORT, 115200, timeout=0.05, write_timeout=3)
ser.reset_input_buffer()
try:
    ident = cmd(ser, 0x49, b'', 3000, 4)
    name = ident[:40].split(b'\0')[0].decode('ascii', 'replace')
    sz = ident[24] | (ident[25] << 8)
    assert 'WAVEX DM-32' in name and sz == SIZE, (name, sz)
    print('radio', name, 'saved_t', sz, 'port_mode', ident[32])
    cmd(ser, 0x4F, b'', 5000, 3)
    blk = bytearray(SIZE)
    for off in range(0, SIZE, 256):
        n = min(256, SIZE - off)
        r = cmd(ser, 0x52, bytes([off & 255, off >> 8, n & 255, n >> 8]), 5000, 3)
        assert len(r) >= n, 'short read at %d' % off
        blk[off:off + n] = r[:n]
finally:
    ser.close()

open(os.path.join(HERE, 'radio_default_block.bin'), 'wb').write(blk)
cfg = {}
for r in CAT['rows']:
    if not r['n'] or r.get('inactive'): continue
    b = r.get('bits') or [0, 8]
    cfg[r['key']] = get_byte(blk, r['off'], b[0], b[1])
E = CAT['extras']
cfg['LANG'] = get_byte(blk, E['language']['off'], E['language']['bits'][0], E['language']['bits'][1])
cfg['HOME_HIDE'] = get_byte(blk, E['home_icons']['off'], E['home_icons']['bits'][0], E['home_icons']['bits'][1]) & 0x1FF
for k in range(4):
    b = blk[E['dock_slots']['off'] + k]
    cfg['DOCK%d' % k] = k if b == 0 else b + 3
t = get_byte(blk, E['trim_tenths']['off'], E['trim_tenths']['bits'][0], E['trim_tenths']['bits'][1])
if t >= 16: t -= 32
cfg['TRIM10'] = t if -9 <= t <= 9 else 0
with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    json.dump(cfg, f, ensure_ascii=False, indent=2, sort_keys=True)
print('wrote', OUT, len(cfg), 'keys')
print('LANG', cfg['LANG'], 'HOME_HIDE', cfg['HOME_HIDE'], 'DOCK', [cfg['DOCK%d' % k] for k in range(4)], 'TRIM10', cfg['TRIM10'])
