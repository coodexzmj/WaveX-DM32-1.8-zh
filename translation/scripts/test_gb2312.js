// GB2312 radio name field round-trip tests for the Chinese CPS
global.window = global;
require('./site/wx-core.js');
const WX = global.window.WX;
const assert = require('assert');

function hex(b) { return Array.from(b).map(x => x.toString(16).padStart(2, '0')).join(' '); }

const b = WX.radioBytes('北京');
assert.strictEqual(hex(b), 'b1 b1 be a9', 'GB2312 bytes for 北京');
const buf = new Uint8Array(14); buf.set(b);
assert.strictEqual(WX.radioDecode(buf, 0, 14), '北京');
assert.strictEqual(WX.radioName('北京', 14), '北京');

// byte limit must not split a double-byte glyph
assert.strictEqual(WX.radioName('一二三四五六七八', 14), '一二三四五六七');
assert.strictEqual(WX.radioBytes(WX.radioName('一二三四五六七八', 14)).length, 14);
assert.strictEqual(WX.radioName('CH1北京', 14), 'CH1北京');
assert.strictEqual(WX.radioName('北京😀', 14), '北京?');

// every emitted high byte must be in the GB2312 range understood by the firmware
for (const ch of '北京广播上海中继测试一二三四五六七八九十') {
  const p = WX.radioBytes(ch);
  assert.strictEqual(p.length, 2);
  assert(p[0] >= 0xA1 && p[0] <= 0xF7 && p[1] >= 0xA1 && p[1] <= 0xFE, hex(p));
}

// contacts sector round-trip
const ct = WX.ctEncode([{ id: 12345, priv: false, name: '北京' }, { id: 54321, priv: true, name: 'CH2' }]);
const ctOut = WX.ctDecode(ct);
assert.strictEqual(ctOut.find(c => c.id === 12345).name, '北京');
assert.strictEqual(ctOut.find(c => c.id === 54321).name, 'CH2');

// waypoints sector round-trip
const wp = WX.wpEncode([{ lat: 3123040, lon: 12147370, name: '上海', flags: 0 }]);
const wpOut = WX.wpDecode(wp);
assert.strictEqual(wpOut[0].name, '上海');

// putTxt / txt (channel, zone, rxg, tgn, mem)
const raw = new Uint8Array(16).fill(0);
WX.putTxt(raw, 0, WX.radioName('北京广播', 14), 14);
assert.strictEqual(WX.radioDecode(raw, 0, 14), '北京广播');
assert.strictEqual(hex(raw.subarray(0, 8)), hex(WX.radioBytes('北京广播')));

// Full channel image round-trip (channel / zone / receive list / talk group names)
const st = {
  zones: [{ id: 'z1', name: '北京区', members: ['c1'], x: null }],
  recs: { c1: WX.newRec({ name: '北京广播', rx: 145000000, mode: 0 }) },
  rxg: Array.from({ length: 16 }, (_, i) => i === 0 ? { name: '中继组', tgs: [91] } : { name: '', tgs: [] }),
  tgn: [{ kind: 1, num: 91, name: '北京' }],
  tgnx: [], mem: [], base: null, tn: null
};
const img = WX.buildImage(st).img;
const parsed = WX.parseImage(img);
assert.strictEqual(parsed.zones[0].name, '北京区', 'zone name');
assert.strictEqual(parsed.recs[Object.keys(parsed.recs)[0]].name, '北京广播', 'channel name');
assert.strictEqual(parsed.rxg[0].name, '中继组', 'receive list name');
assert(parsed.tgn.some(t => t.name === '北京'), 'talk group name');
console.log('GB2312 round-trip OK:', hex(WX.radioBytes('北京广播')), '| image round-trip OK');
