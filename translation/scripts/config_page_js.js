// ---- 第 0 步：全菜单默认配置（1.8.1zh 设置目录 + WebSerial O/W/C 协议） ----
const SETCAT = __SETCAT__;
const CFG_STORE = 'wx18zh_settings_cfg_v1';
let cfgTab = -1, cfgQuery = '', cfgVal = {};

function cfgFactory() {
  const v = {};
  for (const r of SETCAT.rows) if (r.n > 0) v[r.key] = r['def'];
  v.LANG = 0; v.HOME_HIDE = 0; v.TRIM10 = 0;
  for (let k = 0; k < 4; k++) v['DOCK' + k] = 0;
  return v;
}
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
function cfgChanged(r) { return cfgVal[r.key] !== undefined && cfgVal[r.key] !== r['def']; }
function cfgSetSt(s, cls) { const e = $('cfgSt'); e.textContent = s; e.className = 'status ' + (cls || ''); }
function cfgEsc(s) { return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;'); }

function cfgMatch(r) {
  if (!cfgQuery) return true;
  const q = cfgQuery.toLowerCase();
  return r.name.toLowerCase().includes(q) || r.key.toLowerCase().includes(q) || r.values.join(' ').toLowerCase().includes(q);
}
function cfgRender() {
  const tabs = $('cfgTabs'), body = $('cfgRows');
  tabs.innerHTML = ''; body.innerHTML = '';
  if (!cfgQuery) {
    const names = ['全部', ...SETCAT.groups];
    for (let i = -1; i < SETCAT.groups.length; i++) {
      const b = document.createElement('button');
      b.type = 'button'; b.textContent = names[i + 1]; b.className = (cfgTab === i ? 'on' : '');
      b.onclick = () => { cfgTab = i; cfgRender(); };
      tabs.appendChild(b);
    }
  } else tabs.innerHTML = '<span class="small">搜索结果（所有分组）</span>';
  let n = 0;
  for (const r of SETCAT.rows) {
    if (!r.n && r.key !== 'SET_HASHL' && r.key !== 'SET_HOMEICON' && r.key !== 'SET_DOCKC' && r.key !== 'SET_ABOUT') continue;
    if (cfgTab >= 0 && r.group !== cfgTab && !cfgQuery) continue;
    if (!cfgMatch(r)) continue;
    let html = '<div class="cfgr' + (cfgChanged(r) ? ' changed' : '') + (r.inactive || !r.n ? ' off' : '') + '">';
    html += '<div class="n">' + cfgEsc(r.name) + (cfgChanged(r) ? '<span class="b">已改</span>' : '') +
            '<small>' + cfgEsc(r.key) + (r.inactive ? ' · 本版本未启用' : '') + '</small></div>';
    if (r.n > 0) {
      const cur = cfgVal[r.key];
      html += '<select data-key="' + r.key + '">';
      for (let i = 0; i < r.n; i++)
        html += '<option value="' + i + '"' + (i === cur ? ' selected' : '') + '>' + cfgEsc(r.values[i] || ('值 ' + i)) + '</option>';
      html += '</select>';
    } else html += '<span class="small">' + (r.key === 'SET_HASHL' ? '固定九宫格，不可修改' : '在下方「主页图标 / 底部菜单」设置') + '</span>';
    html += '</div>';
    body.insertAdjacentHTML('beforeend', html);
    n++;
  }
  if (!n) body.innerHTML = '<p class="small">没有匹配的菜单项。</p>';
  body.querySelectorAll('select[data-key]').forEach(el => {
    el.onchange = () => { cfgVal[el.getAttribute('data-key')] = +el.value; cfgSave(); cfgRender(); };
  });
  cfgRenderExtras();
}
function cfgRenderExtras() {
  const E = SETCAT.extras, box = $('cfgExtras');
  let h = '<div class="gh" style="margin-bottom:4px">语言与界面布局（不在设置菜单行内，同样存于设置区）</div>';
  h += '<div class="cfge"><span class="n">' + cfgEsc(E.language.name) + '</span><select id="cfgLang">';
  E.language.values.forEach((v, i) => { h += '<option value="' + i + '"' + (cfgVal.LANG === i ? ' selected' : '') + '>' + cfgEsc(v) + '</option>'; });
  h += '</select><span class="small">选「简体中文」需已上传中文字库</span></div>';
  h += '<div class="cfge"><span class="n">' + cfgEsc(E.home_icons.name) + '</span>';
  E.home_icons.names.forEach((nm, i) => {
    const show = !((cfgVal.HOME_HIDE >> i) & 1);
    h += '<label class="cfgchk"><input type="checkbox" data-home="' + i + '"' + (show ? ' checked' : '') + '> ' + cfgEsc(nm) + '</label>';
  });
  h += '</div>';
  h += '<div class="cfge"><span class="n">' + cfgEsc(E.dock_slots.name) + '</span>';
  for (let k = 0; k < 4; k++) {
    h += '<select id="cfgDock' + k + '">';
    E.dock_slots.names.forEach((nm, i) => { h += '<option value="' + i + '"' + (cfgVal['DOCK' + k] === i ? ' selected' : '') + '>' + (k + 1) + ': ' + cfgEsc(nm) + '</option>'; });
    h += '</select>';
  }
  h += '</div>';
  h += '<div class="cfge"><span class="n">' + cfgEsc(E.trim_tenths.name) + '</span><select id="cfgTrim10">';
  for (let i = -9; i <= 9; i++) h += '<option value="' + i + '"' + (cfgVal.TRIM10 === i ? ' selected' : '') + '>' + (i > 0 ? '+' : '') + i + '</option>';
  h += '</select><span class="small">配合「频偏微调」整 ppm 使用</span></div>';
  box.innerHTML = h;
  $('cfgLang').onchange = e => { cfgVal.LANG = +e.target.value; cfgSave(); };
  for (let k = 0; k < 4; k++) $('cfgDock' + k).onchange = e => { cfgVal['DOCK' + k] = +e.target.value; cfgSave(); };
  $('cfgTrim10').onchange = e => { cfgVal.TRIM10 = +e.target.value; cfgSave(); };
  box.querySelectorAll('input[data-home]').forEach(el => {
    el.onchange = () => {
      const i = +el.getAttribute('data-home');
      if (el.checked) cfgVal.HOME_HIDE &= ~(1 << i); else cfgVal.HOME_HIDE |= (1 << i);
      cfgSave();
    };
  });
}

// ---- WebSerial: 0xAB 0xCD cmd len lo/hi payload checksum(=sum of cmd,len,data & 0xFF) ----
let cfgPort = null, cfgW = null, cfgR = null, cfgRx = [], cfgWaiter = null, cfgLoop = false;
function cfgFeed(chunk) {
  for (const b of chunk) cfgRx.push(b);
  while (cfgRx.length >= 6 && !(cfgRx[0] === 0xAB && cfgRx[1] === 0xCD)) cfgRx.shift();
  if (cfgRx.length >= 6) {
    const n = cfgRx[3] | (cfgRx[4] << 8);
    if (cfgRx.length >= 6 + n) {
      const f = cfgRx.splice(0, 6 + n);
      let s = 0; for (let i = 2; i < 5 + n; i++) s += f[i];
      if ((s & 0xFF) !== f[5 + n]) { log('配置通道应答校验错，丢弃'); return; }
      if (cfgWaiter) { const w = cfgWaiter; cfgWaiter = null; w({ cmd: f[2], payload: f.slice(5, 5 + n) }); }
    }
  }
}
async function cfgReadLoop() {
  cfgLoop = true;
  while (cfgLoop && cfgR) {
    try { const { value, done } = await cfgR.read(); if (done) break; if (value) cfgFeed(value); }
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
function cfgReply(cmd, ms) {
  return new Promise((res, rej) => {
    const t = setTimeout(() => { cfgWaiter = null; rej(new Error('串口超时')); }, ms);
    cfgWaiter = r => { clearTimeout(t); if (r.cmd !== (cmd | 0x80)) rej(new Error('应答命令不符 0x' + r.cmd.toString(16))); else res(r.payload); };
  });
}
async function cfgCmd(cmd, payload, ms) {
  const w = cfgReply(cmd, ms || 6000);
  await cfgSend(cmd, payload);
  return await w;
}
async function cfgConnect() {
  if (!('serial' in navigator)) throw new Error('此浏览器不支持 WebSerial，请用 Chrome 或 Edge 打开');
  cfgPort = await navigator.serial.requestPort();
  await cfgPort.open({ baudRate: 115200 });
  cfgW = cfgPort.writable.getWriter(); cfgR = cfgPort.readable.getReader();
  cfgRx = []; cfgWaiter = null; cfgReadLoop();
  const idp = await cfgCmd(0x49, new Uint8Array(0), 5000);
  const ver = String.fromCharCode.apply(null, Array.from(idp.slice(0, 14))).replace(/\0.*$/, '');
  if (!ver.includes('WAVEX DM-32')) throw new Error('对讲机未应答 WaveX（当前版本：' + (ver || '无') + '）；请开机并把线缆设为 PC link');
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
function cfgFromBlock(blk) {
  for (const r of SETCAT.rows) {
    if (!r.n || r.inactive) continue;
    const b = r.bits ? r.bits : [0, 8];
    cfgVal[r.key] = cfgGetByte(blk, r.off, b[0], b[1]);
  }
  const E = SETCAT.extras;
  cfgVal.LANG = cfgGetByte(blk, E.language.off, E.language.bits[0], E.language.bits[1]);
  cfgVal.HOME_HIDE = cfgGetByte(blk, E.home_icons.off, E.home_icons.bits[0], E.home_icons.bits[1]) & 0x1FF;
  for (let k = 0; k < 4; k++) cfgVal['DOCK' + k] = blk[E.dock_slots.off + k];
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
    for (let k = 0; k < 4; k++) blk[E.dock_slots.off + k] = cfgVal['DOCK' + k] % E.dock_slots.names.length;
    cfgSetByte(blk, E.trim_tenths.off, E.trim_tenths.bits[0], E.trim_tenths.bits[1], ((cfgVal.TRIM10 % 32) + 32) % 32);
  }
  return blk;
}
async function cfgReadCurrent() {
  $('cfgRead').disabled = true;
  try {
    cfgSetSt('正在连接电台…', '');
    const ver = await cfgConnect();
    await cfgCmd(0x4F, new Uint8Array(0), 5000);
    const blk = new Uint8Array(SETCAT.size);
    for (let off = 0; off < SETCAT.size; off += 512) {
      const len = Math.min(512, SETCAT.size - off), p = new Uint8Array(4);
      p[0] = off & 255; p[1] = off >> 8; p[2] = len & 255; p[3] = len >> 8;
      const r = await cfgCmd(0x52, p, 8000);
      if (r.length < len) throw new Error('设置块读取不完整');
      blk.set(r.subarray(0, len), off);
    }
    cfgFromBlock(blk);
    cfgSetSt('已读取电台当前设置（' + ver.trim() + '），页面已同步', 'ok');
    log('已读取电台设置块 ' + SETCAT.size + ' 字节');
  } catch (e) { cfgSetSt('读取失败：' + e.message, 'bad'); log('读取设置失败：' + e.message); }
  await cfgClose(); $('cfgRead').disabled = false;
}
async function cfgApplyToRadio() {
  $('cfgApply').disabled = true; $('cfgFill').style.width = '0';
  const scope = (document.querySelector('input[name=cfgScope]:checked') || { value: 'all' }).value;
  try {
    cfgSetSt('正在连接电台…', '');
    const ver = await cfgConnect();
    await cfgCmd(0x4F, new Uint8Array(0), 5000);
    const cur = new Uint8Array(SETCAT.size);
    for (let off = 0; off < SETCAT.size; off += 512) {
      const len = Math.min(512, SETCAT.size - off), p = new Uint8Array(4);
      p[0] = off & 255; p[1] = off >> 8; p[2] = len & 255; p[3] = len >> 8;
      const r = await cfgCmd(0x52, p, 8000);
      if (r.length < len) throw new Error('设置块读取不完整');
      cur.set(r.subarray(0, len), off);
    }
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
    for (let k = 0; k < runs.length; k++) {
      const [off, data] = runs[k], p = new Uint8Array(2 + data.length);
      p[0] = off & 255; p[1] = off >> 8; p.set(data, 2);
      await cfgCmd(0x57, p, 6000);
      $('cfgFill').style.width = ((k + 1) / runs.length * 100).toFixed(0) + '%';
    }
    const c = await cfgCmd(0x43, new Uint8Array(0), 10000);
    cfgSetSt(c[0] ? '写入成功并已保存（' + runs.length + ' 段）。请关机再开机一次让全部设置生效。' : '电台报告保存失败，请重试。', c[0] ? 'ok' : 'bad');
    log('默认设置写入完成，' + runs.length + ' 段，电台 ' + ver.trim());
  } catch (e) { cfgSetSt('写入失败：' + e.message, 'bad'); log('写入设置失败：' + e.message); }
  await cfgClose(); $('cfgApply').disabled = false;
}

cfgLoad(); cfgRender();
$('cfgSearch').oninput = e => { cfgQuery = e.target.value.trim(); cfgRender(); };
$('cfgFactory').onclick = () => { cfgVal = cfgFactory(); cfgSave(); cfgRender(); cfgSetSt('已恢复固件出厂默认（尚未写入电台）', ''); };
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
