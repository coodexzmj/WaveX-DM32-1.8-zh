# -*- coding: utf-8 -*-
"""Render translated submenu screens with the real 2bpp glyphs from v17/src/src/zh_data.h.

Same geometry and colours as the firmware (SAFE_X/SAFE_Y 10/5, settings rows ROW_H 46 from y 52,
list rows 44 from y 52, RGB565 gfx_blend, f_tiny/small/med/big, icons_small).  Writes
WaveX-DM32-汉化预览-2bpp.html next to the project root.
"""
import base64, io, os, re
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'v18', 'src', 'src')

SAFE_X, SAFE_Y, SAFE_W, SAFE_H, LCD_W, LCD_H = 10, 5, 220, 310, 240, 320

# ------------------------------------------------------------------ parse zh_data.h (2bpp)
zs = io.open(os.path.join(SRC, 'zh_data.h'), encoding='utf-8').read()
ZH_NPAIR = int(re.search(r'#define ZH_NPAIR (\d+)', zs).group(1))
NGLYPH = int(re.search(r'#define ZH_NGLYPH (\d+)', zs).group(1))


def unesc(x):
    return x.replace('\\"', '"').replace('\\\\', '\\')


pairs = []
pm = re.search(r'static const zh_pair_t zh_pairs\[[^\]]*\] = \{(.*?)\};', zs, re.S).group(1)
for m in re.finditer(r'\{ "((?:[^"\\]|\\.)*)", "((?:[^"\\]|\\.)*)" \},', pm):
    pairs.append((unesc(m.group(1)), unesc(m.group(2))))
assert len(pairs) == ZH_NPAIR, (len(pairs), ZH_NPAIR)
ZMAP = dict(pairs)

zh_cp = [int(x, 16) for x in re.findall(r'0x[0-9A-Fa-f]{4}', re.search(r'zh_cp\[[^\]]*\] = \{(.*?)\};', zs, re.S).group(1))]
assert len(zh_cp) == NGLYPH
SLOT = {cp: i for i, cp in enumerate(zh_cp)}


def zh_array(name):
    return [int(x) for x in re.findall(r'\d+', re.search(r'static const uint8_t %s\[[^\]]*\] = \{(.*?)\};' % name, zs, re.S).group(1))]


SIZES = [11, 13, 16]
FONT_BITS = {s: zh_array('zh_b%d' % s) for s in SIZES}
for s in SIZES:
    assert len(FONT_BITS[s]) == NGLYPH * s * ((s + 3) // 4), s
ALPHA = (0, 5, 10, 15)

# ------------------------------------------------------------------ parse fonts.h
fs = io.open(os.path.join(SRC, 'fonts.h'), encoding='utf-8').read()
FONTS = {}
for name in ('tiny', 'small', 'pill', 'med', 'big'):
    mb = re.search(r'static const uint8_t f_%s_bits\[\d+\] = \{(.*?)\};' % name, fs, re.S)
    mg = re.search(r'static const glyph_t f_%s_glyphs\[\d+\] = \{(.*?)\};' % name, fs, re.S)
    mf = re.search(r'(?:static )?const font_t f_%s = \{ (\d+), (\d+), (\d+),' % name, fs)
    bits = [int(x) for x in re.findall(r'\d+', mb.group(1))]
    glyphs = [tuple(int(y) for y in re.findall(r'-?\d+', g)) for g in re.findall(r'\{([^}]*)\}', mg.group(1))]
    h, asc, n = map(int, mf.groups())
    FONTS[name] = dict(h=h, asc=asc, n=n, glyphs=glyphs, bits=bits, bych={g[0]: g for g in glyphs})

# ------------------------------------------------------------------ parse icons_small
ic = io.open(os.path.join(SRC, 'icons.h'), encoding='utf-8').read()
IS = re.search(r'(?:static )?const uint8_t icons_small\[IC_COUNT\]\[200\] = \{(.*?)\n\};', ic, re.S).group(1)
ICONS_SMALL = [[int(x) for x in re.findall(r'\d+', g)] for g in re.findall(r'\{([^{}]*)\}', IS)]
assert len(ICONS_SMALL) >= 23 and all(len(a) == 200 for a in ICONS_SMALL), [len(a) for a in ICONS_SMALL]

IC_RADIO, IC_SCOPE, IC_SCAN, IC_CHAT, IC_CONTACTS, IC_RECENT, IC_ZONES, IC_CHANNELS, IC_GPS, IC_APRS, \
    IC_SAT, IC_FM, IC_WEATHER, IC_REPEAT, IC_TOOLS, IC_SETTINGS, IC_PAGER, IC_P25, IC_DUAL, IC_GAME, \
    IC_PHONE, IC_IMAGE, IC_MAIL = range(23)

# ------------------------------------------------------------------ RGB565 helpers (same as gfx.c)
def rgb(r, g, b):
    return ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)


def to888(c):
    r = (c >> 11) & 31; g = (c >> 5) & 63; b = c & 31
    return ((r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2))


def blend(fg, bg, a):
    if a == 0:
        return bg
    if a >= 15:
        return fg
    r = ((fg >> 11) * a + (bg >> 11) * (15 - a)) // 15
    g = (((fg >> 5) & 63) * a + ((bg >> 5) & 63) * (15 - a)) // 15
    b = ((fg & 31) * a + (bg & 31) * (15 - a)) // 15
    return (r << 11) | (g << 5) | b


THEMES = {
    'dark': (rgb(0, 0, 0), rgb(28, 28, 30), rgb(44, 44, 46), rgb(58, 58, 60), rgb(255, 255, 255), rgb(142, 142, 147)),
    'light': (rgb(242, 242, 247), rgb(255, 255, 255), rgb(229, 229, 234), rgb(205, 205, 212), rgb(0, 0, 0), rgb(108, 108, 114)),
}
C_BLUE = rgb(10, 132, 255); C_GREEN = rgb(48, 209, 88); C_ORANGE = rgb(255, 159, 10)
C_RED = rgb(255, 69, 58); C_PURPLE = rgb(191, 90, 242); C_TEAL = rgb(64, 200, 224)
C_PINK = rgb(255, 55, 95); C_GRAY = rgb(142, 142, 147); C_CYAN = rgb(46, 183, 255)
C_WHITE = rgb(255, 255, 255)


class Screen:
    def __init__(self, theme='dark'):
        t = THEMES[theme]
        self.bg, self.card, self.group, self.sep, self.tx, self.dim = t
        self.selbg = self.sep
        self.seltx = self.tx
        self.w, self.h = LCD_W, LCD_H
        self.px = [self.bg] * (self.w * self.h)

    def _put(self, x, y, c):
        X, Y = SAFE_X + x, SAFE_Y + y
        if 0 <= X < self.w and 0 <= Y < self.h:
            self.px[Y * self.w + X] = c

    def _blend(self, x, y, fg, a):
        X, Y = SAFE_X + x, SAFE_Y + y
        if 0 <= X < self.w and 0 <= Y < self.h:
            o = Y * self.w + X
            if 0 <= x < SAFE_W and 0 <= y < SAFE_H:
                self.px[o] = blend(fg, self.px[o], a)

    def fill(self, x, y, w, h, c):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                if 0 <= xx < SAFE_W and 0 <= yy < SAFE_H:
                    self._put(xx, yy, c)

    def rrect(self, x, y, w, h, r, c):
        """Rounded rectangle over what is already there, 4x4 corner coverage like corner_cov()."""
        if 2 * r > h: r = h // 2
        if 2 * r > w: r = w // 2
        for yy in range(h):
            for xx in range(w):
                cover = 16
                # corner test, sampled 4x4
                if xx < r or xx >= w - r:
                    if yy < r or yy >= h - r:
                        cx = r if xx < r else w - 1 - r
                        cy = r if yy < r else h - 1 - r
                        inside = 0
                        for sy in range(4):
                            for sx in range(4):
                                fx = x + xx + (2 * sx + 1) / 8.0 - (x + cx)
                                fy = y + yy + (2 * sy + 1) / 8.0 - (y + cy)
                                if fx * fx + fy * fy <= r * r:
                                    inside += 1
                        cover = inside
                if cover == 0:
                    continue
                if cover >= 16:
                    self._put(x + xx, y + yy, c)
                else:
                    X, Y = SAFE_X + x + xx, SAFE_Y + y + yy
                    if 0 <= X < self.w and 0 <= Y < self.h:
                        o = Y * self.w + X
                        self.px[o] = blend(c, self.px[o], cover)

    # ---- text ----
    def zh_tr(self, s):
        return ZMAP.get(s, s)

    def face_size(self, f):
        for asc, s in ((12, 11), (15, 13), (19, 16)):
            if asc >= f['asc']:
                return s
        return SIZES[-1]

    def text_w(self, f, s):
        s = self.zh_tr(s)
        w = 0
        for ch in s:
            cp = ord(ch)
            if cp > 0x7F and cp in SLOT:
                w += self.face_size(f)
                continue
            g = f['bych'].get(cp & 0xFF)
            if g is None and f['n']:
                g = f['glyphs'][0]
            if g:
                w += g[4]
        return w

    def text(self, f, x, y, s, fg):
        s = self.zh_tr(s)
        for ch in s:
            cp = ord(ch)
            if cp > 0x7F and cp in SLOT:
                hs = self.face_size(f)
                stride = (hs + 3) // 4
                base = SLOT[cp] * hs * stride
                top = y + (f['h'] - hs) // 2
                bits = FONT_BITS[hs]
                for r in range(hs):
                    off = base + r * stride
                    for c in range(hs):
                        b = bits[off + (c >> 2)]
                        a = ALPHA[(b >> (6 - 2 * (c & 3))) & 3]
                        if a:
                            self._blend(x + c, top + r, fg, a)
                x += hs
            else:
                g = f['bych'].get(cp & 0xFF)
                if g is None and f['n']:
                    g = f['glyphs'][0]
                if not g:
                    continue
                _, off, gw, x0, adv = g
                stride = (gw + 1) // 2
                gx = x + x0
                for r in range(f['h']):
                    yy = y + r
                    if yy < 0 or yy >= SAFE_H:
                        continue
                    base = off + r * stride
                    for k in range(gw):
                        b = f['bits'][base + (k >> 1)]
                        a = (b & 15) if (k & 1) else (b >> 4)
                        if a:
                            self._blend(gx + k, yy, fg, a)
                x += adv
        return x

    def text_c(self, f, cx, y, s, fg):
        w = self.text_w(f, s)
        return self.text(f, cx - w // 2, y, s, fg)

    def text_r(self, f, rx, y, s, fg):
        w = self.text_w(f, s)
        return self.text(f, rx - w, y, s, fg)

    def icon(self, x, y, idx, col, bg):
        """icons_small 20x20, 4-bit alpha, white over the tile colour (settings_icon_line)."""
        data = ICONS_SMALL[idx]
        for r in range(20):
            row = r * ((20 + 1) // 2)
            for k in range(20):
                b = data[row + (k >> 1)]
                a = (b & 15) if (k & 1) else (b >> 4)
                if a:
                    self._put(x + k, y + r, blend(C_WHITE, col, a))

    def chevron(self, x, y, fg, bg):
        a = (0x150000, 0x5f6000, 0x0bf400, 0x01ce20, 0x002ec1, 0x0007f6, 0x002ec1, 0x01ce20, 0x0bf400, 0x5f6000, 0x150000)
        for line in range(11):
            v = a[line]
            for k in range(6):
                al = (v >> (20 - 4 * k)) & 15
                if al:
                    self._blend(x + k, y + line, fg, al)

    def image(self):
        im = Image.new('RGB', (self.w, self.h))
        im.putdata([to888(c) for c in self.px])
        return im


# ------------------------------------------------------------------ page layouts (as ui.c draws them)
def status_bar(sc):
    f_med = FONTS['med']
    sc.text(f_med, 10, 0, '12:00', sc.tx)
    # signal bars: x 134+22 + i*6, top 15-i*3, h 4+i*3, w 4
    for i in range(4):
        top = 15 - i * 3
        sc.rrect(134 + 22 + i * 6, top, 4, 4 + i * 3, 1, sc.tx if 3 > i * 3 else sc.sep)
    bx, by = 134 + 50, 5
    sc.rrect(bx, by, 26, 13, 4, sc.dim)
    sc.rrect(bx + 1, by + 1, 24, 11, 3, sc.bg)
    sc.rrect(bx + 3, by + 3, 17, 7, 2, sc.tx)
    sc.fill(bx + 26, by + 4, 2, 5, sc.dim)


def app_title(sc, t):
    fb = FONTS['big']; fm = FONTS['med']
    if sc.text_w(fb, t) <= SAFE_W - 8:
        sc.text_c(fb, SAFE_W // 2, 19, t, sc.tx)
    elif sc.text_w(fm, t) <= SAFE_W - 8:
        sc.text_c(fm, SAFE_W // 2, 22, t, sc.tx)
    else:
        sc.text_c(fm, SAFE_W // 2, 22, t, sc.tx)


def settings_screen(title, rows, sel, top=0, hint=None, theme='dark'):
    """rows: (name, value, icon_idx, colour)"""
    sc = Screen(theme)
    status_bar(sc)
    app_title(sc, title)
    fs_ = FONTS['small']; fm = FONTS['med']; ft = FONTS['tiny']
    # page-wide small decision (set_page_small)
    small = False
    for name, val, *_ in rows:
        vw = sc.text_w(fs_, val)
        if sc.text_w(fm, name) > 190 - vw - 8 - 56:
            small = True
    for r in range(5):
        i = top + r
        if i >= len(rows):
            break
        name, val, icon, col = rows[i]
        y = 52 + r * 46
        is_sel = i == sel
        last = i + 1 >= len(rows) or r + 1 >= 5
        sc.rrect(6, y, 208, 46, 14, sc.card)
        if is_sel:
            sc.rrect(8, y + 2, 204, 42, 12, sc.selbg)
        bg = sc.selbg if is_sel else sc.card
        sc.rrect(16, y + 8, 30, 30, 8, col)
        sc.icon(21, y + 13, icon, col, bg)
        vw = sc.text_w(fs_, val)
        room = 190 - vw - 8 - 56
        two = small and bool(val) and sc.text_w(fs_, name) > 190 - vw - 8 - 56
        nf = fs_ if small else fm
        ny = 4 if two else (14 if small else 12)
        nc = sc.seltx if is_sel else sc.tx
        sc.text(nf, 56, y + ny, name, nc)
        if val:
            sc.text(fs_, 190 - vw, y + (23 if two else 14), val, sc.seltx if is_sel else sc.dim)
        sc.chevron(196, y + 17, sc.seltx if is_sel else sc.dim, bg)
        if r == 4 and not is_sel and not last and i + 1 != sel:
            sc.fill(56, y + 45, 206 - 56, 1, sc.sep)
        if not is_sel and not last and i + 1 != sel:
            sc.fill(56, y + 45, 206 - 56, 1, sc.sep)
    if hint is not None:
        sc.text_c(ft, SAFE_W // 2, 286, hint, sc.dim)
    return sc


def list_screen(title, rows, sel, top=0, hint='', small=False, theme='dark'):
    """rows: (left, right); right '>' draws the chevron."""
    sc = Screen(theme)
    status_bar(sc)
    app_title(sc, title)
    fs_ = FONTS['small']; fm = FONTS['med']; ft = FONTS['tiny']
    if not small:
        for a, b in rows:
            more = b == '>'
            wb = 6 if more else sc.text_w(fs_, b)
            if sc.text_w(fm, a) + wb + 14 > 204 - 16:
                small = True
    for r in range(5):
        i = top + r
        if i >= len(rows):
            break
        a, b = rows[i]
        y = 52 + r * 44
        is_sel = i == sel
        last = i + 1 >= len(rows) or r + 1 >= 5
        more = b == '>' and True
        wb = 6 if more else sc.text_w(fs_, b)
        sc.rrect(6, y, 208, 44, 14, sc.card)
        if is_sel:
            sc.rrect(8, y + 2, 204, 40, 12, sc.selbg)
        nc = sc.seltx if is_sel else sc.tx
        rc = sc.seltx if is_sel else sc.dim
        med = not small
        nf = fm if med else fs_
        sc.text(nf, 16, y + (10 if med else 12), a, nc)
        if not more and b:
            sc.text(fs_, 204 - wb, y + 12, b, rc)
        if more:
            sc.chevron(198, y + 16, rc, sc.selbg if is_sel else sc.card)
        if not is_sel and not last and i + 1 != sel:
            sc.fill(16, y + 43, 206 - 16, 1, sc.sep)
    if hint:
        if sc.text_w(ft, hint) <= SAFE_W - 8:
            sc.text_c(ft, SAFE_W // 2, 280, hint, sc.dim)
        else:  # list_hint(): two lines broken at the spaced-out keys nearest the middle
            n = len(hint)
            best, bd = -1, 9999
            for k in range(1, n - 1):
                if hint[k] == ' ' and hint[k - 1] == ' ' and hint[k + 1] == ' ':
                    d = abs(k - n // 2)
                    if d < bd:
                        bd, best = d, k
            if best < 0:
                best = hint.rfind(' ', 0, n // 2 + 1)
            l1 = hint[:best].rstrip() if best > 0 else hint
            l2 = hint[best:].strip() if best > 0 else ''
            sc.text_c(ft, SAFE_W // 2, 280, l1, sc.dim)
            if l2:
                sc.text_c(ft, SAFE_W // 2, 295, l2, sc.dim)
    return sc


# ------------------------------------------------------------------ screens
SETTINGS_ROOT = [
    ('Channel', '', IC_RADIO, C_BLUE),
    ('FM', '', IC_FM, C_PINK),
    ('DMR & digital', '', IC_P25, C_PURPLE),
    ('Display & sound', '', IC_WEATHER, C_ORANGE),
    ('Lock & power', '', IC_TOOLS, C_RED),
    ('Scan & more', '', IC_GPS, C_GREEN),
    ('Keys', '', IC_RADIO, C_TEAL),
    ('Zones & region', '', IC_ZONES, C_TEAL),
    ('About', '', IC_RADIO, C_GRAY),
]
DISPLAY1 = [
    ('Theme', 'Dark', IC_SETTINGS, C_PURPLE),
    ('Brightness', '100%', IC_WEATHER, C_ORANGE),
    ('Backlight', '30 s', IC_WEATHER, C_PURPLE),
    ('When idle', 'Dim', IC_WEATHER, C_GRAY),
    ('LED', 'RX/TX', IC_WEATHER, C_GREEN),
    ('Clock', '24 h', IC_RECENT, C_TEAL),
    ('Time zone', 'China', IC_RECENT, C_ORANGE),
    ('Start-up sound', 'On', IC_FM, C_PINK),
    ('End beep', 'Off', IC_FM, C_GREEN),
    ('Beep level', 'Mid', IC_FM, C_PINK),
]
CHANNEL = [
    ('Mode', 'FM', IC_RADIO, C_BLUE),
    ('Squelch', '4', IC_SCOPE, C_BLUE),
    ('Step', '12.5k', IC_DUAL, C_GREEN),
    ('Width', 'Wide', IC_SCOPE, C_TEAL),
    ('Offset', 'Off', IC_REPEAT, C_ORANGE),
    ('ARS', 'Off', IC_REPEAT, C_ORANGE),
    ('TX power', 'High', IC_REPEAT, C_RED),
    ('High power', 'Full', IC_REPEAT, C_RED),
    ('TX limit', '5 min', IC_RECENT, C_RED),
    ('Busy lock', 'Off', IC_RADIO, C_ORANGE),
]
APRS_SETUP = [
    ('Beacon', '5 min'),
    ('Smart profile', 'Walking'),
    ('Format', 'Compressed'),
    ('FEC', 'AX.25'),
    ('Symbol (SSID)', 'House'),
    ('Altitude', 'Off'),
    ('DAO precision', 'Off'),
    ('Mic-E status', 'Off duty'),
    ('Digipeater', 'WIDE1-1'),
    ('Status beacon', 'Each one'),
    ('Answer queries', 'On'),
    ('Message chime', 'On'),
    ('Packet sound', 'On'),
    ('TX delay', '300 ms'),
    ('Comment', '(none)'),
]
TOOLS = [
    ('Signal graph', '>'),
    ('Tone scan', '>'),
    ('Reverse', 'Off'),
    ('Talkaround', 'Off'),
    ('Morse', '>'),
    ('S-meter', '>'),
    ('Waypoints', '>'),
    ('DTMF dialer', '>'),
    ('Network', '>'),
    ('GPS track', '>'),
]
EDIT_CH = [
    ('Name', 'BI1BIF'),
    ('Receive', '438.50000'),
    ('Transmit', '438.50000'),
    ('Mode', 'FM'),
    ('Width', 'Wide'),
    ('RX tone', 'Off'),
    ('TX tone', 'Off'),
    ('Power', 'High'),
    ('Scan', 'On'),
    ('Squelch', '4'),
]

screens = {}
screens['set_root'] = settings_screen('Settings', SETTINGS_ROOT, sel=3, top=0, hint='DM-32  WaveX 1.7')
screens['set_disp1'] = settings_screen('Display & sound', DISPLAY1, sel=2, top=0,
                                      hint='OK P2: next   P1: back one   #: Dark')
screens['set_disp2'] = settings_screen('Display & sound', DISPLAY1, sel=6, top=5,
                                      hint='OK P2: next   P1: back one   #: Dark')
screens['set_chan'] = settings_screen('Channel', CHANNEL, sel=0, top=0,
                                      hint='OK P2: next   P1: back one   #: FM')
screens['aprs1'] = list_screen('APRS setup', APRS_SETUP, sel=4, top=0, small=True, hint=None)
# APRS setup draws its own bottom lines (aprs_setup_draw)
sc = screens['aprs1']
sc.text_c(FONTS['tiny'], SAFE_W // 2, 272, 'AX.25 0  FX.25 0  IL2P 0  RS 0', C_CYAN)
sc.text_c(FONTS['tiny'], SAFE_W // 2, 290, 'OK P2: next  P1: back  Back: save', sc.dim)
screens['aprs2'] = list_screen('APRS setup', APRS_SETUP, sel=7, top=5, small=True, hint=None)
sc = screens['aprs2']
sc.text_c(FONTS['tiny'], SAFE_W // 2, 272, 'AX.25 0  FX.25 0  IL2P 0  RS 0', C_CYAN)
sc.text_c(FONTS['tiny'], SAFE_W // 2, 290, 'OK P2: next  P1: back  Back: save', sc.dim)
screens['tools'] = list_screen('Tools', TOOLS, sel=0, top=0, hint='OK: open   #: GO TO   *: delete   0: rename')
screens['edit_ch'] = list_screen('Edit channel', EDIT_CH, sel=3, top=0, hint='')

# ------------------------------------------------------------------ zoom strip (3x) of settings rows
zoom_crop = (8, 52 + 46 * 2, 232, 52 + 46 * 4)   # rows 2-3 of the Display & sound page


def b64png(im, scale=1, crop=None):
    if crop:
        im = im.crop(crop)
    if scale != 1:
        im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    buf = io.BytesIO()
    im.save(buf, 'PNG', optimize=True)
    return 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode('ascii')


imgdata = {}
for k in ('set_root', 'set_disp1', 'set_disp2', 'set_chan', 'aprs1', 'aprs2', 'tools', 'edit_ch'):
    imgdata[k] = b64png(screens[k].image())
zoom = b64png(screens['set_disp1'].image(), 3, zoom_crop)

# ------------------------------------------------------------------ numbers
batch = []
for l in io.open(os.path.join(HERE, 'zh_pairs_v18.tsv'), encoding='utf-8'):
    l = l.rstrip('\n')
    if '\t' in l:
        e, z = l.split('\t', 1)
        batch.append((e, z))
base_pairs = []
for l in io.open(os.path.join(HERE, 'zh_pairs.tsv'), encoding='utf-8'):
    l = l.rstrip('\n')
    if '\t' in l:
        base_pairs.append(tuple(l.split('\t', 1)))
base_keys = {e for e, _ in base_pairs}
added = []
seen = set()
for e, z in batch:
    if e in base_keys or e in seen:
        continue
    seen.add(e)
    added.append((e, z))
added.sort(key=lambda p: p[0].encode())
FONT2 = sum(len(FONT_BITS[s]) for s in SIZES)
FONT4 = NGLYPH * sum(s * ((s + 1) // 2) for s in SIZES)
BIN = os.path.getsize(os.path.join(ROOT, 'v18', 'src', 'build', 'wavex-dm32.bin'))
LIMIT = 0xDC000

rows_html = ''
for i, (e, z) in enumerate(added):
    rows_html += '<tr><td>%s</td><td class="zh">%s</td></tr>' % (
        e.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;'), z)


def card(img, title, note, keys=()):
    return '''<div class="shot"><div class="cap">%s</div><img src="%s" width="240" height="320" alt="%s"><div class="note">%s</div></div>''' % (title, imgdata[img], title, note)


html = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>WaveX DM-32 子菜单汉化 + 2bpp 字库预览</title>
<style>
  :root { --bg:#f3f4f6; --card:#fff; --ink:#1f2430; --dim:#5b6472; --line:#e3e6ec; --accent:#0a6cff; --ok:#0a7a4b; }
  * { box-sizing:border-box; }
  body { margin:0; background:var(--bg); color:var(--ink); font:15px/1.7 "Microsoft YaHei","PingFang SC",system-ui,sans-serif; }
  .wrap { max-width: 1040px; margin: 0 auto; padding: 26px 20px 60px; }
  h1 { font-size: 25px; margin: 0 0 6px; }
  .sub { color: var(--dim); margin: 0 0 18px; }
  .lead { background:#fff; border:1px solid var(--line); border-left:4px solid var(--accent); border-radius:10px; padding:14px 18px; margin:0 0 20px; }
  .lead ul { margin:8px 0 0; padding-left:20px; }
  .stats { display:grid; grid-template-columns:repeat(4,1fr); gap:12px; margin:0 0 22px; }
  .stat { background:#fff; border:1px solid var(--line); border-radius:10px; padding:12px 14px; }
  .stat b { display:block; font-size:20px; }
  .stat span { color:var(--dim); font-size:13px; }
  h2 { font-size:20px; margin:30px 0 10px; padding-bottom:6px; border-bottom:2px solid var(--line); }
  h2 span { font-weight:400; color:var(--dim); font-size:14px; margin-left:8px; }
  .shots { display:flex; flex-wrap:wrap; gap:22px; }
  .shot { width:268px; }
  .shot .cap { font-size:13px; color:var(--dim); margin-bottom:6px; }
  .shot img { display:block; border-radius:10px; border:1px solid #c9ced8; box-shadow:0 6px 18px rgba(10,20,40,.18); }
  .shot .note { font-size:12px; color:var(--dim); margin-top:6px; line-height:1.55; }
  .card { background:#fff; border:1px solid var(--line); border-radius:12px; padding:16px 18px; margin:0 0 18px; }
  .zoom { overflow:auto; background:#000; border-radius:8px; border:1px solid #c9ced8; padding:6px; }
  .zoom img { display:block; image-rendering:pixelated; }
  table { width:100%; border-collapse:collapse; font-size:13px; }
  th,td { padding:5px 8px; border-bottom:1px solid var(--line); text-align:left; }
  th { background:#f7f8fa; position:sticky; top:0; }
  td.zh { color:#0a3d91; }
  .pairgrid { columns:2; column-gap:24px; }
  .pairgrid table { font-size:13px; }
  details { background:#fff; border:1px solid var(--line); border-radius:10px; padding:10px 14px; }
  summary { cursor:pointer; font-weight:600; }
  code { background:#f1f3f7; border-radius:4px; padding:1px 5px; font-family:Consolas,monospace; font-size:.92em; }
  .warn { background:#fff8e6; border:1px solid #f0d58a; border-radius:10px; padding:12px 16px; font-size:14px; }
  .warn b { color:#8a5a00; }
</style>
</head>
<body>
<div class="wrap">
  <h1>WaveX DM-32 1.8 · 小字号 2bpp 汉化预览</h1>
  <p class="sub">WaveX DM-32 1.8 · 240×320 · 中文字模 11/13/16 px（比 1.7 版 12/15/19 小一档） · 主题 WaveX 深色 · 按固件真实字模、真实配色、真实行高与边距逐像素渲染（非字体近似）</p>

  <div class="stats">
    <div class="stat"><b>__NPAIR__ 条</b><span>译表条目（含 1.8 新增 __NADDED__ 条）</span></div>
    <div class="stat"><b>__NGLYPH__ 字</b><span>汉字字模（2bpp）</span></div>
    <div class="stat"><b>__FONT2__ B</b><span>2bpp 三档字库 11/13/16 px（同字数 4bpp 需 __FONT4__ B）</span></div>
    <div class="stat"><b>__BIN__ B</b><span>固件体积 / 上限 __LIMIT__ B（余 __FREE__ B）</span></div>
  </div>

  <div class="lead">
    <b>这一版做了什么</b>
    <ul>
      <li><b>字号比 1.7 版更小</b>：中文字模 11/13/16 px（1.7 版 12/15/19），按字体 ascent 映射：f_tiny→11、f_small/f_pill→13、f_med/f_big→16，长中文标签更不易挤出按钮与行宽。</li>
      <li><b>原版程序零改动</b>：未删游戏、未打任何第三方补丁，仅新增 <code>zh.c/zh.h/zh_data.h</code> 与 <code>gfx.c</code> 三处文本绘制钩子。</li>
      <li><b>补齐 1.8 新条目</b>：在 697 条既有译文上新增 __NADDED__ 条 1.8 界面文案（PTT B、D-STAR 频偏、房间搜索、位置/天气等）。</li>
      <li><b>下面每张屏都是按固件渲染路径模拟的真机画面</b>：字符串走 <code>zh_tr()</code> 精确查表，命中后按 2bpp 字模 + RGB565 混色绘制；没命中的保持英文，所以也能看到还差哪些。</li>
    </ul>
  </div>

  <h2>1 设置 · 一级与下级页面<span>一级分组名原有，二级取值是这次新增</span></h2>
  <div class="shots">
    __SHOT_ROOT__
    __SHOT_DISP1__
    __SHOT_DISP2__
    __SHOT_CHAN__
  </div>

  <h2>2 APRS 设置页与工具列表<span>列表布局（行高 44、列表页统一字号）</span></h2>
  <div class="shots">
    __SHOT_APRS1__
    __SHOT_APRS2__
    __SHOT_TOOLS__
    __SHOT_EDIT__
  </div>

  <h2>3 2bpp 放大 3 倍看边缘<span>显示与声音页第 3、4 行（背光 30秒 / 空闲时 较暗）</span></h2>
  <div class="card">
    <div class="zoom"><img src="__ZOOM__" alt="2bpp 3x zoom"></div>
    <p class="sub" style="margin:8px 0 0">只有笔画边缘的过渡像素从 16 级变成 4 级（0/5/10/15）；字宽、行高、排版位置不变。19 px 与 15 px 的观感与 4bpp 很接近，12 px 底部提示行需要在真机上再确认。</p>
  </div>

  <h2>4 新增译文清单<span>共 __NADDED__ 条，按英文排序</span></h2>
  <details>
    <summary>展开全部 __NADDED__ 条</summary>
    <div class="pairgrid" style="margin-top:8px">
      <table>
        <tr><th>English</th><th>中文</th></tr>
        __ROWS__
      </table>
    </div>
  </details>

  <h2>5 还没做的与注意事项<span>避免误读预览</span></h2>
  <div class="warn">
    <b>1. 动态拼接的底部提示行仍是英文。</b>设置页底部那行是运行时拼出来的（如 <code>"OK P2: next   P1: back one   #: " + 当前首值</code>），<code>zh_tr()</code> 只做整串精确匹配，所以像“OK P2: next   P1: back one   #: FM”匹配不到，保持英文；要修需要改 <code>ui.c</code> 或让 <code>zh_tr()</code> 支持前缀/子串翻译。预览里如实画出了英文，没有修饰。<br>
    <b>2. 仍有一千多条未译：</b>长句提示、状态/错误消息、单位与数字格式串、业余无线电缩写、城市/月份/呼号等。本轮优先做了“菜单子级”的标签和取值。<br>
    <b>3. 空间只剩 __FREE__ B。</b>2bpp 省下的约 51 KB 已经全部用于新字模和译文；再往下加就必须二选一：删游戏区（实测 +7,948 B）或取消 12 px 汉字的 2bpp 字模（省约 17.7 KB，但 12 px 提示/状态行会退回英文）。<br>
    <b>4. 预览不是刷机包。</b>本轮只重新编译了 <code>v17/src/build/wavex-dm32.bin</code>，尚未重打四个刷机页、总览和压缩包，也还没上真机验证 dPMR 与 12 px 小字。
  </div>
</div>
</body>
</html>
'''

html = html.replace('__SHOT_ROOT__', card('set_root', '设置 · 一级', '分组名原有译文；选中“显示与声音”。底部为固件版本串（英文）。'))
html = html.replace('__SHOT_DISP1__', card('set_disp1', '设置 › 显示与声音（上）', '主题 深色 / 背光 30秒 / 空闲时 较暗 / 指示灯 收/发。底部提示行是动态拼接，仍英文。'))
html = html.replace('__SHOT_DISP2__', card('set_disp2', '设置 › 显示与声音（下）', '时钟 24小时 / 时区 中国 / 开机音 开 / 结束提示 关 / 提示音音量 中。'))
html = html.replace('__SHOT_CHAN__', card('set_chan', '设置 › 频道', '模式 FM / 静噪 4 / 步进 12.5k（数值与缩写保留）/ 带宽 宽 / 频差 关。'))
html = html.replace('__SHOT_APRS1__', card('aprs1', 'APRS 设置（上）', '信标 5分钟 / 智能模式 步行 / 格式 压缩 / FEC AX.25 / 图标(SSID) 房屋。底部统计行走原固件 ASCII 字模。'))
html = html.replace('__SHOT_APRS2__', card('aprs2', 'APRS 设置（下）', '海拔 关 / DAO精度 关 / Mic-E状态 下班 / 数字中继 WIDE1-1 / 状态信标 每次。'))
html = html.replace('__SHOT_TOOLS__', card('tools', '工具列表', '信号曲线 / 亚音扫描 / 倒频 关 / 直通 关 / 摩斯。'))
html = html.replace('__SHOT_EDIT__', card('edit_ch', '编辑信道', '名称 / 接收 / 发射 / 模式 / 带宽 宽 / 接收亚音 关 / 发射亚音 关 / 功率 高 等。'))
html = html.replace('__ZOOM__', zoom)
html = html.replace('__ROWS__', rows_html)
html = html.replace('__NPAIR__', str(ZH_NPAIR)).replace('__NGLYPH__', str(NGLYPH)).replace('__FONT2__', '{:,}'.format(FONT2)).replace('__FONT4__', '{:,}'.format(FONT4))
html = html.replace('__BIN__', '{:,}'.format(BIN)).replace('__LIMIT__', '{:,}'.format(LIMIT))
html = html.replace('__FREE__', '{:,}'.format(LIMIT - BIN)).replace('__NADDED__', str(len(added)))

out = os.path.join(ROOT, 'WaveX-DM32-1.8-汉化预览.html')
io.open(out, 'w', encoding='utf-8', newline='\n').write(html)
print('wrote', out, os.path.getsize(out), 'bytes')
print('pairs', ZH_NPAIR, 'glyphs', NGLYPH, 'added', len(added), 'font2', FONT2, 'font4', FONT4, 'bin', BIN, 'free', LIMIT - BIN)
