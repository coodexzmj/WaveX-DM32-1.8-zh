# -*- coding: utf-8 -*-
"""读取电台当前设置块并与配置 JSON 逐项比对。"""
import json, os, sys, time, serial

HERE = os.path.dirname(os.path.abspath(__file__))
CAT = json.load(open(os.path.join(HERE, 'settings_catalog.json'), encoding='utf-8'))
SIZE = CAT['size']

def frame(cmd, payload=b''):
    n = len(payload)
    f = bytes([0xAB, 0xCD, cmd, n & 255, n >> 8]) + payload
    return f + bytes([sum(f[2:]) & 255])

def read_frame(ser, want_ms=5000, want=None):
    t0 = time.monotonic(); buf = bytearray()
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
        print('  cmd 0x%02X no answer, retry %d/%d' % (c, k + 1, tries))
        time.sleep(0.15)
    raise RuntimeError('serial timeout on cmd 0x%02X' % c)

def get_byte(blk, off, bit, n):
    v = 0
    for i in range(n): v |= ((blk[off + ((bit + i) >> 3)] >> ((bit + i) & 7)) & 1) << i
    return v

def fetch_block(ser):
    blk = bytearray(SIZE)
    for off in range(0, SIZE, 256):
        n = min(256, SIZE - off)
        r = cmd(ser, 0x52, bytes([off & 255, off >> 8, n & 255, n >> 8]), 5000, 3)
        if len(r) < n: raise RuntimeError('short read at %d' % off)
        blk[off:off + n] = r[:n]
    return blk

PORT = sys.argv[1] if len(sys.argv) > 1 else 'COM12'
JSON_PATH = sys.argv[2]
cfg = json.load(open(JSON_PATH, encoding='utf-8'))
E = CAT['extras']
ser = serial.Serial(PORT, 115200, timeout=0.05, write_timeout=3)
ser.reset_input_buffer()
try:
    ident = cmd(ser, 0x49, b'', 3000, 4)
    print('radio', ident[:40].split(b'\0')[0].decode('ascii', 'replace'))
    cmd(ser, 0x4F, b'', 5000, 3)
    blk = fetch_block(ser)
    bad = []
    for r in CAT['rows']:
        if r['key'] in cfg:
            b = r.get('bits') or [0, 8]
            got = get_byte(blk, r['off'], b[0], b[1])
            if got != cfg[r['key']]: bad.append((r['key'], got, cfg[r['key']]))
    extras = [
        ('LANG', get_byte(blk, E['language']['off'], 5, 3), cfg.get('LANG')),
        ('HOME_HIDE', get_byte(blk, E['home_icons']['off'], 0, 9), cfg.get('HOME_HIDE')),
        ('TRIM10', get_byte(blk, E['trim_tenths']['off'], 0, 5), cfg.get('TRIM10')),
    ] + [('DOCK%d' % k, k if blk[E['dock_slots']['off'] + k] == 0 else blk[E['dock_slots']['off'] + k] + 3,
          cfg.get('DOCK%d' % k)) for k in range(4)]
    bad += [x for x in extras if x[1] != x[2]]
    print('checked', len([r for r in CAT['rows'] if r['key'] in cfg]) + len(extras), 'fields, mismatches', len(bad))
    for x in bad[:20]: print('  DIFF', x)
    for key in ['SET_ROGER', 'SET_BOOTMEL', 'SET_ROGERAPRS', 'SET_THEME', 'SET_TZ', 'SET_APRSF', 'SET_PAGERMODE',
                'SET_SK2', 'SET_SK1L', 'SET_HASHK', 'SET_PORT', 'LANG', 'DOCK2']:
        r = next((x for x in CAT['rows'] if x['key'] == key), None)
        if r:
            b = r.get('bits') or [0, 8]; got = get_byte(blk, r['off'], b[0], b[1])
        else:
            got = (get_byte(blk, E['language']['off'], 5, 3) if key == 'LANG'
                   else (9 if blk[E['dock_slots']['off'] + 2] == 0 else blk[E['dock_slots']['off'] + 2] + 3))
        print('  %-16s radio=%-3s json=%s' % (key, got, cfg.get(key)))
finally:
    ser.close()
