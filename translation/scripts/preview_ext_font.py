# -*- coding: utf-8 -*-
"""Preview the external glyph pack (work/zhfont.bin) the way the firmware draws it, at 11/13/16 px."""
import io, os, struct, sys
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
PACK = os.path.join(HERE, 'zhfont.bin')
TSV = os.path.join(HERE, 'zh_pairs_v18.tsv')
OUT = os.path.join(HERE, 'ext_font_preview.png')

b = open(PACK, 'rb').read()
magic = b[:4]
ver, = struct.unpack_from('<I', b, 4)
n13, n16, n11, _ = struct.unpack_from('<HHHH', b, 8)
off13, off16, off11, total, crc = struct.unpack_from('<IIIII', b, 16)
assert magic == b'WXGF' and ver == 1

# rebuild zh_row / zh_sub like the generator
def valid(b1, b2):
    try:
        bytes([b1, b2]).decode('gb2312'); return True
    except Exception:
        return False

rowbase, slots = [], 0
for b1 in range(0xA1, 0xF8):
    if any(valid(b1, 0xA0 + p) for p in range(1, 95)):
        rowbase.append(slots); slots += 94
    else:
        rowbase.append(0xFFFF)
assert slots == n13

pairs = []
for line in io.open(TSV, encoding='utf-8'):
    line = line.rstrip('\n')
    if '\t' in line:
        pairs.append(tuple(line.split('\t', 1)))
tr = dict(pairs)
sub = sorted({(c.encode('gb2312')[0] << 8) | c.encode('gb2312')[1] for _, zh in pairs for c in zh if ord(c) > 0x7F})
assert len(sub) == n16 == n11
subt = {g: i for i, g in enumerate(sub)}

BG = (12, 14, 18)

def glyph(gb, tier):
    """tier 0=11, 1=13, 2=16 -> (bytes, w) or fallback data"""
    if tier == 1:
        r, c = (gb >> 8) - 0xA1, (gb & 0xFF) - 0xA1
        if not (0 <= r < 94 and 0 <= c < 94) or rowbase[r] == 0xFFFF:
            return None
        off = off13 + (rowbase[r] + c) * 52
        return b[off:off + 52], 13
    i = subt.get(gb)
    if i is None:
        return glyph(gb, 1)
    if tier == 2:
        off = off16 + i * 64
        return b[off:off + 64], 16
    off = off11 + i * 33
    return b[off:off + 33], 11


def draw_text(d, img, x, y, s, px, tier, fg):
    """s: python str (encoded to gb2312); px: full font height (used for vertical centring: f.h)."""
    raw = s.encode('gb2312')
    i = 0
    wgf = px
    while i < len(raw):
        if raw[i] >= 0xA1 and i + 1 < len(raw) and raw[i + 1] >= 0xA1:
            gb = (raw[i] << 8) | raw[i + 1]; i += 2
            res = glyph(gb, tier)
            if res is None:
                continue
            g, w = res
        else:
            i += 1
            continue
        stride = (w + 3) // 4
        top = y + (wgf - w) // 2
        for r in range(w):
            for c in range(w):
                v = g[r * stride + (c >> 2)]
                q = (v >> (6 - 2 * (c & 3))) & 3
                if q:
                    a = (0, 5, 10, 15)[q] / 15.0
                    xx, yy = x + c, top + r
                    if 0 <= xx < img.width and 0 <= yy < img.height:
                        p = img.getpixel((xx, yy))
                        img.putpixel((xx, yy), tuple(int(p[k] * (1 - a) + fg[k] * a) for k in range(3)))
        x += w
    return x


def text_w(s, px, tier):
    raw = s.encode('gb2312')
    i, wsum = 0, 0
    while i < len(raw):
        if raw[i] >= 0xA1 and i + 1 < len(raw) and raw[i + 1] >= 0xA1:
            gb = (raw[i] << 8) | raw[i + 1]; i += 2
            res = glyph(gb, tier)
            wsum += res[1] if res else 0
        else:
            i += 1
            wsum += 8
    return wsum


W, H = 520, 640
img = Image.new('RGB', (W, H), BG)
d = ImageDraw.Draw(img)
d.rectangle([0, 0, W, H], fill=BG)

# title
d.text((16, 12), 'WXGF v1 external glyph pack  (13px full GB2312, 11/16px translations, 13px fallback)', fill=(140, 160, 180))

cards = [
    ('16 px  f_med / f_big (translations, tier 16 -> 13 fallback)', 16, [
        ('Settings', 19), ('Channels written', 19), ('Settings: saving failed', 19), ('Squelch', 19),
    ]),
    ('13 px  f_small (menu rows, channel list)', 13, [
        ('Scan & more', 15), ('+ New talk group', 15), ('Zones & region', 15), ('Contacts', 15),
    ]),
    ('11 px  f_tiny (status bar, hints)', 11, [
        ('0-9: letters   #: delete', 12), ('Zone name', 12), ('P2: more', 12),
    ]),
]

y = 44
for title, tier, items in cards:
    d.text((16, y), title, fill=(120, 150, 190))
    y += 18
    d.rectangle([12, y, W - 12, y + len(items) * 28 + 10], outline=(40, 48, 60))
    yy = y + 6
    for en, fh in items:
        zh = tr.get(en, en)
        draw_text(d, img, 22, yy - 2, zh, fh, tier, (232, 238, 246))
        yy += 28
    y += len(items) * 28 + 22

# channel names with characters outside the translation subset: tier 13 full coverage + 16 fallback
d.text((16, y), '13 px full GB2312 (user data: channel / zone names) and 16 px fallback', fill=(120, 150, 190))
y += 18
d.rectangle([12, y, W - 12, y + 112], outline=(40, 48, 60))
names = ['杭州西湖灵隐寺中继', '衢州柯城业余中继', '宁波鄞州数字组', '温州瓯海区应急通信']
for i, nm in enumerate(names):
    miss16 = [c for c in nm if ((c.encode('gb2312')[0] << 8) | c.encode('gb2312')[1]) not in subt]
    yy = y + 8 + i * 24
    d.rectangle([16, yy - 2, 470, yy + 20], outline=(28, 34, 44))
    draw_text(d, img, 22, yy, nm, 13 if i % 2 == 0 else 20, 1 if i % 2 == 0 else 2, (232, 238, 246))
    d.text((300, yy + 2), ('13px' if i % 2 == 0 else '16px, %d fallback' % len(miss16)), fill=(110, 130, 150))
y += 128

# stats
d.text((16, y), 'pack %d B, %d sectors (4 KB), n13 %d slots, n16 %d, n11 %d, crc32 %08x' % (len(b), len(b) // 4096, n13, n16, n11, crc), fill=(120, 140, 160))
img.save(OUT)
print('wrote', OUT, img.size)
