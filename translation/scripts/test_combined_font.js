// Verify the combined page's embedded font uploader byte-for-byte against a fake radio (port.c 'z').
const fs = require('fs');
const html = fs.readFileSync(process.argv[2], 'utf8');
const js = html.match(/<script>([\s\S]*)<\/script>/)[1];
const pack = fs.readFileSync(process.argv[3]);

let flash = new Uint8Array(0x800000 - 0x748000).fill(0xFF);
const sectorOrder = [];
const els = {};
function el(id) {
  if (!els[id]) els[id] = {
    id, textContent: '', className: '', disabled: id === 'btnFGo',
    style: {}, scrollTop: 0, scrollHeight: 0, parentElement: { style: {} },
    checked: id === 'modP25', getAttribute: () => '1', appendChild: () => {},
    addEventListener: () => {}, remove: () => {},
  };
  return els[id];
}
const langEls = [
  { value: 'zh', checked: true, onchange: null },
  { value: 'en', checked: false, onchange: null },
];
const doc = {
  getElementById: el,
  createElement: () => ({ style: {}, appendChild: () => {}, addEventListener: () => {} }),
  querySelector: sel => sel === 'input[name=lang]:checked' ? langEls.find(x => x.checked) : el(sel),
  querySelectorAll: sel => sel === 'input[name=lang]' ? langEls : [],
};

let rxq = [], pending = null;
function pushRx(bytes) { rxq.push(...bytes); if (pending) { const p = pending; pending = null; p(); } }
function reply(cmd, payload) {
  const n = payload.length, f = [0xAB, 0xCD, cmd | 0x80, n & 0xFF, n >> 8];
  let s = f[2] + f[3] + f[4];
  for (const b of payload) { f.push(b); s += b; }
  f.push(s & 0xFF);
  pushRx(f);
}
let wbuf = [];
function handleFrame(f) {
  const n = f[3] | f[4] << 8, cmd = f[2];
  if (cmd !== 0x7A || n !== 3 + 1024) return;
  let s = 0; for (let i = 2; i < 5 + n; i++) s += f[i];
  if ((s & 0xFF) !== f[5 + n]) { reply(cmd, [0]); return; }
  const p = f.slice(5, 5 + n);
  const sec = p[0] | p[1] << 8, part = p[2];
  if (part === 0) sectorOrder.push(sec);
  if (sec >= (0x800000 - 0x748000) / 4096 || part > 3) { reply(cmd, [0]); return; }
  flash.set(p.slice(3, 3 + 1024), sec * 4096 + part * 1024);
  reply(cmd, [1]);
}
const port = {
  open: async () => {},
  close: async () => {},
  writable: { getWriter: () => ({ write: async f => {
    wbuf.push(...f);
    while (wbuf.length >= 5) {
      const len = wbuf[3] | wbuf[4] << 8;
      if (wbuf[0] !== 0xAB || wbuf[1] !== 0xCD) { wbuf.shift(); continue; }
      if (wbuf.length < 6 + len) break;
      handleFrame(wbuf.splice(0, 6 + len));
    }
  }, releaseLock: () => {} }) },
  readable: { getReader: () => ({ read: () => new Promise(res => {
    const feed = () => { if (rxq.length) res({ value: Uint8Array.from(rxq.splice(0, rxq.length)), done: false }); else pending = feed; };
    feed();
  }), releaseLock: () => {} }) },
};
const fakeNav = { serial: { requestPort: async () => port } };

(async () => {
  const api = new Function('document', 'navigator', 'window', js + '\nreturn { clickConn: document.getElementById("btnFConn").onclick, clickGo: document.getElementById("btnFGo").onclick };')(doc, fakeNav, { addEventListener: () => {} });
  console.log('init status:', el('fSt').textContent);
  await api.clickConn();
  await new Promise(r => setTimeout(r, 10));
  await api.clickGo();
  let bad = -1;
  for (let i = 0; i < pack.length; i++) if (flash[i] !== pack[i]) { bad = i; break; }
  const secs = Math.ceil(pack.length / 4096);
  const orderOk = sectorOrder.length === secs && sectorOrder[0] === 1 && sectorOrder[secs - 1] === 0;
  console.log('final status:', els.fSt.textContent);
  console.log('flash compare:', bad < 0 ? 'IDENTICAL (' + pack.length + ' B)' : 'DIFF at ' + bad);
  console.log('sector order:', orderOk ? '1..' + (secs - 1) + ' then 0 (ok)' : 'BAD ' + sectorOrder.slice(0, 3) + '...' + sectorOrder.slice(-3));
  // language toggle hides font card
  langEls[0].checked = false; langEls[1].checked = true; langEls[1].onchange();
  console.log('EN hides font card:', els.fontcard.style.display === 'none');
  const ok = bad < 0 && orderOk && els.fontcard.style.display === 'none';
  process.exit(ok ? 0 : 1);
})();
