# -*- coding: utf-8 -*-
"""Generate the external GB2312 glyph pack (work/zhfont.bin) and the new zh_data.h for v1.8
in the BI1BIF style: translations stored as GB2312, glyphs come from a font pack kept in the data flash.

Pack layout (little endian, 4 KB-sector aligned at 0x748000):
  0..63        header: "WXGF", version=1, n13/n16/n11, off13/off16/off11, total, sum32
  64           tier 13 px, full GB2312: 81 rows x 94 slots (7,614) x 52 B, gaps zeroed
  off16        tier 16 px, the translations' own characters: n16 x 64 B
  off11        tier 11 px, same characters: n11 x 33 B
zh_sub (sorted GB codes of the tier-16/11 set) and zh_row (row base slots) go to zh_data.h.
"""
import io, os, struct, zlib
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'v18', 'src', 'src')
PAIRS = os.path.join(HERE, 'zh_pairs_v18.tsv')
OUT_BIN = os.path.join(HERE, 'zhfont.bin')
FONT = r'C:\Windows\Fonts\msyhbd.ttc'
SIZES = [(11, 0.78), (13, 0.80), (16, 0.80)]   # px, gamma (same as the inline build)


def valid(b1, b2):
    try:
        bytes([b1, b2]).decode('gb2312')
        return True
    except Exception:
        return False


def cell(ch, size, ft):
    P = size + 2
    canvas = Image.new('L', (P * 2, P * 2), 0)
    d = ImageDraw.Draw(canvas)
    bb = d.textbbox((0, 0), ch, font=ft)
    d.text((P // 2 - bb[0], P // 2 - bb[1]), ch, font=ft, fill=255)
    box = canvas.getbbox()
    out = Image.new('L', (size, size), 0)
    if box:
        ink = canvas.crop(box)
        limit = size - 1
        scale = min(limit / ink.width, limit / ink.height, 1.0)
        if scale < 1.0:
            ink = ink.resize((max(1, round(ink.width * scale)), max(1, round(ink.height * scale))), Image.LANCZOS)
        out.paste(ink, ((size - ink.width) // 2, (size - ink.height) // 2))
    return out


def quant2(v):
    if v <= 2: return 0
    if v <= 7: return 1
    if v <= 12: return 2
    return 3


def render(ch, size, ft, gamma):
    img = cell(ch, size, ft)
    px = img.load()
    cov = [[int(15 * (px[c, r] / 255.0) ** gamma + 0.5) for c in range(size)] for r in range(size)]
    out = bytearray()
    for r in range(size):
        for c in range(0, size, 4):
            b = 0
            for k in range(4):
                q = quant2(cov[r][c + k]) if c + k < size else 0
                b |= q << (6 - 2 * k)
            out.append(b)
    assert len(out) == size * ((size + 3) // 4)
    return bytes(out)


def main():
    pairs, seen = [], set()
    for line in io.open(PAIRS, encoding='utf-8'):
        line = line.rstrip('\n')
        if not line or '\t' not in line:
            continue
        en, zh = line.split('\t', 1)
        if en in seen:
            continue
        seen.add(en)
        pairs.append((en, zh))
    for en, zh in pairs:
        zh.encode('gb2312')			# everything must be GB2312 now

    # translation character set (GB codes), keeps the source order irrelevant
    sub_set = {}
    for _, zh in pairs:
        for c in zh:
            if ord(c) > 0x7F:
                gb = c.encode('gb2312')
                assert len(gb) == 2
                sub_set[(gb[0] << 8) | gb[1]] = c
    sub = sorted(sub_set)
    print('pairs', len(pairs), 'subset glyphs', len(sub))

    ft = {}
    for size, gamma in SIZES:
        ft[size] = (ImageFont.truetype(FONT, size + 2), gamma)

    # ---- the only tier: 16 px, full GB2312, per-row 94 slots (gaps zeroed).
    # The firmware always draws scaled DOWN from this (zh.c zh_target = f->asc - 1, max 16):
    # downscaling stays crisp, upscaling is what made mixed CJK/latin text look big and blurry.
    rowbase = []
    g = bytearray()
    slots = 0
    nchar = 0
    for b1 in range(0xA1, 0xF8):
        row = [p for p in range(1, 95) if valid(b1, 0xA0 + p)]
        if not row:
            rowbase.append(0xFFFF)
            continue
        rowbase.append(slots)
        slots += 94
        for p in range(1, 95):
            if valid(b1, 0xA0 + p):
                ch = bytes([b1, 0xA0 + p]).decode('gb2312')
                g += render(ch, 16, ft[16][0], ft[16][1])
                nchar += 1
            else:
                g += bytes(64)
    assert len(g) == slots * 64 and nchar == 7445, (len(g), slots, nchar)

    hdr_len = 64
    off13 = hdr_len				# the full 16 px set lives in the header's tier-13 slot
    off16 = off11 = hdr_len + len(g)		# tiers 16/11 (subset) are gone: n16 = n11 = 0
    total = off11
    payload = bytes(g)
    sum32 = zlib.crc32(payload) & 0xFFFFFFFF
    # header: magic(0) ver(4) n13(8) n16(10) n11(12) flags(14) off13(16) off16(20) off11(24) total(28) crc32(32)
    hdr = b'WXGF' + struct.pack('<I', 1) + struct.pack('<HHHH', slots, 0, 0, 0)
    hdr += struct.pack('<IIIII', off13, off16, off11, total, sum32)
    assert len(hdr) == 36
    hdr = hdr.ljust(hdr_len, b'\0')
    pack = hdr + payload
    # pad to a 4 KB sector
    pad = (-len(pack)) % 4096
    pack_padded = pack + b'\xFF' * pad
    assert len(pack_padded) // 4096 <= 120, len(pack_padded)	# FLASH_FONT is 491,520 B
    io.open(OUT_BIN, 'wb').write(pack_padded)
    print('pack bytes', len(pack), 'padded', len(pack_padded), 'sectors', len(pack_padded) // 4096,
          'crc32', '%08x' % sum32)

    # ---- zh_data.h: pairs as GB2312 bytes, zh_sub, zh_row
    def gb_cesc(s):
        out = []
        for b in s.encode('gb2312'):
            if b == 0x5C or b == 0x22:	# backslash, quote: keep octal escapes for all bytes to stay safe
                out.append('\\%03o' % b)
            elif b < 0x20 or b > 0x7E:
                out.append('\\%03o' % b)
            else:
                out.append(chr(b))
        return ''.join(out)

    with io.open(os.path.join(SRC, 'zh_data.h'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('// SPDX-License-Identifier: GPL-3.0-or-later\n')
        f.write('// Generated by work/gen_ext_font.py from work/zh_pairs_v18.tsv. Do not edit.\n')
        f.write('// Chinese strings are GB2312 bytes; glyphs live in the external pack (work/zhfont.bin, data flash 0x748000).\n')
        f.write('#pragma once\n#include <stdint.h>\n\n')
        f.write('typedef struct { const char *en; const char *zh; } zh_pair_t;\n')
        f.write('#define ZH_NPAIR %d\n' % len(pairs))
        f.write('static const zh_pair_t zh_pairs[ZH_NPAIR] = {\n')
        for en, zh in sorted(pairs, key=lambda p: p[0].encode()):
            f.write('\t{ "%s", "%s" },\n' % (en.replace('\\', '\\\\').replace('"', '\\"'), gb_cesc(zh)))
        f.write('};\n\n')
        # the 16/11 px subset tiers are gone (the 16 px pack covers everything); zh.c keeps ZH_NSUB = 0
        f.write('#define ZH_NSUB 0\n\n')
        # row base slots for the 16 px full set (GB2312 rows A1..F7 => 0..93), 0xFFFF = no row
        f.write('static const uint16_t zh_row[94] = {\n')
        for i in range(0, 94, 12):
            f.write('\t' + ', '.join('0x%04X' % r for r in rowbase[i:i + 12]) + ',\n')
        f.write('};\n')
    p = os.path.join(SRC, 'zh_data.h')
    print('wrote', p, os.path.getsize(p), 'bytes')


if __name__ == '__main__':
    main()
