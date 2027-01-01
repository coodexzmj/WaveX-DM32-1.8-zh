# -*- coding: utf-8 -*-
"""Patch the Chinese CPS build to read/write GB2312 radio name fields.

Upstream WaveX CPS treats every radio text field as 7-bit ASCII: WX.ascii() replaces
non-ASCII with '?', txt() turns bytes >= 127 into '?', and putTxt() masks with 0x7F.
The Chinese firmware (external WXGF font pack) draws GB2312 double-byte names in
channel/zone/contact/etc. fields. This patch upgrades those name fields to GB2312
while leaving callsigns, frequencies and other ASCII-only fields untouched.
"""
import io, os, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, 'site')
DIST = os.path.join(HERE, 'dist', 'WaveX-DM32-CPS-中文版')
BAK = os.path.join(HERE, '_ascii_backup')


def rd(p):
    return io.open(p, encoding='utf-8').read()


def wr(p, s):
    io.open(p, 'w', encoding='utf-8', newline='\n').write(s)


def rep(s, a, b, n=1):
    c = s.count(a)
    assert c == n, 'expected %d, got %d: %r' % (n, c, a[:100])
    return s.replace(a, b)


def backup(fn):
    os.makedirs(BAK, exist_ok=True)
    src = os.path.join(SITE, fn)
    dst = os.path.join(BAK, fn)
    if not os.path.exists(dst):
        shutil.copyfile(src, dst)


# ---------- wx-core.js ----------
backup('wx-core.js')
w = rd(os.path.join(SITE, 'wx-core.js'))

GBK_HELPERS = r'''
// ---- GB2312 radio name fields (the Chinese firmware draws GB2312 via the external font pack) ----
// Only GB2312 double bytes (b1 A1-F7, b2 A1-FE) are emitted: the firmware's zh_next()
// parses >= A1 pairs, so GBK/GB18030 extension bytes must never reach the radio.
let gbkDec = null, gbkMap = null;
function gbkTables() {
  if (!gbkDec) gbkDec = new TextDecoder("gbk");
  if (!gbkMap) {
    gbkMap = new Map();
    const pair = new Uint8Array(2);
    for (let b1 = 0xA1; b1 <= 0xF7; b1++)
      for (let b2 = 0xA1; b2 <= 0xFE; b2++) {
        pair[0] = b1; pair[1] = b2;
        const ch = gbkDec.decode(pair);
        if (ch.length === 1 && ch !== "\uFFFD" && !gbkMap.has(ch)) gbkMap.set(ch, [b1, b2]);
      }
  }
  return gbkMap;
}
function radioBytes(s) {
  const map = gbkTables(), out = [];
  for (const ch of String(s == null ? "" : s)) {
    const c = ch.codePointAt(0);
    if (c >= 0x20 && c <= 0x7E) out.push(c);
    else { const p = map.get(ch); if (p) out.push(p[0], p[1]); else out.push(0x3F); }
  }
  return out;
}
function radioName(s, maxBytes) {
  const map = gbkTables();
  let out = "", used = 0;
  for (const orig of String(s == null ? "" : s)) {
    let ch = orig;
    const c = ch.codePointAt(0);
    let len;
    if (c >= 0x20 && c <= 0x7E) len = 1;
    else if (map.has(ch)) len = 2;
    else { ch = "?"; len = 1; }
    if (maxBytes && used + len > maxBytes) break;
    out += ch; used += len;
  }
  return out;
}
function radioDecode(b, o, n) {
  if (!gbkDec) gbkTables();
  const a = [];
  for (let i = 0; i < n; i++) {
    const x = b[o + i];
    if (!x || x === 0xFF) break;
    if (x >= 0x20 && x < 0x7F) a.push(x);
    else if (x >= 0xA1 && x <= 0xF7 && i + 1 < n && b[o + i + 1] >= 0xA1 && b[o + i + 1] <= 0xFE) {
      a.push(x, b[o + i + 1]); i++;
    } else a.push(0x3F);
  }
  return gbkDec.decode(new Uint8Array(a));
}
// Global helpers: wx-core.js is split into many IIFEs, so later sections cannot see
// the local txt/putTxt defined in the image section.
function radioTxt(b, o, n) { return radioDecode(b, o, n); }
function radioPutTxt(b, o, s, n) {
  const bytes = radioBytes(s); let k = 0;
  for (let i = 0; i < bytes.length && k < n; i++) b[o + k++] = bytes[i];
  return k;
}
'''

# Helpers must live at script top level: wx-core.js is split into many IIFEs,
# so a definition inside the first IIFE is invisible to later ones.
w = rep(w, 'WX.TOOL_VERSION = "1.3 beta";\n', 'WX.TOOL_VERSION = "1.3 beta";\n' + GBK_HELPERS)

w = rep(w,
        'const txt = (b, o, n) => { let s = ""; for (let i = 0; i < n; i++) { const x = b[o + i]; if (!x || x === 0xFF) break; s += x >= 32 && x < 127 ? String.fromCharCode(x) : "?"; } return s; };\n'
        'const putTxt = (b, o, s, n) => { for (let i = 0; i < n && i < s.length; i++) b[o + i] = s.charCodeAt(i) & 0x7F; };',
        'const txt = radioTxt;\n'
        'const putTxt = radioPutTxt;')

# Name-field sanitizers: ascii(...) -> radioName(...) (callsigns keep ascii(...))
ascii_name_lines = [
    'if (ascii(z.name, LIM.zoneName) !== z.name) add("error", "Zone name: up to 16 letters, digits and signs (ASCII).", { zone: zi });',
    'if (ascii(r.name) !== r.name) push("error", "Name: letters, digits and signs only (ASCII).", "name");',
    'if (ascii(g.name, LIM.rxgName) !== g.name) add("error", `Receive list ${k + 1}: name up to 8 characters (ASCII).`, { rxg: k });',
    'if (WX.ascii(r.name || "", 13) !== (r.name || "")) add("error", "Repeater name: up to 13 letters, digits and signs (ASCII).", { rpt: i, field: "name", part: "rpt" });',
    'putTxt(img, o, WX.ascii(r.name, 14), 14);',
    'img.fill(0, e, e + 16); putTxt(img, e, WX.ascii(z.name || "Zone", 16), 16);',
    'putTxt(img, o, WX.ascii(g.name, 8), 8);',
    'putTxt(out, o + 4, WX.ascii(t.name, 12), 12);',
    'const nm = WX.ascii(nm, 11) || "CH" + (i + 1);',
    'putTxt(recs, o + 3, WX.ascii(r.call, 7), 7); putTxt(recs, o + 10, WX.ascii(r.name, 14), 14);',
    'name: WX.ascii(ln, WX.LIM.rxgName),',
    'let nm = WX.ascii(String(c[iA] || "").trim()); if (!nm && iD >= 0) nm = WX.ascii(String(c[iD] || "").trim());',
    'call: WX.ascii(k.call, 7), name: WX.ascii(k.alias, 14)',
    'P.lists.push({ name: WX.ascii(l.name, 8), tgs });',
    'if (l.name.length > 8) fi.notes.push(`list "${l.name}" named "${WX.ascii(l.name, 8)}" (8 characters)`);',
    'const i = byName.get(WX.ascii(n, 14).toUpperCase());',
    'P.fileZones.push({ name: WX.ascii(z.name, 16), members });',
    'if (z.name.length > 16) fi.notes.push(`zone "${z.name}" named "${WX.ascii(z.name, 16)}" (16 characters)`);',
    'const z = { id: WX.newId(), name: WX.ascii(name, L.zoneName), members: [], x: null };',
    'const renameZone = (st, zi, name) => setZone(st, zi, { name: WX.ascii(name, L.zoneName) });',
    'const memFit = r => WX.newRec({ name: WX.ascii(r.name, L.memName),',
    'const name = WX.ascii(o.name || "", kind === "mem" ? L.memName : L.chName);',
    'name: WX.ascii(z.name || "", L.zoneName),',
    'return { name: WX.ascii(s.name || "", L.rxgName),',
    'if (WX.ascii(r.name || "", 13) !== (r.name || ""))',
]
for line in ascii_name_lines:
    if line in w:
        w = rep(w, line, line.replace('WX.ascii(', 'radioName(').replace('ascii(', 'radioName('))
# The last one is a duplicate of an earlier replaced line; no-op if absent.

# WX.ascii(...) used inside radioName replacement also needs care for WX.ascii(r.call,...): keep call ASCII
w = rep(w, 'putTxt(recs, o + 3, radioName(r.call, 7), 7);', 'putTxt(recs, o + 3, WX.ascii(r.call, 7), 7);')
w = rep(w, 'call: radioName(k.call, 7)', 'call: WX.ascii(k.call, 7)')

# Fix validation hints to reflect byte limits
for a, b in [
    ('"Zone name: up to 16 letters, digits and signs (ASCII)."', '"Zone name: up to 16 bytes (Chinese = 2 bytes each)."'),
    ('"Name: letters, digits and signs only (ASCII)."', '"Name: letters, digits, signs or GB2312 Chinese (up to 14 bytes)."'),
    ('`Receive list ${k + 1}: name up to 8 characters (ASCII).`', '`Receive list ${k + 1}: name up to 8 bytes (Chinese = 2 bytes each).`'),
    ('"Repeater name: up to 13 letters, digits and signs (ASCII)."', '"Repeater name: up to 13 bytes (Chinese = 2 bytes each)."'),
    ('"Talk group name: 1-12 letters, digits and signs (ASCII)."', '"Talk group name: 1-12 bytes (Chinese = 2 bytes each)."'),
]:
    if a in w:
        w = rep(w, a, b)

# Contacts sector: ctAscii / ctEncode / ctDecode
w = rep(w,
        'const ctAscii = s => String(s == null ? "" : s).normalize("NFD").replace(/[^\\x20-\\x7E]/g, "").slice(0, CT.NAME);',
        'const ctAscii = s => radioName(s, CT.NAME);')
w = rep(w, '"DMR contact name: up to 12 letters, digits and signs (ASCII)."',
           '"DMR contact name: up to 12 bytes (Chinese = 2 bytes each)."')
w = rep(w, 'for (let k = 0; k < nm.length; k++) b[o + 4 + k] = nm.charCodeAt(k);',
           'radioPutTxt(b, o + 4, radioName(nm, CT.NAME), CT.NAME);')
w = rep(w, 'for (let j = 0; j < CT.NAME && b[o + 4 + j] && b[o + 4 + j] !== 0xFF; j++) { const x = b[o + 4 + j]; nm += x >= 32 && x < 127 ? String.fromCharCode(x) : "?"; }',
           'nm = radioTxt(b, o + 4, CT.NAME);')

# Waypoints
w = rep(w,
        'const wpAscii = s => String(s == null ? "" : s).normalize("NFD").replace(/[^\\x20-\\x7E]/g, "").slice(0, WP.NAME);',
        'const wpAscii = s => radioName(s, WP.NAME);')
w = rep(w, '"Waypoint name: up to 12 letters, digits and signs (ASCII)."',
           '"Waypoint name: up to 12 bytes (Chinese = 2 bytes each)."')
w = rep(w, 'for (let k = 0; k < nm.length; k++) b[o + 8 + k] = nm.charCodeAt(k);',
           'radioPutTxt(b, o + 8, radioName(nm, WP.NAME), WP.NAME);')
w = rep(w, 'let name = ""; for (let k = 0; k < WP.NAME && b[o + 8 + k] && b[o + 8 + k] !== 0xFF; k++) { const x = b[o + 8 + k]; name += x >= 32 && x <= 126 ? String.fromCharCode(x) : "?"; }',
           'let name = radioTxt(b, o + 8, WP.NAME);')

# CSV import channel name: byte-aware truncation
w = rep(w, 'const full = WX.ascii(name), cut = full.slice(0, WX.LIM.chName).trimEnd();\n  if (full.length > WX.LIM.chName) ctx.cut++;',
           'const full = WX.radioName(name), cut = WX.radioName(name, WX.LIM.chName).trimEnd();\n  if (WX.radioBytes(full).length > WX.LIM.chName) ctx.cut++;')
w = rep(w, 'const full = WX.ascii(g("name")); rec.name = full.slice(0, 14).trimEnd(); if (full.length > 14) ctx.cut++;',
           'const full = WX.radioName(g("name")); rec.name = WX.radioName(full, 14).trimEnd(); if (WX.radioBytes(full).length > 14) ctx.cut++;')

# Memory channels (11-byte name)
w = rep(w, 'let nm = ""; for (let k = 0; k < 12 && b[o + k]; k++) nm += String.fromCharCode(b[o + k] & 0x7F);',
           'let nm = radioTxt(b, o, 12);')

# Satellite table (15-byte name, 10-byte note)
w = rep(w, '=> { for (let k = 0; k < n; k++) sec[o + k] = k < s.length ? s.charCodeAt(k) & 127 : 0; };',
           '=> { const bs = radioBytes(s); for (let k = 0; k < n; k++) sec[o + k] = k < bs.length ? bs[k] : 0; };')
w = rep(w, 'put(o, WX.ascii(s.name, 15), 16);', 'put(o, radioName(s.name, 15), 16);')
w = rep(w, 'put(o + 166, WX.ascii(s.note, 10), 10);', 'put(o + 166, radioName(s.note, 10), 10);')
w = rep(w, 'const txt = (o, k) => { let s = ""; for (let i = 0; i < k && sec[o + i]; i++) s += String.fromCharCode(sec[o + i]); return s; };',
           'const txt = (o, k) => radioDecode(sec, o, k);')

# Repeater list (13-byte name, 14-byte old list)
w = rep(w, 'const nm = WX.ascii(r.name || "RPT", 13); for (let k = 0; k < nm.length; k++) recs[o + 18 + k] = nm.charCodeAt(k);',
           'radioPutTxt(recs, o + 18, radioName(r.name || "RPT", 13), 13);')
w = rep(w, 'for (let k = 0; k < 13 && all[o + 18 + k]; k++) name += String.fromCharCode(all[o + 18 + k]);',
           'name = radioTxt(all, o + 18, 13);')
w = rep(w, 'for (let k = 0; k < 14 && all[o + k] && all[o + k] !== 0xFF; k++) name += String.fromCharCode(all[o + k]);',
           'name = radioTxt(all, o, 14);')

# Old zone/channel names read paths
w = rep(w, 'let name = ""; for (let i = 4; i < 22 && e[i]; i++) name += String.fromCharCode(e[i]);',
           'let name = radioTxt(e, 4, 18);')

# Remaining name fields in later IIFEs (JSON import, memory, repeaters, satellites, presets)
for a, b in [
    ('if (!t.name.trim() || t.name.length > LIM.tgnName || ascii(t.name) !== t.name)',
     'if (!t.name.trim() || radioName(t.name, LIM.tgnName) !== t.name)'),
    ('mem.push(WX.newRec({ name: WX.ascii(nm, 11),', 'mem.push(WX.newRec({ name: radioName(nm, 11),'),
    ('const nm = WX.ascii(c.name, 11) || "CH" + (i + 1);', 'const nm = radioName(c.name, 11) || "CH" + (i + 1);'),
    ('name: WX.ascii(k.name || "", L.idName)', 'name: radioName(k.name || "", L.idName)'),
    ('name: WX.ascii(r.name || "", 13), rx:', 'name: radioName(r.name || "", 13), rx:'),
    ('name: WX.ascii(s.name || "", 15),', 'name: radioName(s.name || "", 15),'),
    ('note: WX.ascii(s.note || "", 10)', 'note: radioName(s.note || "", 10)'),
    ('name: WX.ascii(String(t.name || ""), 12)', 'name: radioName(String(t.name || ""), 12)'),
    ('name: WX.ascii(t.name, 12)', 'name: radioName(t.name, 12)'),
    ('let nm = WX.ascii(name || "Imported", L.zoneName), n = 2;', 'let nm = radioName(name || "Imported", L.zoneName), n = 2;'),
    ('nm = WX.ascii(name || "Imported", L.zoneName - sfx.length) + sfx;', 'nm = radioName(name || "Imported", L.zoneName - sfx.length) + sfx;'),
    ('WX.ascii(base, L.zoneName - 2) + " 1"', 'radioName(base, L.zoneName - 2) + " 1"'),
    ('WX.ascii(base, L.zoneName - String(part).length - 1).trim()', 'radioName(base, L.zoneName - String(part).length - 1).trim()'),
    ('call: WX.ascii(k.call, 7), name: WX.ascii(k.name, 14)', 'call: WX.ascii(k.call, 7), name: radioName(k.name, 14)'),
    ('place = WX.ascii(g(c.place)), nm0 = g(c.name);', 'place = radioName(g(c.place)), nm0 = g(c.name);'),
    ('const name = WX.ascii(nm0 || [call, place].filter(Boolean).join(" ") || "RPT", 13).trimEnd();',
     'const name = radioName(nm0 || [call, place].filter(Boolean).join(" ") || "RPT", 13).trimEnd();'),
    ('return WX.newRec({ name: WX.ascii(name, L.chName),', 'return WX.newRec({ name: radioName(name, L.chName),'),
]:
    w = rep(w, a, b)

# Export the GB2312 helpers
w = rep(w, 'hex, unhex, layout, validateForImage, buildImage, parseImage,',
           'hex, unhex, radioName, radioBytes, radioDecode, txt, putTxt, layout, validateForImage, buildImage, parseImage,')

wr(os.path.join(SITE, 'wx-core.js'), w)

# ---------- pages.js ----------
backup('pages.js')
p = rd(os.path.join(SITE, 'pages.js'))
p = rep(p, "name: (t) => { const s = WXm.ascii(t, 14); if (t.length > 14) throw new Error('14 letters at most'); return { name: s }; },",
           "name: (t) => { const s = WXm.radioName(t, 14); if (WXm.radioName(t, 14) !== t) throw new Error('14 bytes at most (Chinese = 2 bytes)'); return { name: s }; },")
p = rep(p, "if (t.length > 16 || WXm.ascii(t, 16) !== t) { this.setState({ de: Object.assign({}, st.de, { zname: '16 letters, digits and signs at most' }) }); return; }",
           "if (WXm.radioName(t, 16) !== t) { this.setState({ de: Object.assign({}, st.de, { zname: '16 bytes at most (Chinese = 2 bytes)' }) }); return; }")
p = rep(p, "const MP = { mname: (t) => { if (t.length > 11) throw new Error('11 letters at most'); return { name: WXm.ascii(t, 11) }; },",
           "const MP = { mname: (t) => { if (WXm.radioName(t, 11) !== t) throw new Error('11 bytes at most (Chinese = 2 bytes)'); return { name: t }; },")
p = rep(p, "const GP = { gname: (t) => { if (t.length > 8 || WXm.ascii(t, 8) !== t) throw new Error('8 letters, digits and signs at most'); return { name: t }; },",
           "const GP = { gname: (t) => { if (WXm.radioName(t, 8) !== t) throw new Error('8 bytes at most (Chinese = 2 bytes)'); return { name: t }; },")
p = rep(p, "if (!name || name.length > 12 || WXm.ascii(name, 12) !== name) ne.tname = '1 to 12 letters, digits and signs';",
           "if (!name || WXm.radioName(name, 12) !== name) ne.tname = '1 to 12 bytes (Chinese = 2 bytes)';")
p = rep(p, "const name = WX.ascii(tx('name'), 15).trim()",
           "const name = WX.radioName(tx('name'), 15).trim()")
p = rep(p, "note: WX.ascii(tx('note'), 10).trim()",
           "note: WX.radioName(tx('note'), 10).trim()")
p = rep(p, "name: WX.ascii((r.name || 'RPT') + ' ' + (r.place || ''), 13).trimEnd()",
           "name: WX.radioName((r.name || 'RPT') + ' ' + (r.place || ''), 13).trimEnd()")
p = rep(p, "name: WX.ascii((e[5] || 'RPT') + ' ' + (e[6] || ''), 13).trimEnd()",
           "name: WX.radioName((e[5] || 'RPT') + ' ' + (e[6] || ''), 13).trimEnd()")
wr(os.path.join(SITE, 'pages.js'), p)

# ---------- cps.js ----------
backup('cps.js')
c = rd(os.path.join(SITE, 'cps.js'))
c = rep(c, "for (let i = 4; i < 22 && e[i]; i++) name += String.fromCharCode(e[i]);",
           "name = WX.radioDecode(e, 4, 18);")
wr(os.path.join(SITE, 'cps.js'), c)

# ---------- zh-cps.js hints ----------
backup('zh-cps.js')
z = rd(os.path.join(SITE, 'zh-cps.js'))
for a, b in [
    ('"名称（最多 12 字符）"', '"名称（最多 12 字节，汉字占 2 字节）"'),
    ('"记忆频道名称：最多 11 个字符。"', '"记忆频道名称：最多 11 字节（汉字占 2 字节）。"'),
    ('"名称超过 14 个字符。"', '"名称超过 14 字节（汉字占 2 字节）。"'),
    ('"名称：仅限 ASCII 字母、数字和符号。"', '"名称：字母、数字、符号或 GB2312 汉字（最多 14 字节）。"'),
    ('"DMR 联系人名称：最多 12 个 ASCII 字母、数字或符号。"', '"DMR 联系人名称：最多 12 字节（汉字占 2 字节）。"'),
    ('"中继名称：最多 13 个 ASCII 字母、数字或符号。"', '"中继名称：最多 13 字节（汉字占 2 字节）。"'),
    ('"航点名称：最多 12 个 ASCII 字母、数字或符号。"', '"航点名称：最多 12 字节（汉字占 2 字节）。"'),
    ('"区域名称：最多 16 个 ASCII 字母、数字或符号。"', '"区域名称：最多 16 字节（汉字占 2 字节）。"'),
]:
    if a in z:
        z = rep(z, a, b)
wr(os.path.join(SITE, 'zh-cps.js'), z)

# ---------- sync to dist ----------
for fn in ['wx-core.js', 'pages.js', 'cps.js', 'zh-cps.js']:
    shutil.copyfile(os.path.join(SITE, fn), os.path.join(DIST, fn))
print('patched GB2312 name fields and synced to dist')
