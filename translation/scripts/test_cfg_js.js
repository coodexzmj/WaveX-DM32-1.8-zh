// Validate config page byte mapping / roundtrip with minimal DOM stubs
const fs = require('fs'), vm = require('vm');
let js = fs.readFileSync(__dirname + '/config_page_js.js', 'utf8')
  .replace('__SETCAT__', fs.readFileSync(__dirname + '/settings_catalog.json', 'utf8'));
js = js.split('cfgLoad(); cfgRender();')[0];
const el = () => ({ innerHTML: '', textContent: '', className: '', style: {}, querySelectorAll: () => [], insertAdjacentHTML: () => {}, appendChild: () => {} });
const sandbox = {
  console, Uint8Array, JSON, Math, String, Object, Array, Promise, setTimeout, clearTimeout,
  document: { createElement: el }, $: el, localStorage: { getItem: () => null, setItem: () => {} }
};
vm.createContext(sandbox);
vm.runInContext(js, sandbox);
const res = vm.runInContext(`
  cfgVal = cfgCN();
  const intended = Object.assign({}, cfgVal);
  const blk = new Uint8Array(SETCAT.size);
  cfgToBlock(blk, "all");
  cfgVal = cfgFactory();
  cfgFromBlock(blk);
  const roundtrip = JSON.stringify(cfgVal) === JSON.stringify(intended) ? "OK" : "MISMATCH";
  const checks = [];
  for (const r of SETCAT.rows) {
    if (!r.n || r.inactive) continue;
    cfgVal = cfgFactory(); cfgVal[r.key] = Math.min(r.n - 1, r.def + 1);
    const b = new Uint8Array(SETCAT.size);
    cfgToBlock(b, "all");
    const got = cfgGetByte(b, r.off, r.bits ? r.bits[0] : 0, r.bits ? r.bits[1] : 8);
    if (got !== cfgVal[r.key]) checks.push(r.key + ":" + got + "!=" + cfgVal[r.key]);
  }
  const E = SETCAT.extras;
  const b3 = new Uint8Array(SETCAT.size);
  cfgVal = cfgFactory(); cfgVal.LANG = 2; cfgVal.HOME_HIDE = 0x0A; cfgVal.DOCK2 = 10; cfgVal.TRIM10 = -3;
  cfgToBlock(b3, "all");
  const dockRound = cfgDockFromByte(2, b3[E.dock_slots.off + 2]) === 10 ? "ok" : "bad";
  const b4 = new Uint8Array(SETCAT.size);
  cfgVal = cfgFactory(); cfgVal.DOCK0 = 0; cfgVal.DOCK1 = 1; cfgVal.DOCK2 = 12; cfgVal.DOCK3 = 3;
  cfgToBlock(b4, "all");
  const cnDock = [0,1,2,3].map(k => b4[E.dock_slots.off + k]).join(",");
  const t = cfgGetByte(b3, E.trim_tenths.off, 0, 5);
  "rows=" + SETCAT.rows.length + " roundtrip=" + roundtrip + " fieldcheck=" + checks.length +
    " LANG=" + cfgGetByte(b3, E.language.off, 5, 3) +
    " HOME=" + cfgGetByte(b3, E.home_icons.off, 0, 9) +
    " DOCK2=" + b3[E.dock_slots.off + 2] + " dockRound=" + dockRound + " cnDock=" + cnDock +
    " TRIM10=" + (t >= 16 ? t - 32 : t) +
    (checks.length ? " FAIL: " + checks.slice(0, 8).join(", ") : "");
`, sandbox);
console.log(res);
if (!res.includes('roundtrip=OK fieldcheck=0') || !res.includes('LANG=2 HOME=10 DOCK2=7 dockRound=ok cnDock=0,0,9,0 TRIM10=-3')) process.exit(1);
