# -*- coding: utf-8 -*-
"""把配置 JSON 通过串口 O/R/W/C 协议写入 DM-32 设置区；写前备份原设置块，写后读回校验。"""
import json, os, sys, time, datetime, serial
from serial.tools import list_ports

CAT = json.load(open(__file__.rsplit('\\', 1)[0].rsplit('/', 1)[0] + '/settings_catalog.json', encoding='utf-8'))
SIZE = CAT['size']
PORT = sys.argv[1] if len(sys.argv) > 1 else None
JSON_PATH = sys.argv[2]

def frame(cmd, payload=b''):
    n = len(payload)
    f = bytes([0xAB, 0xCD, cmd, n & 255, n >> 8]) + payload
    return f + bytes([sum(f[2:]) & 255])

def read_frame(ser, want_ms=5000, want=None):
    t0 = time.monotonic()
    buf = bytearray()
    while time.monotonic() - t0 < want_ms / 1000:
        chunk = ser.read(4096)
        if chunk:
            buf += chunk
        while True:
            i = 0
            while i + 1 < len(buf) and not (buf[i] == 0xAB and buf[i + 1] == 0xCD):
                i += 1
            if i: del buf[:i]
            if len(buf) < 6: break
            n = buf[3] | (buf[4] << 8)
            if n > 1030:
                del buf[0]
                continue
            if len(buf) < 6 + n: break
            f = bytes(buf[:6 + n])
            del buf[:6 + n]
            if (sum(f[2:5 + n]) & 255) != f[5 + n]:
                print('  bad checksum, resync')
                continue
            rc, p = f[2], f[5:5 + n]
            if want is None or rc == (want | 0x80):
                return rc, p
            print('  ignore unexpected 0x%02X' % rc)
        if not chunk:
            time.sleep(0.01)
    return None, None

def cmd(ser, c, payload=b'', ms=5000, tries=3):
    for k in range(tries):
        if k: ser.reset_input_buffer()
        ser.write(frame(c, payload))
        rc, p = read_frame(ser, ms, c)
        if rc == (c | 0x80):
            return p
        print('  cmd 0x%02X no answer, retry %d/%d' % (c, k + 1, tries))
        time.sleep(0.15)
    raise RuntimeError('serial timeout on cmd 0x%02X' % c)

def get_byte(blk, off, bit, n):
    v = 0
    for i in range(n):
        b, m = bit + i, 1 << ((bit + i) & 7)
        v |= ((blk[off + (b >> 3)] >> (b & 7)) & 1) << i
    return v

def set_byte(blk, off, bit, n, v):
    for i in range(n):
        b = bit + i
        at, m = off + (b >> 3), 1 << (b & 7)
        if (v >> i) & 1: blk[at] |= m
        else: blk[at] &= ~m

def fetch_block(ser):
    blk = bytearray(SIZE)
    for off in range(0, SIZE, 256):
        n = min(256, SIZE - off)
        p = bytes([off & 255, off >> 8, n & 255, n >> 8])
        r = cmd(ser, 0x52, p, 5000, 3)
        if len(r) < n:
            raise RuntimeError('short read at %d' % off)
        blk[off:off + n] = r[:n]
    return blk

cfg = json.load(open(JSON_PATH, encoding='utf-8'))
E = CAT['extras']
row_keys = {r['key'] for r in CAT['rows']}
extra_keys = {'LANG', 'HOME_HIDE', 'TRIM10', 'DOCK0', 'DOCK1', 'DOCK2', 'DOCK3'}
unknown = set(cfg) - row_keys - extra_keys
assert not unknown, 'unknown keys: %s' % sorted(unknown)

ports = [PORT] if PORT else [p.device for p in list_ports.comports()]
assert ports, 'no serial port'
port = ports[0]
print('open', port, '115200')
ser = serial.Serial(port, 115200, timeout=0.05, write_timeout=3)
ser.reset_input_buffer()
try:
    ident = cmd(ser, 0x49, b'', 3000, 4)
    name = ident[:40].split(b'\0')[0].decode('ascii', 'replace')
    assert 'WAVEX DM-32' in name, 'not a WaveX DM-32: ' + name
    sz = ident[24] | (ident[25] << 8)
    assert sz == SIZE, 'saved_t mismatch: radio %d vs catalog %d' % (sz, SIZE)
    print('radio', name, 'saved_t', sz, 'port_mode', ident[32])

    cmd(ser, 0x4F, b'', 5000, 3)
    cur = fetch_block(ser)
    stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    bak = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'radio_settings_backup_%s.bin' % stamp)
    open(bak, 'wb').write(cur)
    print('backup', bak, len(cur), 'bytes')

    tgt = bytearray(cur)
    changed = []
    for r in CAT['rows']:
        if not r['n'] or r.get('inactive') or r['key'] not in cfg:
            continue
        v = cfg[r['key']]
        assert 0 <= v < r['n'], '%s out of range %s' % (r['key'], v)
        b = r.get('bits') or [0, 8]
        old = get_byte(tgt, r['off'], b[0], b[1])
        if old != v:
            changed.append('%s %d->%d' % (r['key'], old, v))
        set_byte(tgt, r['off'], b[0], b[1], v)
    if 'LANG' in cfg: set_byte(tgt, E['language']['off'], E['language']['bits'][0], E['language']['bits'][1], cfg['LANG'] % 3)
    if 'HOME_HIDE' in cfg: set_byte(tgt, E['home_icons']['off'], E['home_icons']['bits'][0], E['home_icons']['bits'][1], cfg['HOME_HIDE'] & 0x1FF)
    # dock byte: 0 = this slot's built-in (dock0[k]), 1..20 = dock_cands[v-1]
    # config JSON uses list index 0..3 (built-ins) + 4..23 (candidates)
    for k in range(4):
        key = 'DOCK%d' % k
        if key not in cfg: continue
        v = cfg[key]
        if v == k: b = 0
        elif v >= 4: b = v - 3
        else:
            print('  WARN %s=%d (built-in for slot %d) cannot be placed in slot %d; using built-in' % (key, v, v, k))
            b = 0
        tgt[E['dock_slots']['off'] + k] = b
    if 'TRIM10' in cfg: set_byte(tgt, E['trim_tenths']['off'], E['trim_tenths']['bits'][0], E['trim_tenths']['bits'][1], ((cfg['TRIM10'] % 32) + 32) % 32)

    runs = []
    i = 4
    while i < SIZE - 4:
        if cur[i] == tgt[i]:
            i += 1
            continue
        s = i
        while i < SIZE - 4 and i - s < 240 and cur[i] != tgt[i]:
            i += 1
        runs.append((s, bytes(tgt[s:i])))
    print('changed rows:', len(changed), 'diff runs:', len(runs), 'bytes:', sum(len(d) for _, d in runs))
    for line in changed[:25]: print('  ', line)
    if len(changed) > 25: print('   ...')

    if runs:
        for k, (off, data) in enumerate(runs):
            payload = bytes([off & 255, off >> 8]) + data
            ans = cmd(ser, 0x57, payload, 6000, 3)
            assert ans and ans[0], 'write refused at %d' % off
            print('  W %d/%d off=%d len=%d OK' % (k + 1, len(runs), off, len(data)))
        ans = cmd(ser, 0x43, b'\0', 20000, 1)
        assert ans and ans[0], 'commit failed'
        print('C commit OK')
    else:
        print('no diff, nothing to write')

    cmd(ser, 0x4F, b'', 5000, 3)
    after = fetch_block(ser)
    same = sum(1 for i in range(4, SIZE - 4) if after[i] == tgt[i])
    total = SIZE - 8
    print('readback match %d/%d (%.2f%%)' % (same, total, same * 100 / total))
    diffs = [(i, tgt[i], after[i]) for i in range(4, SIZE - 4) if after[i] != tgt[i]]
    if diffs: print('readback diffs (first 20):', diffs[:20])
finally:
    ser.close()
