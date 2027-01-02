# -*- coding: utf-8 -*-
"""探测 DM-32 串口（AB CD cmd len2 payload sum8）是否应答身份帧 I。"""
import sys, time, serial
from serial.tools import list_ports

def frame(cmd, payload=b''):
    n = len(payload)
    f = bytes([0xAB, 0xCD, cmd, n & 255, n >> 8]) + payload
    return f + bytes([sum(f[2:]) & 255])

def read_frame(ser, want_ms=3000):
    t0 = time.monotonic()
    buf = bytearray()
    while time.monotonic() - t0 < want_ms / 1000:
        ch = ser.read(1)
        if not ch:
            continue
        buf += ch
        if len(buf) >= 2 and buf[0] != 0xAB:
            buf = buf[-1:] if buf[-1] == 0xAB else bytearray()
            continue
        if len(buf) >= 6:
            n = buf[3] | (buf[4] << 8)
            if n > 1030:
                buf = buf[1:]
                continue
            if len(buf) >= 6 + n:
                f = bytes(buf[:6 + n])
                del buf[:6 + n]
                if (sum(f[2:5 + n]) & 255) == f[5 + n]:
                    return f[2], f[5:5 + n]
    return None, None

ports = sys.argv[1:] or [p.device for p in list_ports.comports()]
print('ports:', ports)
for port in ports:
    try:
        ser = serial.Serial(port, 115200, timeout=0.05, write_timeout=2)
    except Exception as e:
        print(port, 'OPEN FAIL', e)
        continue
    ser.reset_input_buffer()
    ok = False
    for k in range(4):
        ser.write(frame(0x49))
        cmd, p = read_frame(ser, 2500)
        if cmd == 0xC9:
            ident = p[:40].split(b'\0')[0].decode('ascii', 'replace')
            size = p[24] | (p[25] << 8)
            print(port, 'OK', repr(ident), 'saved_t=', size, 'port_mode=', p[32] if len(p) > 32 else '?')
            ok = True
            break
        print(port, 'try', k + 1, 'got', None if cmd is None else hex(cmd))
        ser.reset_input_buffer()
        time.sleep(0.2)
    ser.close()
    if not ok:
        print(port, 'NO ANSWER')
