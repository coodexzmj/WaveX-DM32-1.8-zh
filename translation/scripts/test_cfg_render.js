// Validate module ordering, radio-default loading and read-progress callback
const fs = require('fs'), vm = require('vm');
const catJson = fs.readFileSync(__dirname + '/settings_catalog.json', 'utf8');
const SETCAT = JSON.parse(catJson);
const src = fs.readFileSync(__dirname + '/config_page_js.js', 'utf8').replace('__SETCAT__', catJson);
const state = {};
const el = () => ({ innerHTML: '', textContent: '', className: '', style: {}, disabled: false,
  querySelectorAll: () => [], insertAdjacentHTML: () => {}, appendChild: () => {} });
const $ = id => (state[id] || (state[id] = el()));
const sb = {
  console, Uint8Array, JSON, Math, String, Object, Array, Promise, setTimeout, clearTimeout,
  document: { createElement: el }, $, localStorage: { getItem: () => null, setItem: () => {} },
};
vm.createContext(sb);
vm.runInContext(src, sb);
const html = $('cfgRows').innerHTML;
const heads = [...html.matchAll(/class="gh"[^>]*>([^<]+)/g)].map(m => m[1].trim());
const expected = SETCAT.groups.filter((_, i) => SETCAT.module_items[i].length);
console.log('module heads:', heads.join(' > '));
if (JSON.stringify(heads) !== JSON.stringify(expected)) throw new Error('module order mismatch');
// check per-module item order
let pos = 0;
for (let gi = 0; gi < SETCAT.groups.length; gi++) {
  const items = SETCAT.module_items[gi].filter(it => it.kind !== 'set' || !SETCAT.rows.find(r => r.key === it.key).inactive);
  if (!items.length) continue;
  const start = html.indexOf('（' + items.length + ' 项）', pos);
  if (start < 0) throw new Error('missing module header ' + gi);
  let p = start;
  for (const it of items) {
    const key = it.key;
    const q = html.indexOf(key, p);
    if (q < 0) throw new Error('missing/out-of-order ' + key + ' in module ' + gi);
    p = q + key.length;
  }
  pos = p;
}
const dflt = SETCAT.radio_default;
console.log('default keys:', Object.keys(dflt).length, 'DOCK:', [dflt.DOCK0, dflt.DOCK1, dflt.DOCK2, dflt.DOCK3], 'LANG:', dflt.LANG);
if (Object.keys(dflt).length !== 97 || [dflt.DOCK0, dflt.DOCK1, dflt.DOCK2, dflt.DOCK3].join(',') !== '0,1,12,3' || dflt.LANG !== 2) throw new Error('radio default mismatch');
// progress callback signature
if (sb.cfgFetchBlock.length !== 1) throw new Error('cfgFetchBlock should accept onProgress');
console.log('ALL OK');
