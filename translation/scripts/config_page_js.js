// ---- 第 0 步：全菜单默认配置（1.8.1zh 设置目录 + WebSerial O/W/C 协议） ----
const SETCAT = __SETCAT__;
const CFG_STORE = 'wx18zh_settings_cfg_v2';
const CFG_DEFAULT = SETCAT.radio_default || {};
let cfgTab = -1, cfgQuery = '', cfgVal = {};
const ROW_BY_KEY = {};
for (const r of SETCAT.rows) ROW_BY_KEY[r.key] = r;

function cfgFirmwareDefault() {
  const v = {};
  for (const r of SETCAT.rows) if (r.n > 0) v[r.key] = r['def'];
  v.LANG = 0; v.HOME_HIDE = 0; v.TRIM10 = 0;
  for (let k = 0; k < 4; k++) v['DOCK' + k] = k;   // each slot's built-in (0 -> dock0[k])
  return v;
}
function cfgFactory() { return Object.assign(cfgFirmwareDefault(), CFG_DEFAULT); }  // page default = radio's current settings
function cfgCN() {
  const v = cfgFactory();
  v.LANG = 2;           // 简体中文
  v.SET_TZ = 16;        // 中国
  v.SET_HOURS = 1;      // 24 h
  v.SET_APRSF = 1;      // 144.800 (IARU R1 / 国内常用)
  v.SET_PAGERMODE = 0;  // POCSAG + FLEX
  v.SET_PAGEALERT = 0;  // 亮屏 + 声音
  v.SET_BOOTSND = 0;    // 开机音开
  return v;
}
function cfgLoad() {
  cfgVal = cfgFactory();
  try {
    const s = JSON.parse(localStorage.getItem(CFG_STORE) || '{}');
    for (const k of Object.keys(cfgVal)) if (typeof s[k] === 'number') cfgVal[k] = s[k];
  } catch (e) {}
}
function cfgSave() { try { localStorage.setItem(CFG_STORE, JSON.stringify(cfgVal)); } catch (e) {} }
function cfgBaseOf(k) { return CFG_DEFAULT[k] !== undefined ? CFG_DEFAULT[k] : (ROW_BY_KEY[k] ? ROW_BY_KEY[k]['def'] : 0); }
function cfgChanged(r) { return cfgVal[r.key] !== undefined && cfgVal[r.key] !== cfgBaseOf(r.key); }
function cfgSetSt(s, cls) { const e = $('cfgSt'); e.textContent = s; e.className = 'status ' + (cls || ''); }
function cfgEsc(s) { return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;'); }
function cfgBar(pct) { const b = $('cfgFill'); if (b) b.style.width = Math.max(0, Math.min(100, pct || 0)).toFixed(0) + '%'; }

function cfgMatchItem(it) {
  if (!cfgQuery) return true;
  const q = cfgQuery.toLowerCase();
  if (it.kind === 'set') {
    const r = ROW_BY_KEY[it.key];
    return r && (r.name.toLowerCase().includes(q) || r.key.toLowerCase().includes(q) || r.values.join(' ').toLowerCase().includes(q));
  }
  const e = SETCAT.extras[it.key];
  return e && (e.name.toLowerCase().includes(q) || it.key.toLowerCase().includes(q) ||
    (e.values || []).join(' ').toLowerCase().includes(q) || (e.names || []).join(' ').toLowerCase().includes(q));
}
function cfgSetHtml(r) {
  const ch = cfgChanged(r);
  let html = '<div class="cfgr' + (ch ? ' changed' : '') + (r.inactive || !r.n ? ' off' : '') + '">';
  html += '<div class="n">' + cfgEsc(r.name) + (ch ? '<span class="b">已改</span>' : '') +
          '<small>' + cfgEsc(r.key) + (r.sub ? ' · ' + cfgEsc(r.sub) : '') + (r.inactive ? ' · 本版本未启用' : '') + '</small></div>';
  if (r.n > 0) {
    html += '<select data-key="' + r.key + '">';
    for (let i = 0; i < r.n; i++)
      html += '<option value="' + i + '"' + (i === cfgVal[r.key] ? ' selected' : '') + '>' + cfgEsc(r.values[i] || ('值 ' + i)) + '</option>';
    html += '</select>';
  } else html += '<span class="small">' + (r.key === 'SET_HASHL' ? '固定九宫格，不可修改' : '见本模块「主页图标 / 底部菜单」') + '</span>';
  return html + '</div>';
}
function cfgExtraHtml(k) {
  const E = SETCAT.extras, e = E[k];
  const base = cfgBaseOf(k), ch = cfgVal[k] !== undefined && cfgVal[k] !== base;
  let h = '<div class="cfgr wide' + (ch ? ' changed' : '') + '"><div class="n">' + cfgEsc(e.name) +
          (ch ? '<span class="b">已改</span>' : '') + '<small>设置区扩展 · ' + cfgEsc(k) + '</small></div><div class="cfge" style="margin:0">';
  if (k === 'language') {
    h += '<select id="cfgLang">';
    e.values.forEach((v, i) => { h += '<option value="' + i + '"' + (cfgVal.LANG === i ? ' selected' : '') + '>' + cfgEsc(v) + '</option>'; });
    h += '</select><span class="small">选「简体中文」需已上传中文字库</span>';
  } else if (k === 'home_icons') {
    e.names.forEach((nm, i) => {
      const show = !((cfgVal.HOME_HIDE >> i) & 1);
      h += '<label class="cfgchk"><input type="checkbox" data-home="' + i + '"' + (show ? ' checked' : '') + '> ' + cfgEsc(nm) + '</label>';
    });
  } else if (k === 'dock_slots') {
    for (let s = 0; s < 4; s++) {
      h += '<select id="cfgDock' + s + '">';
      e.names.forEach((nm, i) => {
        const dis = i < 4 && i !== s ? ' disabled' : '';
        h += '<option value="' + i + '"' + (cfgVal['DOCK' + s] === i ? ' selected' : '') + dis + '>' + (s + 1) + ': ' + cfgEsc(nm) + '</option>';
      });
      h += '</select>';
    }
    h += '<span class="small">0-3 为各槽位原内置项；4 起为桌面图标功能</span>';
  } else if (k === 'trim_tenths') {
    h += '<select id="cfgTrim10">';
    for (let i = -9; i <= 9; i++) h += '<option value="' + i + '"' + (cfgVal.TRIM10 === i ? ' selected' : '') + '>' + (i > 0 ? '+' : '') + i + '</option>';
    h += '</select><span class="small">配合「频偏微调」整 ppm 使用</span>';
  }
  return h + '</div></div>';
}
function cfgRender() {
  const tabs = $('cfgTabs'), body = $('cfgRows');
  tabs.innerHTML = '';
  if (!cfgQuery) {
    const names = ['全部', ...SETCAT.groups];
    for (let i = -1; i < SETCAT.groups.length; i++) {
      const b = document.createElement('button');
      b.type = 'button'; b.textContent = names[i + 1]; b.className = (cfgTab === i ? 'on' : '');
      b.onclick = () => { cfgTab = i; cfgRender(); };
      tabs.appendChild(b);
    }
  } else tabs.innerHTML = '<span class="small">搜索结果（按模块排序）</span>';
  let h = '', n = 0;
  for (let gi = 0; gi < SETCAT.groups.length; gi++) {
    if (cfgTab >= 0 && gi !== cfgTab && !cfgQuery) continue;
    let items = [];
    for (const it of SETCAT.module_items[gi]) {
      if (it.kind === 'set') {
        const r = ROW_BY_KEY[it.key];
        if (!r || (r.inactive && !cfgQuery)) continue;
      }
      if (cfgMatchItem(it)) items.push(it);
    }
    if (!items.length) { if (cfgQuery) continue; if (cfgTab === gi) h += '<p class="small">本模块无设置项。</p>'; continue; }
    if (!cfgQuery) h += '<div class="gh" style="margin:12px 0 6px">' + cfgEsc(SETCAT.groups[gi]) + ' <span class="small">（' + items.length + ' 项）</span></div>';
    for (const it of items) {
      h += it.kind === 'set' ? cfgSetHtml(ROW_BY_KEY[it.key]) : cfgExtraHtml(it.key);
      n++;
    }
  }
  body.innerHTML = n ? h : '<p class="small">没有匹配的菜单项。</p>';
  body.querySelectorAll('select[data-key]').forEach(el => {
    el.onchange = () => { cfgVal[el.getAttribute('data-key')] = +el.value; cfgSave(); cfgRender(); };
  });
  const lang = $('cfgLang'); if (lang) lang.onchange = e => { cfgVal.LANG = +e.target.value; cfgSave(); cfgRender(); };
  for (let k = 0; k < 4; k++) { const d = $('cfgDock' + k); if (d) d.onchange = e => { cfgVal['DOCK' + k] = +e.target.value; cfgSave(); cfgRender(); }; }
  const tr = $('cfgTrim10'); if (tr) tr.onchange = e => { cfgVal.TRIM10 = +e.target.value; cfgSave(); cfgRender(); };
  body.querySelectorAll('input[data-home]').forEach(el => {
    el.onchange = () => {
      const i = +el.getAttribute('data-home');
      if (el.checked) cfgVal.HOME_HIDE &= ~(1 << i); else cfgVal.HOME_HIDE |= (1 << i);
      cfgSave(); cfgRender();
    };
  });
}

// ---- WebSerial: 0xAB 0xCD cmd len lo/hi payload checksum(=sum of cmd,len,data & 0xFF) ----
let cfgPort = null, cfgW = null, cfgR = null, cfgRx = [], cfgWaiter = null, cfgLoop = false, cfgDrain = false;
function cfgFeed(chunk) {
  for (const b of chunk) cfgRx.push(b);
  if (cfgRx.length > 4096) cfgRx.splice(0, cfgRx.length - 4096);
  for (;;) {
    let i = 0;
    while (i + 1 < cfgRx.length && !(cfgRx[i] === 0xAB && cfgRx[i + 1] === 0xCD)) i++;
    if (i) cfgRx.splice(0, i);
    if (cfgRx.length < 6) return;
    const n = cfgRx[3] | (cfgRx[4] << 8);
    if (n > 1030) { cfgRx.shift(); continue; }        // bogus length: resync on the next 0xAB 0xCD
    if (cfgRx.length < 6 + n) return;
    const f = cfgRx.splice(0, 6 + n);
    let s = 0; for (let j = 2; j < 5 + n; j++) s += f[j];
    if ((s & 0xFF) !== f[5 + n]) { log('配置通道应答校验错，丢弃并重新同步'); continue; }
    if (cfgWaiter) {
      if (!(f[2] & 0x80)) continue;                   // not an answer frame: ignore
      const w = cfgWaiter; cfgWaiter = null;
      w({ cmd: f[2], payload: new Uint8Array(f.slice(5, 5 + n)) });
    }
  }
}
async function cfgReadLoop() {
  cfgLoop = true;
  while (cfgLoop && cfgR) {
    try { const { value, done } = await cfgR.read(); if (done) break; if (value && !cfgDrain) cfgFeed(value); }
    catch (e) { break; }
  }
  cfgLoop = false;
}
async function cfgSend(cmd, payload) {
  const n = payload.length, f = new Uint8Array(6 + n);
  f[0] = 0xAB; f[1] = 0xCD; f[2] = cmd; f[3] = n & 255; f[4] = n >> 8;
  let s = cmd + f[3] + f[4];
  for (let i = 0; i < n; i++) { f[5 + i] = payload[i]; s += payload[i]; }
  f[5 + n] = s & 0xFF;
  await cfgW.write(f);
}
async function cfgCmd(cmd, payload, ms, tries) {
  const want = cmd | 0x80, timeout = ms || 6000, n = tries || 1;
  for (let k = 0; k < n; k++) {
    if (k) { cfgRx = []; await new Promise(r => setTimeout(r, 80)); }
    let timer = null, waiter = null;
    const p = new Promise((res, rej) => {
      waiter = r => {
        if (r.cmd !== want) { log('忽略非预期应答 0x' + r.cmd.toString(16)); return; }
        clearTimeout(timer); if (cfgWaiter === waiter) cfgWaiter = null; res(r.payload);
      };
      timer = setTimeout(() => {
        if (cfgWaiter === waiter) cfgWaiter = null;
        rej(new Error('串口超时（命令 0x' + cmd.toString(16).toUpperCase() + ' 无应答）'));
      }, timeout);
      cfgWaiter = waiter;
    });
    try { await cfgSend(cmd, payload); return await p; }
    catch (e) {
      clearTimeout(timer); if (cfgWaiter === waiter) cfgWaiter = null;
      if (k + 1 >= n) throw e;
      log('命令 0x' + cmd.toString(16).toUpperCase() + ' 无应答，重试 ' + (k + 1) + '/' + (n - 1) + '…');
    }
  }
}
async function cfgConnect() {
  if (!('serial' in navigator)) throw new Error('此浏览器不支持 WebSerial，请用 Chrome 或 Edge 打开');
  cfgPort = await navigator.serial.requestPort();
  await cfgPort.open({ baudRate: 115200 });
  cfgW = cfgPort.writable.getWriter(); cfgR = cfgPort.readable.getReader();
  cfgRx = []; cfgWaiter = null; cfgDrain = true; cfgReadLoop();
  await new Promise(r => setTimeout(r, 180));        // discard residual bytes from the previous session
  cfgRx = []; cfgDrain = false;
  let ver = '';
  for (let k = 0; k < 3; k++) {
    try {
      const idp = await cfgCmd(0x49, new Uint8Array(0), 2500, 2);
      ver = String.fromCharCode.apply(null, Array.from(idp.slice(0, 14))).replace(/\0.*$/, '');
      if (ver.includes('WAVEX DM-32')) break;
      throw new Error('对讲机未应答 WaveX（当前身份：' + (ver || '无') + '）；请开机并把线缆设为 PC link');
    } catch (e) {
      if (k === 2) throw e;
      cfgRx = []; log('身份探测无应答，重拨串口…');
    }
  }
  return ver;
}
async function cfgClose() {
  cfgLoop = false;
  try { if (cfgR) cfgR.releaseLock(); } catch (e) {}
  try { if (cfgW) cfgW.releaseLock(); } catch (e) {}
  try { if (cfgPort) await cfgPort.close(); } catch (e) {}
  cfgPort = cfgW = cfgR = null;
}
function cfgGetByte(blk, off, bit, n) {
  let v = 0;
  for (let i = 0; i < n; i++, bit++) v |= ((blk[off + (bit >> 3)] >> (bit & 7)) & 1) << i;
  return v;
}
function cfgSetByte(blk, off, bit, n, v) {
  for (let i = 0; i < n; i++, bit++) {
    const at = off + (bit >> 3), m = 1 << (bit & 7);
    if ((v >> i) & 1) blk[at] |= m; else blk[at] &= ~m;
  }
}
// firmware: x[180+k] = 0 -> built-in dock0[k], 1..20 -> dock_cands[v-1]; config JSON: 0..3 built-ins, 4..23 candidates
function cfgDockToByte(k, v) { return v === k ? 0 : (v >= 4 ? v - 3 : 0); }
function cfgDockFromByte(k, b) { return b === 0 ? k : b + 3; }
function cfgFromBlock(blk) {
  for (const r of SETCAT.rows) {
    if (!r.n || r.inactive) continue;
    const b = r.bits ? r.bits : [0, 8];
    cfgVal[r.key] = cfgGetByte(blk, r.off, b[0], b[1]);
  }
  const E = SETCAT.extras;
  cfgVal.LANG = cfgGetByte(blk, E.language.off, E.language.bits[0], E.language.bits[1]);
  cfgVal.HOME_HIDE = cfgGetByte(blk, E.home_icons.off, E.home_icons.bits[0], E.home_icons.bits[1]) & 0x1FF;
  for (let k = 0; k < 4; k++) cfgVal['DOCK' + k] = cfgDockFromByte(k, blk[E.dock_slots.off + k]);
  let t = cfgGetByte(blk, E.trim_tenths.off, E.trim_tenths.bits[0], E.trim_tenths.bits[1]);
  if (t >= 16) t -= 32;
  cfgVal.TRIM10 = t >= -9 && t <= 9 ? t : 0;
  cfgSave(); cfgRender();
}
function cfgToBlock(blk, scope) {
  const all = scope === 'all';
  for (const r of SETCAT.rows) {
    if (!r.n || r.inactive) continue;
    if (!all && !cfgChanged(r)) continue;
    const b = r.bits ? r.bits : [0, 8];
    cfgSetByte(blk, r.off, b[0], b[1], cfgVal[r.key] % r.n);
  }
  const E = SETCAT.extras;
  if (all) {
    cfgSetByte(blk, E.language.off, E.language.bits[0], E.language.bits[1], cfgVal.LANG % 3);
    let hide = cfgVal.HOME_HIDE & 0x1FF;
    if (hide === 0x1FF) hide = 0;
    cfgSetByte(blk, E.home_icons.off, E.home_icons.bits[0], E.home_icons.bits[1], hide);
    for (let k = 0; k < 4; k++) blk[E.dock_slots.off + k] = cfgDockToByte(k, cfgVal['DOCK' + k]);
    cfgSetByte(blk, E.trim_tenths.off, E.trim_tenths.bits[0], E.trim_tenths.bits[1], ((cfgVal.TRIM10 % 32) + 32) % 32);
  }
  return blk;
}
async function cfgFetchBlock(onProgress) {
  const blk = new Uint8Array(SETCAT.size), chunks = Math.ceil(SETCAT.size / 256);
  for (let off = 0, k = 0; off < SETCAT.size; off += 256, k++) {
    const len = Math.min(256, SETCAT.size - off), p = new Uint8Array(4);
    p[0] = off & 255; p[1] = off >> 8; p[2] = len & 255; p[3] = len >> 8;
    const r = await cfgCmd(0x52, p, 5000, 2);
    if (r.length < len) throw new Error('设置块读取不完整（偏移 ' + off + '）');
    blk.set(r.subarray ? r.subarray(0, len) : r, off);
    if (onProgress) onProgress(k + 1, chunks, off + len, SETCAT.size);
  }
  return blk;
}
function cfgErrHint(e) {
  return e.message.includes('超时')
    ? e.message + '；请确认电台已开机、线缆设为 PC link，关闭其他占用串口的程序后重试'
    : e.message;
}
async function cfgReadCurrent() {
  $('cfgRead').disabled = true; cfgBar(0);
  try {
    cfgSetSt('正在连接电台…', '');
    const ver = await cfgConnect();
    log('已连接电台 ' + ver.trim());
    cfgBar(0);
    cfgSetSt('正在读取电台设置（0/9）…', '');
    await cfgCmd(0x4F, new Uint8Array(0), 5000, 2);
    const blk = await cfgFetchBlock((k, n, got, total) => {
      cfgBar(k / n * 100);
      cfgSetSt('正在读取电台设置 ' + k + '/' + n + '（' + got + '/' + total + ' 字节）…', '');
    });
    cfgBar(100);
    cfgFromBlock(blk);
    cfgSetSt('已读取电台当前设置（' + ver.trim() + '），页面已同步', 'ok');
    log('已读取电台设置块 ' + SETCAT.size + ' 字节');
  } catch (e) { cfgSetSt('读取失败：' + cfgErrHint(e), 'bad'); log('读取设置失败：' + cfgErrHint(e)); }
  await cfgClose(); $('cfgRead').disabled = false;
}
async function cfgApplyToRadio() {
  $('cfgApply').disabled = true; cfgBar(0);
  const scope = (document.querySelector('input[name=cfgScope]:checked') || { value: 'all' }).value;
  try {
    cfgSetSt('正在连接电台…', '');
    const ver = await cfgConnect();
    log('已连接电台 ' + ver.trim() + '，准备' + (scope === 'all' ? '覆盖全部设置' : '只写已改项'));
    cfgSetSt('正在读取电台当前设置（0/9）…', '');
    await cfgCmd(0x4F, new Uint8Array(0), 5000, 2);
    const cur = await cfgFetchBlock((k, n, got, total) => {
      cfgBar(k / n * 100);
      cfgSetSt('正在读取电台当前设置 ' + k + '/' + n + '（' + got + '/' + total + ' 字节）…', '');
    });
    const tgt = cfgToBlock(new Uint8Array(cur), scope);
    const runs = [];
    for (let i = 4; i < SETCAT.size - 4;) {
      if (cur[i] === tgt[i]) { i++; continue; }
      const s = i;
      while (i < SETCAT.size - 4 && i - s < 240 && cur[i] !== tgt[i]) i++;
      runs.push([s, tgt.subarray(s, i)]);
    }
    if (!runs.length) { cfgSetSt('配置与电台当前设置一致，无需写入', 'ok'); await cfgClose(); $('cfgApply').disabled = false; return; }
    cfgSetSt('正在写入 ' + runs.length + ' 段设置…', '');
    log('开始写入 ' + runs.length + ' 段，共 ' + SETCAT.size + ' 字节设置区');
    for (let k = 0; k < runs.length; k++) {
      const [off, data] = runs[k], p = new Uint8Array(2 + data.length);
      p[0] = off & 255; p[1] = off >> 8; p.set(data, 2);
      await cfgCmd(0x57, p, 6000, 3);
      cfgBar((k + 1) / runs.length * 100);
    }
    cfgSetSt('正在保存设置（请勿断电）…', '');
    let c;
    try { c = await cfgCmd(0x43, new Uint8Array(0), 20000, 1); }
    catch (e) { throw new Error('保存提交无应答，改动可能已写入但未确认：' + e.message); }
    cfgSetSt(c[0] ? '写入成功并已保存（' + runs.length + ' 段）。请关机再开机一次让全部设置生效。' : '电台报告保存失败，请重试。', c[0] ? 'ok' : 'bad');
    log('默认设置写入完成，' + runs.length + ' 段，电台 ' + ver.trim());
  } catch (e) { cfgSetSt('写入失败：' + cfgErrHint(e), 'bad'); log('写入设置失败：' + cfgErrHint(e)); }
  await cfgClose(); $('cfgApply').disabled = false;
}

cfgLoad(); cfgRender();
$('cfgSearch').oninput = e => { cfgQuery = e.target.value.trim(); cfgRender(); };
$('cfgFactory').onclick = () => { cfgVal = cfgFirmwareDefault(); cfgSave(); cfgRender(); cfgSetSt('已恢复固件出厂默认（尚未写入电台）；点「读取电台当前设置」可回到本机默认', ''); };
$('cfgCN').onclick = () => { cfgVal = cfgCN(); cfgSave(); cfgRender(); cfgSetSt('已载入中国常用默认：简体中文 / 时区中国 / 24h / APRS 144.800（尚未写入电台）', ''); };
$('cfgRead').onclick = cfgReadCurrent;
$('cfgApply').onclick = cfgApplyToRadio;
$('cfgExport').onclick = () => {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([JSON.stringify(cfgVal, null, 2)], { type: 'application/json' }));
  a.download = 'WaveX-DM32-1.8.1zh-默认设置.json'; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 5000);
};
$('cfgImport').onclick = () => $('cfgFile').click();
$('cfgFile').onchange = e => {
  const f = e.target.files[0]; if (!f) return;
  const rd = new FileReader();
  rd.onload = () => {
    try {
      const o = JSON.parse(rd.result), base = cfgFactory();
      for (const k of Object.keys(base)) if (typeof o[k] === 'number') base[k] = o[k];
      cfgVal = base; cfgSave(); cfgRender(); cfgSetSt('已导入配置文件（尚未写入电台）', 'ok');
    } catch (err) { cfgSetSt('导入失败：JSON 格式不对', 'bad'); }
  };
  rd.readAsText(f); e.target.value = '';
};
