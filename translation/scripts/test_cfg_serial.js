// Mock WebSerial test for the config page protocol (cfgFeed / cfgCmd / cfgConnect / cfgApplyToRadio)
const fs = require('fs'), vm = require('vm');
const catJson = fs.readFileSync(__dirname + '/settings_catalog.json', 'utf8');
const SETCAT = JSON.parse(catJson);
const src = fs.readFileSync(__dirname + '/config_page_js.js', 'utf8')
  .replace('__SETCAT__', catJson);

const logs = [];
function makeEnv(opts) {
  const stage = new Uint8Array(SETCAT.size);
  let feed = null, calls = [], dropped = new Set();
  const el = () => ({ innerHTML: '', textContent: '', className: '', style: {}, disabled: false,
    querySelectorAll: () => [], insertAdjacentHTML: () => {}, appendChild: () => {}, onclick: null, oninput: null });
  const ids = {};
  const $ = id => (ids[id] || (ids[id] = el()));
  const frame = (cmd, payload) => {
    const p = payload instanceof Uint8Array ? payload : new Uint8Array(payload);
    const n = p.length, f = new Uint8Array(6 + n);
    f[0] = 0xAB; f[1] = 0xCD; f[2] = cmd | 0x80; f[3] = n & 255; f[4] = n >> 8;
    let s = f[2] + f[3] + f[4];
    for (let i = 0; i < n; i++) { f[5 + i] = p[i]; s += p[i]; }
    f[5 + n] = s & 255;
    return f;
  };
  const port = {
    open: async () => {},
    close: async () => {},
    writable: { getWriter: () => ({ write: async f => {
      if (f[0] !== 0xAB || f[1] !== 0xCD) throw new Error('bad frame');
      const cmd = f[2], n = f[3] | (f[4] << 8), p = f.slice(5, 5 + n);
      let s = 0; for (let i = 2; i < 5 + n; i++) s += f[i];
      if ((s & 255) !== f[5 + n]) throw new Error('bad checksum');
      calls.push(String.fromCharCode(cmd));
      const tag = String.fromCharCode(cmd);
      if (opts.dropAll || (opts.drop && opts.drop.includes(tag) && !dropped.has(tag))) { dropped.add(tag); return; }
      let ans = new Uint8Array([1]);
      if (cmd === 0x49) { ans = new Uint8Array(40); ans.set(new TextEncoder().encode('WAVEX DM-32 1.8.1zh')); }
      else if (cmd === 0x52) {
        const off = p[0] | (p[1] << 8), len = p[2] | (p[3] << 8);
        ans = stage.slice(off, off + len);
      } else if (cmd === 0x57) {
        const off = p[0] | (p[1] << 8); stage.set(p.slice(2), off);
      }
      if (opts.injectNoise && calls.length === 1) {
        feed(new Uint8Array([0x31, 0x32, 0xAB, 0xCD, 0xAB, 0xCD, 0x00, 0x00])); // bogus len 0xCDAB
        const bad = frame(cmd, ans); bad[bad.length - 1] ^= 0xFF; feed(bad);
      }
      setTimeout(() => feed(frame(cmd, ans)), 5);
    } }) },
    readable: { getReader: () => ({
      read: () => new Promise(() => {}),   // feed() injects directly
      releaseLock: () => {},
      cancel: async () => {},
    }) },
  };
  const sb = {
    console, Uint8Array, TextEncoder, JSON, Math, String, Object, Array, Promise, setTimeout, clearTimeout,
    log: m => logs.push(m),
    document: { createElement: el, querySelector: () => ({ value: 'all' }) },
    $,
    localStorage: { getItem: () => null, setItem: () => {} },
    navigator: { serial: { requestPort: async () => port } },
  };
  vm.createContext(sb);
  vm.runInContext(src, sb);
  feed = chunk => sb.cfgFeed(chunk);
  return { sb, calls, stage, status: () => $('cfgSt').textContent };
}

(async () => {
  // 1. normal + noise + bad checksum + one dropped 'R'
  logs.length = 0;
  let e1 = makeEnv({ injectNoise: true, drop: ['R'] });
  vm.runInContext('cfgVal = cfgCN();', e1.sb);
  await e1.sb.cfgApplyToRadio();
  console.log('case1:', e1.status());
  if (!e1.status().includes('写入成功')) throw new Error('case1 failed');
  const blk = e1.stage;
  const E = SETCAT.extras;
  console.log('case1 bytes: LANG=' + e1.sb.cfgGetByte(blk, E.language.off, 5, 3)
    + ' HOME=' + e1.sb.cfgGetByte(blk, E.home_icons.off, 0, 9)
    + ' DOCK0=' + blk[E.dock_slots.off], 'retries=' + (e1.calls.filter(c => c === 'R').length - Math.ceil(SETCAT.size / 256)));

  // 2. total silence -> explicit timeout with command code and hint
  logs.length = 0;
  let e2 = makeEnv({ dropAll: true });
  vm.runInContext('cfgVal = cfgCN();', e2.sb);
  await e2.sb.cfgApplyToRadio();
  console.log('case2:', e2.status());
  if (!e2.status().includes('串口超时') || !e2.status().includes('PC link')) throw new Error('case2 failed');
  console.log('ALL OK');
})().catch(e => { console.error(e); process.exit(1); });
