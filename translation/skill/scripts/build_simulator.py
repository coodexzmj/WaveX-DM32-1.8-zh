# -*- coding: utf-8 -*-
"""Build a single-file interactive DM-32 simulator (no external assets).

Screens are rendered with the real firmware 2bpp glyphs, RGB565 blending and
geometry (reusing the renderer in preview_zh2_menus.py).  Every navigation
state is baked into a PNG data URI; JS swaps them in response to the radio
keys.  Output: WaveX-DM32-模拟器-2bpp.html
"""
import base64, io, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'v17', 'src', 'src')

# reuse the renderer (everything before the page-layout section)
p = os.path.join(HERE, 'preview_zh2_menus.py')
src = io.open(p, encoding='utf-8').read()
head = src.split('# ------------------------------------------------------------------ screens', 1)[0]
ns = {'__file__': p, '__name__': 'renderer'}
exec(compile(head, p, 'exec'), ns)

Screen = ns['Screen']; FONTS = ns['FONTS']; SAFE_X = ns['SAFE_X']; SAFE_Y = ns['SAFE_Y']
SAFE_W = ns['SAFE_W']; SAFE_H = ns['SAFE_H']; ZMAP = ns['ZMAP']
status_bar = ns['status_bar']; app_title = ns['app_title']
settings_screen = ns['settings_screen']; list_screen = ns['list_screen']
ICONS_SMALL = ns['ICONS_SMALL']; blend = ns['blend']; C_WHITE = ns['C_WHITE']
C_CYAN = ns['C_CYAN']; C_GRAY = ns['C_GRAY']; rgb = ns['rgb']
(IC_RADIO, IC_SCOPE, IC_SCAN, IC_CHAT, IC_CONTACTS, IC_RECENT, IC_ZONES, IC_CHANNELS,
 IC_GPS, IC_APRS, IC_SAT, IC_FM, IC_WEATHER, IC_REPEAT, IC_TOOLS, IC_SETTINGS,
 IC_PAGER, IC_P25, IC_DUAL, IC_GAME, IC_PHONE, IC_IMAGE, IC_MAIL) = range(23)
C_BLUE, C_GREEN, C_ORANGE, C_RED, C_PURPLE, C_TEAL, C_PINK = (
    rgb(10,132,255), rgb(48,209,88), rgb(255,159,10), rgb(255,69,58),
    rgb(191,90,242), rgb(64,200,224), rgb(255,55,95))

# ------------------------------------------------------------------ pages
SETTINGS_ROOT = [
    ('Channel', '', IC_RADIO, C_BLUE), ('FM', '', IC_FM, C_PINK),
    ('DMR & digital', '', IC_P25, C_PURPLE), ('Display & sound', '', IC_WEATHER, C_ORANGE),
    ('Lock & power', '', IC_TOOLS, C_RED), ('Scan & more', '', IC_GPS, C_GREEN),
    ('Keys', '', IC_RADIO, C_TEAL), ('Zones & region', '', IC_ZONES, C_TEAL),
    ('About', '', IC_RADIO, C_GRAY),
]
DISPLAY1 = [
    ('Theme', 'Dark', IC_SETTINGS, C_PURPLE), ('Brightness', '100%', IC_WEATHER, C_ORANGE),
    ('Backlight', '30 s', IC_WEATHER, C_PURPLE), ('When idle', 'Dim', IC_WEATHER, C_GRAY),
    ('LED', 'RX/TX', IC_WEATHER, C_GREEN), ('Clock', '24 h', IC_RECENT, C_TEAL),
    ('Time zone', 'China', IC_RECENT, C_ORANGE), ('Start-up sound', 'On', IC_FM, C_PINK),
    ('End beep', 'Off', IC_FM, C_GREEN), ('Beep level', 'Mid', IC_FM, C_PINK),
]
CHANNEL = [
    ('Mode', 'FM', IC_RADIO, C_BLUE), ('Squelch', '4', IC_SCOPE, C_BLUE),
    ('Step', '12.5k', IC_DUAL, C_GREEN), ('Width', 'Wide', IC_SCOPE, C_TEAL),
    ('Offset', 'Off', IC_REPEAT, C_ORANGE), ('ARS', 'Off', IC_REPEAT, C_ORANGE),
    ('TX power', 'High', IC_REPEAT, C_RED), ('High power', 'Full', IC_REPEAT, C_RED),
    ('TX limit', '5 min', IC_RECENT if False else IC_RECENT, C_RED), ('Busy lock', 'Off', IC_RADIO, C_ORANGE),
]
APRS_SETUP = [
    ('Beacon', '5 min'), ('Smart profile', 'Walking'), ('Format', 'Compressed'),
    ('FEC', 'AX.25'), ('Symbol (SSID)', 'House'), ('Altitude', 'Off'),
    ('DAO precision', 'Off'), ('Mic-E status', 'Off duty'), ('Digipeater', 'WIDE1-1'),
    ('Status beacon', 'Each one'), ('Answer queries', 'On'), ('Message chime', 'On'),
    ('Packet sound', 'On'), ('TX delay', '300 ms'), ('Comment', '(none)'),
]
TOOLS = [
    ('Signal graph', '>'), ('Tone scan', '>'), ('Reverse', 'Off'), ('Talkaround', 'Off'),
    ('Morse', '>'), ('S-meter', '>'), ('Waypoints', '>'), ('DTMF dialer', '>'),
    ('Network', '>'), ('GPS track', '>'),
]
EDIT_CH = [
    ('Name', 'BI1BIF'), ('Receive', '438.50000'), ('Transmit', '438.50000'),
    ('Mode', 'FM'), ('Width', 'Wide'), ('RX tone', 'Off'), ('TX tone', 'Off'),
    ('Power', 'High'), ('Scan', 'On'), ('Squelch', '4'),
]
FM_SET = [('Frequency', '107.90'), ('Volume', '12'), ('Squelch', '4'), ('Stereo', 'Off'),
          ('RDS', 'Off'), ('Scan', 'All'), ('Memory', 'CH-01')]
LOCK_SET = [('Lock', 'Off'), ('Power off', 'Auto'), ('Auto off', '10 min'), ('Password', 'Off'),
            ('Busy lock', 'Off'), ('Key lock', 'Keypad')]
SCAN_SET = [('Scan mode', 'Hold'), ('Resume', '2 s'), ('Stop on', 'Busy'), ('Priority', 'Off'),
            ('Backlight', 'On'), ('Beep', 'On')]
KEYS_SET = [('Side key 1', 'Scan'), ('Side key 2', 'Monitor'), ('Short press', 'Squelch'),
            ('Long press', 'Torch'), ('Dial', 'Volume'), ('P1', 'Zone up')]
ZONE_SET = [('Zone', 'Home'), ('Region', 'China'), ('Band plan', 'Standard'), ('APRS path', 'WIDE1-1'),
            ('GPS', 'On'), ('Time source', 'GPS')]
ABOUT_SET = [('Model', 'DM-32'), ('Firmware', 'WaveX 1.7'), ('Chinese', '2bpp 492'), ('Build', 'Dec 21'),
             ('Callsign', 'BI1BIF'), ('Codec', 'NRFB 050')]

PAGES = {
    'settings': dict(title='Settings', kind='settings', rows=SETTINGS_ROOT, hint='DM-32  WaveX 1.7',
                     links={0:'channel', 1:'fm', 2:'dmr', 3:'display', 4:'lock', 5:'scan', 6:'keys', 7:'zone', 8:'about'}),
    'display': dict(title='Display & sound', kind='settings', rows=DISPLAY1, hint='OK P2: next   P1: back one   #: Dark'),
    'channel': dict(title='Channel', kind='settings', rows=CHANNEL, hint='OK P2: next   P1: back one   #: FM'),
    'fm': dict(title='FM', kind='settings', rows=FM_SET, hint='OK P2: next   P1: back one   #: Off'),
    'dmr': dict(title='DMR & digital', kind='settings', rows=[('Mode','DMR',IC_P25,C_PURPLE),('Color code','1',IC_DUAL,C_TEAL),('TG','1',IC_RADIO,C_BLUE),('Slot','1',IC_DUAL,C_TEAL),('Alias','On',IC_CONTACTS,C_ORANGE),('Send alias','On',IC_CONTACTS,C_ORANGE)], hint='OK P2: next   P1: back one   #: DMR'),
    'lock': dict(title='Lock & power', kind='settings', rows=LOCK_SET, hint='OK P2: next   P1: back one   #: Off'),
    'scan': dict(title='Scan & more', kind='settings', rows=SCAN_SET, hint='OK P2: next   P1: back one   #: Hold'),
    'keys': dict(title='Keys', kind='settings', rows=KEYS_SET, hint='OK P2: next   P1: back one   #: Scan'),
    'zone': dict(title='Zones & region', kind='settings', rows=ZONE_SET, hint='OK P2: next   P1: back one   #: Home'),
    'about': dict(title='About', kind='settings', rows=ABOUT_SET, hint='WaveX 1.7  Chinese 2bpp'),
    'aprs': dict(title='APRS setup', kind='aprs', rows=APRS_SETUP, hint=None),
    'tools': dict(title='Tools', kind='list', rows=TOOLS, hint='OK: open   #: GO TO   *: delete   0: rename'),
    'edit_ch': dict(title='Edit channel', kind='list', rows=EDIT_CH, hint=''),
}

MENU = [
    ('Radio', IC_RADIO), ('Channels', IC_CHANNELS), ('Zones', IC_ZONES), ('Scan', IC_SCAN),
    ('APRS', IC_APRS), ('GPS', IC_GPS), ('Messages', IC_CHAT), ('Contacts', IC_CONTACTS),
    ('Weather', IC_WEATHER), ('Tools', IC_TOOLS), ('Settings', IC_SETTINGS), ('FM', IC_FM),
]
MENU_LINK = {'Channels':'edit_ch', 'APRS':'aprs', 'Tools':'tools', 'Settings':'settings'}

# alternate values for demo cycling (only the selected row is altered)
VALS = {
    'display': {0:['Light','Dark'], 1:['75%','100%'], 2:['1 min','30 s'], 3:['Off','Dim'], 4:['TX','RX/TX'], 5:['12 h','24 h'], 6:['UTC','China'], 7:['Off','On'], 8:['On','Off'], 9:['High','Mid']},
    'channel': {0:['DMR','FM'], 1:['3','4'], 2:['25k','12.5k'], 3:['Narrow','Wide'], 4:['On','Off'], 5:['On','Off'], 6:['Low','High'], 7:['Mid','Full'], 8:['10 min','5 min'], 9:['On','Off']},
    'fm': {3:['On','Off'], 4:['On','Off'], 5:['Memory','All']},
    'dmr': {1:['2','1'], 2:['2','1'], 3:['2','1'], 4:['Off','On'], 5:['Off','On']},
    'lock': {0:['Keypad','Off'], 2:['5 min','10 min'], 3:['On','Off'], 4:['On','Off']},
    'scan': {0:['Scan','Hold'], 1:['5 s','2 s'], 2:['Off','Busy'], 3:['On','Off'], 5:['Off','On']},
    'keys': {0:['Torch','Scan'], 1:['Scan','Monitor'], 3:['Squelch','Torch'], 4:['Channel','Volume']},
    'zone': {0:['Outing','Home'], 2:['Wide','Standard'], 4:['Off','On'], 5:['Manual','GPS']},
    'about': {4:['BI1XXX','BI1BIF']},
    'aprs': {0:['10 min','5 min'], 1:['Bike','Walking'], 2:['Uncompressed','Compressed'], 3:['FX.25','AX.25'], 4:['Car','House'], 5:['On','Off'], 6:['On','Off'], 7:['At work','Off duty'], 8:['WIDE2-1','WIDE1-1'], 9:['Every 30m','Each one'], 10:['Off','On'], 11:['Off','On'], 12:['Off','On'], 13:['500 ms','300 ms']},
    'tools': {2:['On','Off'], 3:['On','Off']},
    'edit_ch': {0:['BI1BIF-2','BI1BIF'], 2:['439.50000','438.50000'], 3:['DMR','FM'], 4:['Narrow','Wide'], 5:['88.5','Off'], 6:['88.5','Off'], 7:['Low','High'], 8:['Off','On']},
}

# ------------------------------------------------------------------ renderers
def draw_icons(sc, sel):
    sc.text_c(FONTS['med'], SAFE_W // 2, 19, 'Menu', sc.tx)
    for i, (name, ic) in enumerate(MENU):
        r, c = divmod(i, 4)
        x, y = 10 + c * 52, 50 + r * 56
        on = i == sel
        sc.rrect(x, y, 50, 54, 12, sc.selbg if on else sc.card)
        col = (C_BLUE, C_PINK, C_PURPLE, C_ORANGE, C_RED, C_GREEN, C_TEAL, C_CYAN)[i % 8]
        sc.rrect(x+11, y+6, 28, 28, 8, col)
        sc.icon(x+14, y+9, ic, col, sc.selbg if on else sc.card)
        sc.text_c(FONTS['tiny'], x+25, y+39, name, sc.seltx if on else sc.dim)


def draw_home(sc):
    fm = FONTS['med']; fb = FONTS['big']
    sc.text(fm, 10, 0, '12:00', sc.tx)
    sc.text(FONTS['small'], 150, 4, 'BI1BIF', C_CYAN)
    sc.text(fb, 12, 46, '438.50000', sc.tx)
    sc.text(FONTS['small'], 14, 88, 'CH-01   FM   Wide', C_GREEN)
    sc.rrect(6, 128, 208, 54, 12, sc.card)
    sc.text(FONTS['small'], 16, 136, 'CQ CQ CQ  DE BI1BIF', sc.tx)
    sc.text(FONTS['tiny'], 16, 158, 'APRS 5 min   WIDE1-1', sc.dim)
    sc.rrect(6, 196, 208, 46, 12, sc.card)
    sc.text(FONTS['small'], 16, 203, 'Word: W1AW', sc.tx)
    sc.text(FONTS['tiny'], 16, 224, '440  DMR  TS1  TG1', sc.dim)
    for i in range(4):
        top = 15 - i*3
        sc.rrect(156+i*6, top, 4, 4+i*3, 1, sc.tx if i < 3 else sc.sep)
    bx, by = 184, 5
    sc.rrect(bx, by, 26, 13, 4, sc.dim)
    sc.rrect(bx+3, by+3, 17, 7, 2, sc.tx)
    sc.text_c(FONTS['tiny'], SAFE_W//2, 278, 'P1 Menu   P2 Scan   # APRS', sc.dim)
    sc.text_c(FONTS['tiny'], SAFE_W//2, 294, 'WaveX 1.7 · Chinese 2bpp', C_CYAN)


def render(page, sel=0, alt=None, theme='dark'):
    sc = Screen(theme)
    if page == 'home':
        draw_home(sc); return sc
    if page == 'menu':
        draw_icons(sc, sel); return sc
    cfg = PAGES[page]
    if cfg['kind'] == 'settings':
        rows = [tuple(r) if len(r) >= 4 else tuple(r) + (IC_SETTINGS, C_TEAL) for r in cfg['rows']]
    else:
        rows = [tuple(r[:2]) for r in cfg['rows']]
    if alt is not None and page in VALS and sel in VALS[page]:
        vals = VALS[page][sel]
        rows[sel] = (rows[sel][0], vals[alt % len(vals)]) + tuple(rows[sel][2:])
    top = max(0, min(sel - 4, len(rows) - 5))
    if cfg['kind'] == 'settings':
        return settings_screen(cfg['title'], rows, sel, top, cfg['hint'], theme)
    if cfg['kind'] == 'aprs':
        s = list_screen(cfg['title'], rows, sel, top, None, small=True, theme=theme)
        s.text_c(FONTS['tiny'], SAFE_W//2, 272, 'AX.25 0  FX.25 0  IL2P 0  RS 0', C_CYAN)
        s.text_c(FONTS['tiny'], SAFE_W//2, 290, 'OK P2: next  P1: back  Back: save', s.dim)
        return s
    return list_screen(cfg['title'], rows, sel, top, cfg['hint'], theme=theme)


def b64(im):
    buf = io.BytesIO(); im.save(buf, 'PNG', optimize=True)
    return 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode('ascii')


# bake every state
IMG = {}
IMG['home'] = b64(render('home').image())
for sel in range(len(MENU)):
    IMG['menu:%d' % sel] = b64(render('menu', sel).image())
for page, cfg in PAGES.items():
    for sel in range(len(cfg['rows'])):
        IMG['%s:%d' % (page, sel)] = b64(render(page, sel).image())
        if page in VALS and sel in VALS[page] and len(VALS[page][sel]) > 1:
            IMG['%s:%d:1' % (page, sel)] = b64(render(page, sel, 1).image())
print('images', len(IMG), 'base64 MB', round(sum(len(v) for v in IMG.values())/1048576, 2))

# ------------------------------------------------------------------ html shell
html = r'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>WaveX DM-32 真机模拟器 · 2bpp 汉化</title>
<style>
:root{--ink:#1d2230;--dim:#697386;--line:#dfe3ea;--bg:#eef1f6;--acc:#0a6cff}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.65 "Microsoft YaHei","PingFang SC",system-ui,sans-serif}
.wrap{max-width:1080px;margin:0 auto;padding:22px 18px 60px}
h1{font-size:23px;margin:0 0 4px}.sub{color:var(--dim);margin:0 0 18px}
.stage{display:flex;gap:34px;flex-wrap:wrap;align-items:flex-start}
.radio{width:326px;background:linear-gradient(160deg,#2d3139,#171a20 60%);border-radius:30px 30px 46px 46px;padding:30px 18px 22px;box-shadow:0 22px 44px rgba(8,14,26,.4),inset 0 2px 0 rgba(255,255,255,.12);position:relative}
.ant{position:absolute;top:-42px;right:34px;width:16px;height:48px;background:linear-gradient(90deg,#5c626c,#252930);border-radius:6px 6px 0 0;transform:rotate(9deg);transform-origin:bottom}
.ant:after{content:"";position:absolute;top:-9px;left:1px;width:14px;height:12px;background:#3a3f48;border-radius:4px}
.spk{display:flex;gap:5px;justify-content:center;margin:0 0 16px}
.spk i{width:4px;height:4px;border-radius:50%;background:#0c0e12;box-shadow:inset 0 1px 1px rgba(255,255,255,.1)}
.screen{width:240px;height:320px;margin:0 auto;border:3px solid #0a0c10;border-radius:5px;background:#000;position:relative;box-shadow:0 0 0 3px #3b4049,0 4px 14px rgba(0,0,0,.6)}
.screen img{display:block;width:240px;height:320px;image-rendering:pixelated}
.brand{text-align:center;color:#b9c0cc;font-size:12px;letter-spacing:2px;margin:14px 0 12px}
.pad{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}
.key{background:linear-gradient(#4a505a,#32363e);border:1px solid #5d6470;border-bottom:2px solid #15181d;border-radius:9px;color:#e7ebf2;font:600 15px/1 system-ui,sans-serif;height:42px;cursor:pointer;user-select:none}
.key:active{transform:translateY(2px);background:#5b6270}
.key.wide{grid-column:span 2}.key.nav{background:linear-gradient(#585f6b,#383d47)}
.key.side{background:linear-gradient(#3f454e,#292d34);font-size:12px;height:34px}
.sidewrap{display:flex;gap:10px;justify-content:center;margin-top:10px}
.sidewrap .key{flex:1}
.info{flex:1;min-width:300px;max-width:620px}
.card{background:#fff;border:1px solid var(--line);border-radius:12px;padding:15px 18px;margin-bottom:14px}
.card h2{font-size:16px;margin:0 0 8px}
.stat{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:12px}
.stat div{background:#fff;border:1px solid var(--line);border-radius:10px;padding:9px 12px;flex:1;min-width:118px}
.stat b{display:block;font-size:18px}.stat span{color:var(--dim);font-size:12px}
table{width:100%;border-collapse:collapse;font-size:13px}
td{padding:4px 7px;border-bottom:1px solid var(--line)}td:first-child{color:var(--dim);width:120px;font-family:Consolas,monospace}
.path{font-family:Consolas,monospace;color:#0a3d91;background:#eef4ff;border-radius:6px;padding:6px 9px;display:inline-block}
.hint{background:#fff8e6;border:1px solid #f0d58a;border-radius:10px;padding:11px 14px;font-size:13px;color:#6d4c00}
kbd{background:#eef1f6;border:1px solid #cdd3dd;border-bottom-width:2px;border-radius:4px;padding:0 5px;font:12px Consolas,monospace}
.log{font:12px/1.6 Consolas,monospace;color:#334;background:#f7f8fa;border:1px solid var(--line);border-radius:8px;padding:8px 10px;min-height:44px;max-height:90px;overflow:auto}
</style>
</head>
<body>
<div class="wrap">
<h1>WaveX DM-32 真机模拟器 · 2bpp 汉化</h1>
<p class="sub">可交互 Demo · 240×320 · 屏幕由固件真实字模/配色/行高逐像素渲染后内嵌，按键操作与真机一致。单文件，零外部依赖。</p>
<div class="stage">
  <div class="radio">
    <div class="ant"></div>
    <div class="spk"><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i></div>
    <div class="screen"><img id="lcd" alt="DM-32 screen"></div>
    <div class="brand">WaveX · DM-32</div>
    <div class="pad">
      <button class="key nav" data-k="up">▲</button><button class="key nav" data-k="ok">OK</button><button class="key nav" data-k="down">▼</button>
      <button class="key" data-k="1">1</button><button class="key" data-k="2">2</button><button class="key" data-k="3">3</button>
      <button class="key" data-k="4">4</button><button class="key" data-k="5">5</button><button class="key" data-k="6">6</button>
      <button class="key" data-k="7">7</button><button class="key" data-k="8">8</button><button class="key" data-k="9">9</button>
      <button class="key" data-k="star">*</button><button class="key" data-k="0">0</button><button class="key" data-k="hash">#</button>
    </div>
    <div class="sidewrap">
      <button class="key side" data-k="p1">P1 返回</button><button class="key side" data-k="p2">P2 确认</button>
    </div>
  </div>
  <div class="info">
    <div class="stat">
      <div><b>691</b><span>译表条目</span></div><div><b>492</b><span>汉字字模</span></div>
      <div><b>93,972 B</b><span>2bpp 字库</span></div><div><b>900,744 B</b><span>固件 / 上限 901,120</span></div>
    </div>
    <div class="card"><h2>当前页面</h2><div class="path" id="path">home</div>
      <table style="margin-top:10px">
        <tr><td>旋钮 ▲ / ▼</td><td>上下移动选中行，自动滚动</td></tr>
        <tr><td>OK</td><td>进入子页 / 循环切换该行取值</td></tr>
        <tr><td>P2</td><td>下一项（与真机 “P2: next” 一致）</td></tr>
        <tr><td>P1 / Esc</td><td>返回上一级；主菜单回待机</td></tr>
        <tr><td>M 键</td><td>回主菜单（键盘 <kbd>M</kbd>）</td></tr>
        <tr><td>数字 1–9</td><td>直接选中当前页第 N 行</td></tr>
        <tr><td>#</td><td>切换取值；待机进入 APRS</td></tr>
        <tr><td>键盘方向键</td><td>同旋钮；<kbd>Enter</kbd>=OK，<kbd>Backspace</kbd>=返回</td></tr>
      </table>
    </div>
    <div class="card"><h2>操作轨迹</h2><div class="log" id="log">已开机 · 待机画面</div></div>
    <div class="hint"><b>说明：</b>这是界面/交互模拟器，不发射、不写机器。预渲染了每一页的每一个选中状态；切值时只改当前行（离开后恢复默认），便于逐屏检查中文排版。动态拼接的底部提示行仍是英文——真机同样如此，需改 <code>ui.c</code> 才能中文化。</div>
  </div>
</div>
</div>
<script>
const IMG = __IMAGES__;
const PAGES = __PAGES__;
const MENU_LEN = __MENULEN__;
const LINKS = __LINKS__;
const VALS = __VALS__;
const $ = id => document.getElementById(id);
let stack = [], page = 'home', sel = 0, alt = 0;
function log(s){ const l=$('log'); l.textContent = s + '\n' + l.textContent.split('\n').slice(0,5).join('\n'); }
function keyOf(){ return page==='home' ? 'home' : page==='menu' ? 'menu:'+sel : page+':'+sel+(alt?':1':''); }
function draw(){ const k=keyOf(); const src=IMG[k] || IMG[page+':'+sel] || IMG.home; $('lcd').src=src; $('path').textContent=k; }
function go(p){ if(page!=='home') stack.push([page,sel]); page=p; sel=0; alt=0; draw(); log('进入 '+p); }
function back(){ if(page==='home'){ log('已在待机'); return; }
  if(alt){ alt=0; draw(); log('恢复取值'); return; }
  if(!stack.length){ page='home'; sel=0; draw(); log('返回待机'); return; }
  [page,sel]=stack.pop(); alt=0; draw(); log('返回 '+page); }
function move(d){ if(page==='home'){ if(d<0) go('menu'); else { page='menu'; sel=0; draw(); log('打开主菜单'); } return; }
  const n = page==='menu' ? MENU_LEN : PAGES[page].len;
  if(n<1) return; alt=0; sel=(sel+d+n)%n; draw(); log((d>0?'下移':'上移')+' → 第 '+(sel+1)+' 行'); }
function ok(){ if(page==='home'){ go('menu'); return; }
  if(page==='menu'){ const name=['Radio','Channels','Zones','Scan','APRS','GPS','Messages','Contacts','Weather','Tools','Settings','FM'][sel];
    if(LINKS[name]) go(LINKS[name]); else log(name+' · 该页未预置'); return; }
  const v = VALS[page] && VALS[page][sel];
  if(v && v.length>1){ alt=(alt+1)%2; draw(); log('取值 → '+v[alt]); return; }
  const l = PAGES[page].links && PAGES[page].links[sel];
  if(l) go(l); else log('该行无下级页面');
}
function digit(n){ if(page==='home'){ go('menu'); sel=n-1; draw(); return; }
  const len = page==='menu'?MENU_LEN:PAGES[page].len;
  if(n<=len){ alt=0; sel=n-1; draw(); log('跳到第 '+n+' 行'); } }
function onKey(k){
  if(k==='up') move(-1); else if(k==='down'||k==='p2') move(1);
  else if(k==='ok') ok(); else if(k==='p1') back();
  else if(k==='hash'){ if(page==='home') go('aprs'); else ok(); }
  else if(k==='star') back();
  else if(/^[0-9]$/.test(k)) digit(parseInt(k));
  else if(k==='m'){ page='menu'; sel=0; alt=0; stack=[]; draw(); log('主菜单'); }
}
document.querySelectorAll('.key').forEach(b=>b.addEventListener('click',()=>onKey(b.dataset.k)));
document.addEventListener('keydown',e=>{
  const m={ArrowUp:'up',ArrowDown:'down',Enter:'ok',Escape:'p1',Backspace:'p1',m:'m',M:'m','#':'hash','*':'star'};
  let k=m[e.key]||e.key; if(/^[0-9]$/.test(k)){} else k=k.toLowerCase();
  if(m[e.key]||/^[0-9]$/.test(e.key)||['up','down','ok','p1','hash','star'].includes(k)){e.preventDefault();onKey(k);}
});
draw();
</script>
</body>
</html>
'''

meta_pages = {p: {'len': len(c['rows']), 'links': c.get('links', {})} for p, c in PAGES.items()}
html = (html.replace('__IMAGES__', __import__('json').dumps(IMG, ensure_ascii=False))
        .replace('__PAGES__', __import__('json').dumps(meta_pages, ensure_ascii=False))
        .replace('__MENULEN__', str(len(MENU)))
        .replace('__LINKS__', __import__('json').dumps(MENU_LINK, ensure_ascii=False))
        .replace('__VALS__', __import__('json').dumps(VALS, ensure_ascii=False)))
out = os.path.join(ROOT, 'WaveX-DM32-模拟器-2bpp.html')
io.open(out, 'w', encoding='utf-8', newline='\n').write(html)
print('wrote', out, os.path.getsize(out), 'bytes')
