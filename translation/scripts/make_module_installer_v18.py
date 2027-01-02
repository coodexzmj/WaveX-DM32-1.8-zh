# -*- coding: utf-8 -*-
"""Build the all-in-one Chinese flash + font upload + CPS page for WaveX DM-32 1.8.

One page, three steps:
  1) 刷固件: 语言 / 功能模块 / 内置声码器 95,736 B 一并写入 0x030E8000
  2) 传字库: 内嵌 zhfont.bin (16 px 全库) 通过固件 port.c 'z' 命令写入 0x748000
  3) 写频: 内嵌完整中文版 WaveX CPS，点击跳转到 CPS 页面（右下角可返回）
"""
import base64, hashlib, io, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, 'work')
SRC = os.path.join(WORK, 'wavex-dm32-1.8-installer.html')
OUT = os.path.join(ROOT, 'WaveX-DM32-1.8-中文版模块刷机页.html')

def load_bin(p):
    b = open(p, 'rb').read()
    return base64.b64encode(b).decode('ascii'), hashlib.sha256(b).hexdigest(), len(b)

zh_b64, zh_sha, zh_len = load_bin(os.path.join(ROOT, 'v18m', 'src', 'build', 'wavex-dm32.bin'))
zl_b64, zl_sha, zl_len = load_bin(os.path.join(ROOT, 'v18nm', 'src', 'build', 'wavex-dm32.bin'))
en_b64, en_sha, en_len = load_bin(os.path.join(WORK, 'wavex-dm32-1.8-official-en.bin'))
codec = open(os.path.join(WORK, 'codec_050.slot.bin'), 'rb').read()
assert codec[:8] == b'WXCODEC1' and len(codec) == 95736
codec_b64 = base64.b64encode(codec).decode('ascii')
pack = open(os.path.join(WORK, 'zhfont.bin'), 'rb').read()
assert pack[:4] == b'WXGF'
font_b64 = base64.b64encode(pack).decode('ascii')
font_sha = hashlib.sha256(pack).hexdigest()
font_len = len(pack)
font_secs = (font_len + 4095) // 4096
catalog = io.open(os.path.join(WORK, 'settings_catalog.json'), encoding='utf-8').read()
assert '</script' not in catalog.lower()

# ---------- 中文版 CPS 单页打包（全部 JS / CSS / 模拟器 wasm / 电台照片内嵌） ----------
CPS_DIR = os.path.join(os.path.dirname(ROOT), 'cps', 'dist', 'WaveX-DM32-CPS-中文版')
def read_txt(p):
    return io.open(p, encoding='utf-8', errors='replace').read()

def inline_js(fn, repls=()):
    js = read_txt(os.path.join(CPS_DIR, fn))
    for a, b in repls:
        assert a in js, (fn, a)
        js = js.replace(a, b)
    js = re.sub(r'//# sourceMappingURL=.*', '', js)
    assert '</script' not in js.lower(), fn
    return js

cps_idx = read_txt(os.path.join(CPS_DIR, 'index.html'))
cps_css = re.search(r'<style>([\s\S]*?)</style>', cps_idx).group(1)
favicon_b64 = base64.b64encode(open(os.path.join(CPS_DIR, 'favicon.svg'), 'rb').read()).decode('ascii')
wasm_b64 = base64.b64encode(open(os.path.join(CPS_DIR, 'dm32', 'wavex-dm32.wasm'), 'rb').read()).decode('ascii')
photo_b64 = base64.b64encode(open(os.path.join(CPS_DIR, 'dm32', 'radio.webp'), 'rb').read()).decode('ascii')

cps_js = [
    inline_js('preact.min.umd.js'),
    inline_js('wx-core.js'),
    inline_js('cps.js'),
    inline_js('dc-lite.js'),
    inline_js('pages.js', [(r"photo: 'dm32/radio.webp'", 'photo: window.__CPS_PHOTO__')]),
    inline_js('pick.js'),
    inline_js('zh-cps.js'),
    inline_js('dm32/radio-dm32.js', [(r"opts.photo || '/dm32/radio.webp'", 'opts.photo || window.__CPS_PHOTO__')]),
]
cps_hook = '''(function(){
  var W = "__CPS_WASM_B64__", P = "__CPS_PHOTO_B64__";
  function bytes(b64){ var s = atob(b64), a = new Uint8Array(s.length); for (var i = 0; i < s.length; i++) a[i] = s.charCodeAt(i); return a; }
  var wasm = null;
  window.__CPS_PHOTO__ = "data:image/webp;base64," + P;
  var orig = window.fetch;
  window.fetch = function(u, o){
    var k = String(u);
    if (k.indexOf("wavex-dm32.wasm") >= 0) {
      if (!wasm) wasm = bytes(W);
      return Promise.resolve(new Response(wasm, { headers: { "Content-Type": "application/wasm" } }));
    }
    if (k.indexOf("dm32/radio.webp") >= 0 || k.indexOf("hh.json") >= 0)
      return Promise.resolve(new Response(new Uint8Array(0), { status: 404 }));
    return orig.apply(this, arguments);
  };
})();'''.replace('__CPS_WASM_B64__', wasm_b64).replace('__CPS_PHOTO_B64__', photo_b64)

cps_back = ('<button id="__backFlash" type="button" title="返回刷机页" style="position:fixed;z-index:999999;'
            'bottom:14px;right:14px;padding:9px 16px;border:1px solid #2bb8ff;border-radius:10px;'
            'background:#0d151e;color:#eaf2f9;font:600 13px system-ui,sans-serif;cursor:pointer;'
            'box-shadow:0 4px 16px #0008">← 返回刷机页</button>'
            '<script>document.getElementById("__backFlash").onclick=function(){'
            'try{history.replaceState(null,"",location.pathname+location.search);}catch(e){}'
            'location.reload();};</script>')

cps_html = ('<!doctype html>\n<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            '<link rel="icon" href="data:image/svg+xml;base64,' + favicon_b64 + '">\n'
            '<title>WaveX CPS 汉化版 — 宝锋 DM-32</title>\n<style>' + cps_css + '</style>\n</head>\n'
            '<body>\n<div id="app"></div>\n<noscript><p style="color:#eaf2f9;font:16px sans-serif;'
            'padding:24px">WaveX CPS 需要 JavaScript，请在电脑上用 Chrome 或 Edge 打开。</p></noscript>\n'
            + cps_back + '\n<script>' + cps_hook + '</script>\n'
            + '\n'.join('<script>' + j + '</script>' for j in cps_js)
            + '\n</body>\n</html>\n')
assert '</script' not in cps_hook.lower()
cps_b64 = base64.b64encode(cps_html.encode('utf-8')).decode('ascii')
cps_sha = hashlib.sha256(cps_html.encode('utf-8')).hexdigest()
cps_len = len(cps_html.encode('utf-8'))

s = io.open(SRC, encoding='utf-8').read()
orig = s

def rep(a, b, n=1):
    global s
    c = s.count(a)
    assert c == n, 'expected %d, got %d: %r' % (n, c, a[:80])
    s = s.replace(a, b)

# ---------- 1) firmware variants ----------
s, n = re.subn(r'(const WAVEX = \{ version: "1\.8", b64: ")[^"]*(", sha256: ")[^"]*("\s*\})',
               lambda m: m.group(1) + zh_b64 + m.group(2) + zh_sha + m.group(3), s, count=1)
assert n == 1, 'WAVEX object not found'
i = s.index('const WAVEX = {')
j = s.index('\n', i) + 1
extra = ('// 变体 2: 中文版, 无 P25 集群 (v18n 构建, 不含 PR262 代码)\n'
         'const WAVEX_NOP25 = { version: "1.8", b64: "' + zl_b64 + '", sha256: "' + zl_sha + '" };\n'
         '// 变体 3: 官方 v1.8 英文原版固件 (原封不动)\n'
         'const WAVEX_EN = { version: "1.8", b64: "' + en_b64 + '", sha256: "' + en_sha + '" };\n')
s = s[:j] + extra + s[j:]

# ---------- 2) built-in voice codec (always written) ----------
anchor = 'let codecSlot = null;'
inject = (anchor + '\n'
          '// 内置声码器: 宝锋 DM32 NRFB 050 (重定位为 DM32 NRF 049 布局; code cd0820a1…, tables 10684c33…)\n'
          'const PRECODEC = "' + codec_b64 + '";\n'
          'try { codecSlot = Uint8Array.from(atob(PRECODEC), c => c.charCodeAt(0));\n'
          '  const s = $("stStock"); if (s) { s.textContent = "已内置声码器（宝锋 DM32 NRFB 050，95,736 字节）"; s.style.color = "var(--green)"; } } catch (e) {}')
rep(anchor, inject)

# ---------- 3) replace <main> ----------
i_pc = s.index('<div class="card" id="pc">')
i_log = s.index('<div class="card">\n    <h2>If something goes wrong</h2>')
pc_block = s[i_pc:i_log]

new_main = '''<main>
  <header><div class="logo">W</div><h1>WaveX DM-32 1.8 刷机</h1></header>
  <p class="lede">先配置全部菜单默认设置，再刷机、传字库、写频 · 单文件离线可用（Chrome / Edge）</p>

  <div class="card" id="cfg0">
    <h2>第 0 步：配置默认设置（刷机前）</h2>
    <p class="small" style="margin-top:-6px">刷机只会覆盖固件，<b>不会擦掉数据闪存里的设置区</b>（<code>0x71E000 / 0x71F000</code>），所以上次留下的旧设置会一直沿用，看起来像「默认选项不对劲」。在这里把所有菜单项设成你要的默认值，刷完机后连上写频线点「写入电台」，即可一次性覆盖旧设置（不影响信道、区域、联系人、呼号、DMR ID 与校准数据）。</p>
    <div class="row" style="flex-wrap:wrap;gap:8px">
      <input id="cfgSearch" type="search" placeholder="搜索设置项（中文 / 英文 key）" style="flex:1;min-width:200px">
      <button id="cfgFactory" class="alt" type="button">恢复固件出厂默认</button>
      <button id="cfgCN" class="alt" type="button">载入中国常用默认</button>
      <button id="cfgRead" class="alt" type="button">读取电台当前设置</button>
      <button id="cfgExport" class="alt" type="button">导出配置</button>
      <button id="cfgImport" class="alt" type="button">导入配置</button>
      <input id="cfgFile" type="file" accept=".json" style="display:none">
    </div>
    <p class="small" style="margin:6px 0 0">配置自动保存在本浏览器，下次打开仍保留；「导出配置」可存成 JSON 文件给别的电脑用。</p>
    <div id="cfgTabs" class="cfgtabs"></div>
    <div id="cfgRows" class="cfgrows"></div>
    <div id="cfgExtras" class="cfgextras"></div>
    <div class="grp" style="border-top:1px solid var(--group);padding-top:12px">
      <div class="gh">写入电台设置区</div>
      <p class="small" style="margin:4px 0 8px">电台需已运行 WaveX，且 <code>设置 → 扫描与更多 → 线缆</code> 选为 <code>PC link</code>；写频线保持连接。写入后请<b>关机再开机一次</b>让全部设置生效。</p>
      <div class="row" style="flex-wrap:wrap;gap:8px">
        <label class="opt" style="margin:0"><input type="radio" name="cfgScope" value="all" checked> <span>覆盖全部设置项（推荐，保证与页面一致）</span></label>
        <label class="opt" style="margin:0"><input type="radio" name="cfgScope" value="diff"> <span>仅写入相对出厂默认已修改的项</span></label>
      </div>
      <div class="row" style="margin-top:10px"><button id="cfgApply" type="button">连接并写入配置</button></div>
      <div class="bar"><div id="cfgFill"></div></div>
      <p class="status" id="cfgSt" role="status">等待配置</p>
    </div>
  </div>

  <div class="card" id="unsupported">当前浏览器不支持串口。请在电脑上使用 <b>Chrome</b> 或 <b>Edge</b> 打开本页。</div>

  <div class="card" id="patches">
    <h2>这是什么：相对官方 v1.8 多了哪些补丁（仅中文版）</h2>
    <p class="small">以下为「中文版」相对官方发布 v1.8 的全部固件增量；选「英文原版」刷入的是官方 v1.8 原封镜像，不含任何一项。</p>
    <ul class="small" style="margin:0;padding-left:20px">
      <li><b>PR #311 多语言框架</b>：全界面 2,238 个文案 key 化，默认简体中文，设置 → 语言 可切英文（未搬匈牙利语）。</li>
      <li><b>简体中文词条与外置 GB2312 全字库</b>：759 条 GB2312 译文（其余英文回退）；外置字库包 <code>WXGF</code> v1（16 px 全 7,445 字，固件按目标字号缩小绘制，中英文混排等高不模糊），支持中文信道名/区名/联系人名；未传字库自动显示英文，传完立即自动切中文。固件侧新增 <code>zh.c/h</code> 读取缓存、<code>flash.c</code> 字库区白名单与 <code>port.c</code> 写入命令 <code>'z'</code>；信道/区/联系人等名称解码放行 GB2312 双字节，中文信道名可直接显示。</li>
      <li><b>PR #262 P25 集群（Phase 2）</b>：每信道 Trunk 设置、集群接收、加密通话静音；取消下方 P25 勾选即刷无集群轻量版。</li>
      <li><b>PR #263 FM 静噪卡住修复</b>：7 个提交全量，按信道自身空噪为基准重学静噪门限，修复 FM 静噪等级卡住。</li>
      <li><b>P1/P2 静噪等级可调</b>：信道自带静噪时 P1/P2 直接调整该信道等级，不再提示信道自带静噪而无法修改。</li>
      <li><b>Apps 宫格改版</b>：图标缩至 44×44、20 px 小图标；中文应用名升 16 px 并居中对齐。</li>
      <li><b>混排字号统一</b>：含中文的菜单与信道名里，英文/数字自动缩到中文字高（字库 16 px 已到闪存容量上限，无法再大），中英文混排一行一个尺寸、不再一大一小。</li>
      <li><b>长按 * 直达信道编辑</b>：信道模式下长按 <code>*</code> 直接进入当前信道的 EDIT 界面（VFO 模式长按 <code>*</code> 仍为监听；短按 <code>*</code> 仍为 A/B 切换）。</li>
      <li><b>APRS 听到的电台关机保留</b>：闪存新增 64 条环形日志（两扇区轮换写入，新站进、最旧出，关机保留，开机自动回灌最新 16 条到列表）。列表内存上限仍 16 条（RAM 有限），闪存里始终保留最近 64 条。恢复的记录含呼号/经纬度/符号/时间等，湿度风速等气象细节需重新收到后才完整。</li>
      <li><b>SSTV 最后一张图片关机保留</b>：收完的整图逐行存入数据闪存空闲区（字体区之后，220×176 RGB565），关机重开后进入 SSTV 应用即显示最后一张；存储扇区在接收过程中逐个回收，个别行可能有细小噪带。</li>
      <li><b>1.8.1 汉化 · 快捷键全面可设</b>：SK1/SK2/P1/P2 短按与长按、<code>*</code> 均可在 设置 → 按键 选择功能（监听、VFO/信道、AB 切换、双守、上/下一区域、发射功率、锁键、短信、收音机、GPS 开关、APRS 开关、模式切换、发射 APRS 信标、天气、扫描、信道编辑等 25 项）。P1/P2 长按不再固定为静噪快调；<code>*</code> 短按默认 AB 切换、<code>#</code> 短按默认扫描（均为出厂默认值，可在设置改）。<code>#</code> 长按固定为「快捷指令」九宫格：VFO/信道、双守、发射功率、FM 收音机、GPS 开关、APRS 开关、发射 APRS 信标、信道编辑、AB 信道切换（1-9 直选、0 翻页、方向键/P1/P2 移动，OK 执行），不可再单独指定。<code>*</code> 长按监听/信道编辑偶发随机的问题一并修复（按键抖动容错）。</li>
      <li><b>1.8.1 汉化 · 菜单重构</b>：天气、中继、CB、GPS 定位、时钟、信号、猎频、频谱、扫描、卫星合并进新的「工具」九宫格（两页，原工具列表改名「其他功能」并在其中）；FM 收音机回到主宫格；联络在数字 DV 列表第一位；「信息」从宫格移到底栏第二个图标（原聊天气泡取消）；编辑信道新增「双守 开/关」行（名称上方）；进入菜单的大标题与每个菜单底部的按键说明已全部汉化（P25/APRS/SSTV/SSDV/WIRES-X 等协议名保留）；图像应用名显示 SSTV 不汉化；模式里 SSB/AM 保持英文；WaveX 内置区域默认隐藏，刷机后自动打开你自己添加的第一个区域。</li>
      <li><b>1.8.1 汉化 · 本次新增</b>：开机旋律 4 选 1（设置 → 显示与声音 → 开机旋律，0 保持原乐句）；结束音新增「旋律 2」「旋律 3」两种可选旋律；结束音新增「结束音发 APRS」开关，发射结束时按 APRS 设置内容发出一次 APRS 状态；「联络」更名「当前数字模式设置」（内容随当前数字模式变化）；首页 FM 接收时显示 <code>FM RADIO + 当前频率</code>；快捷键设置为默认值时直接显示该键的实际默认功能名而非「默认」；设置 → 显示与声音新增「主页图标」（逐项开关主宫格 9 个图标）与「底部菜单」（自定义底栏 4 个常驻图标）；寻呼图标从主宫格移除；CPS 补全菜单子项与说明汉化。</li>
    </ul>
    <p class="small" style="margin:10px 0 0">另：本页刷机时始终随附写入<b>宝锋 DM32 NRFB 050 数字语音声码器</b>（95,736 B，属刷机页附加数据，非固件代码补丁；英文原版同样写入）。</p>
  </div>

  <div class="card" id="backup">
    <h2>备份（建议刷机前完成）</h2>
    <p class="small">刷机会覆盖对讲机现有固件。若尚未保存校准数据与信道，请在<b>对讲机仍运行原厂固件</b>时，用 Chrome / Edge 打开官网备份页按提示备份，再回来刷机。DM-32 的引导区不会被改写，随时可通过官网恢复原厂固件。</p>
    <p class="row" style="margin:10px 0 0">
      <a class="lnk" href="https://wavexradio.com/dm32/backup" target="_blank" rel="noopener">打开官网备份页 ↗</a>
      <a class="small" href="https://wavexradio.com/dm32/" target="_blank" rel="noopener">WaveX 官网 ↗</a>
    </p>
  </div>

  <div class="card" id="cfg">
    <h2>刷机内容</h2>
    <div class="grp">
      <div class="gh">固件语言</div>
      <label class="opt"><input type="radio" name="lang" value="zh" checked> <span>中文版（外置字库）<small>官方 v1.8 + #311 多语言框架（默认简体中文，设置 → 语言 可切英文）＋ GB2312 全字外置字库（16 px 全字）＋ PR262/263 ＋ P1/P2 静噪 ＋ Apps 宫格改版；刷完在本页下方继续上传字库</small></span></label>
      <label class="opt"><input type="radio" name="lang" value="en"> <span>英文原版<small>官方 v1.8 原始固件（不含汉化、不含 P25 集群与静噪修复）</small></span></label>
    </div>
    <div class="grp">
      <div class="gh">功能模块<small id="modHint"></small></div>
      <label class="opt"><input type="checkbox" id="modP25" checked> <span>P25 集群接收（Phase 2）<small>仅中文版：取消勾选则刷不含集群代码的轻量固件（约小 11 KB）</small></span></label>
      <div class="cols">
        <label><input type="checkbox" class="apm" data-bits="0" checked> 数字 DV（P25/DMR 入口）</label>
        <label><input type="checkbox" class="apm" data-bits="1" checked> 区域</label>
        <label><input type="checkbox" class="apm" data-bits="2" checked> 信道</label>
        <label><input type="checkbox" class="apm" data-bits="3" checked> 最近</label>
        <label><input type="checkbox" class="apm" data-bits="4" checked> APRS</label>
        <label><input type="checkbox" class="apm" data-bits="5" checked> 游戏</label>
        <label><input type="checkbox" class="apm" data-bits="6" checked> FM 收音机</label>
        <label><input type="checkbox" class="apm" data-bits="7" checked> 图像 SSTV/SSDV</label>
        <label><input type="checkbox" class="apm" data-bits="8" checked> 工具菜单</label>
        <p class="small" style="margin:6px 0 0">寻呼图标已从主宫格移除；CB 与 GPS 定位在「工具」宫格内（工具宫格图标不参与隐藏掩码）。</p>
      </div>
      <p class="small">取消勾选的应用不会显示在 Apps 宫格（WaveX 官方的应用掩码，代码仍在固件内；已设置为按键直达的仍可打开）。1.8.1 汉化版的 Apps 宫格共 9 项：数字 DV、区域、信道、最近、APRS、游戏、FM 收音机、图像 SSTV/SSDV、工具；天气/中继/CB/GPS 定位/时钟/信号/猎频/频谱/扫描/卫星在「工具」九宫格（两页），「其他功能」列表也在其中；寻呼已从宫格移除；联络在数字 DV 列表内且改名「当前数字模式设置」；信息在底栏第二个图标；底栏 4 个常驻图标可在 设置 → 显示与声音 → 底部菜单 修改（主页图标开关在同组「主页图标」里）。</p>
    </div>
    <div class="grp">
      <div class="gh">数字语音声码器（自动写入，无需选择）</div>
      <p class="small">内置 <b>宝锋 DM32 NRFB 050</b> 声码器（重定位为 DM32 NRF 049 布局）：代码 SHA-256 <code>cd0820a1…</code> · 表 <code>10684c33…</code> · 95,736 字节，随固件一并写入 <code>0x030E8000</code>，刷完数字语音直接可用，无需另找原厂固件。</p>
    </div>
  </div>

  <div class="card" id="step1">
    <h2>第一步：刷固件</h2>
    <ol>
      <li>未备份的先按上方「备份」卡完成备份。</li>
      <li>在上方「刷机内容」选好<b>固件语言</b>与<b>功能模块</b>。</li>
      <li>关闭对讲机，插上写频线，退出 CHIRP 与宝峰写频软件。</li>
      <li>点下方 <b>开始刷机</b>，在弹窗中选择写频线串口；然后<b>正常开机</b>（不按任何按键），保持本页面在前台，约 1–2 分钟，期间不要拔线或关机。</li>
    </ol>
    <p class="small">刷完自动重启；若屏幕未亮，取下电池再装回。中文版刷完后，在<b>下方第二步继续上传中文字库</b>。</p>
    <div class="row"><button id="btnGo">开始刷机</button></div>
    <div class="bar"><div id="fill"></div></div>
    <p class="status" id="st" role="status"></p>
  </div>

  <div class="card" id="fontcard">
    <h2>第二步：上传中文字库（仅中文版需要）</h2>
    <p class="small" style="margin-top:-6px"><b>字库只需刷一次</b>：它写在独立的数据闪存区，之后重刷固件不会擦掉，不用每次都传。仅当换了新版字库（如本次 16 px 版）才需要重传一次。</p>
    <ol>
      <li>完成第一步刷机并重启后，在对讲机菜单 <code>设置（SETTINGS）→ 扫描与更多（Scan &amp; more）→ 线缆（Cable）</code> 选项卡中，把端口选为 <code>PC link</code>（电脑连接）。</li>
      <li>保持写频线连接，点下方 <b>连接收音机</b>，再点 <b>开始上传中文字库</b>，约 1 分钟（屏幕会显示写入进度）。</li>
    </ol>
    <div class="row">
      <button id="btnFConn" class="alt">连接收音机</button>
      <button id="btnFGo" disabled>开始上传中文字库</button>
    </div>
    <div class="bar"><div id="fFill"></div></div>
    <p class="status" id="fSt" role="status">等待连接收音机</p>
    <p class="small">字库包已内嵌在本页：__FONT_LEN__ 字节（__FONT_SECS__ 扇区，GB2312 全 7,445 字 16 px），SHA-256 <code>__FONT_SHA__</code>；写入数据闪存 <code>0x748000</code>，不碰信道、DMR ID 与设置，上传完自动生效、无需重启。<b>未上传字库时界面保持英文</b>，不会乱码；可随时回来补传。</p>
  </div>

  <div class="card" id="cpscard">
    <h2>第三步：写频与参数管理（CPS 中文版，已内嵌）</h2>
    <p class="small">完整简体中文版 WaveX CPS 已内嵌在本网页，无需另下载文件。可读写信道/区域/记忆频道、身份、中继、卫星、设置、开机画面、DMR ID 与备份；需 <b>Chrome / Edge</b>，写频时先把电台 <code>设置（SETTINGS）→ 扫描与更多（Scan &amp; more）→ 线缆（Cable）</code> 选项卡选为 <code>PC link</code>。点击跳转，CPS 页面右下角可返回刷机页。</p>
    <div class="row"><button id="btnCps" class="alt">打开中文 CPS ↗</button></div>
  </div>

  <div style="display:none">
    <input type="radio" name="what" value="wavex" checked>
    <input type="radio" name="how" value="nokeys" checked>
    <input type="file" id="stock" accept=".bin,.zip"><span id="stStock"></span>
    <input type="file" id="file" accept=".bin"><p id="stFile"></p>
    <input type="checkbox" id="agree" checked><input type="checkbox" id="betaOk" checked>
    <button id="btnSim"></button>
''' + pc_block + '''  </div>

  <div class="card">
    <h2>刷机日志</h2>
    <div class="row"><button id="btnLog" class="alt">保存日志</button></div>
    <pre id="log"></pre>
  </div>
</main>
<footer style="text-align:center;font-size:11px;opacity:.35;margin:14px 0 22px">汉化工具 WorkBuddy · BI4BYF</footer>'''
new_main = (new_main.replace('__FONT_LEN__', format(font_len, ','))
                     .replace('__FONT_SECS__', str(font_secs))
                     .replace('__FONT_SHA__', font_sha))
i0 = s.index('<main>')
i1 = s.index('</main>') + len('</main>')
s = s[:i0] + new_main + s[i1:]

# ---------- 4) CSS / lang / title ----------
rep('  #unsupported { display:none; color:var(--red); font-weight:600; }\n',
    '  #unsupported { display:none; color:var(--red); font-weight:600; }\n'
    '  a { color:var(--cyan); } a:hover { color:#7fd4ff; }\n'
    '  a.lnk { display:inline-block; background:var(--group); color:var(--text); text-decoration:none; font-weight:600; border-radius:12px; padding:11px 18px; }\n'
    '  a.lnk:hover { background:#3a3a3c; }\n'
    '  .grp { margin:14px 0 0; }\n'
    '  .grp .gh { font-weight:700; margin-bottom:4px; }\n'
    '  .grp .gh small { font-weight:400; color:var(--dim); margin-left:6px; }\n'
    '  label.opt { display:flex; gap:8px; align-items:flex-start; margin:6px 0; cursor:pointer; }\n'
    '  label.opt input { flex:none; margin-top:4px; accent-color:var(--cyan); }\n'
    '  label.opt small { display:block; color:var(--dim); }\n'
    '  .cols { display:grid; grid-template-columns:repeat(auto-fill,minmax(190px,1fr)); gap:4px 12px; margin:6px 0 4px; }\n'
    '  .cols label { display:flex; gap:6px; align-items:center; cursor:pointer; }\n'
    '  .cols input { accent-color:var(--cyan); }\n'
    '  code { background:var(--group); border-radius:5px; padding:1px 5px; font-size:13px; }\n'
    '  .cfgtabs { display:flex; flex-wrap:wrap; gap:6px; margin:12px 0 8px; }\n'
    '  .cfgtabs button { padding:6px 12px; font:600 12px system-ui,sans-serif; border-radius:9px; border:1px solid var(--group); background:var(--group); color:var(--text); cursor:pointer; }\n'
    '  .cfgtabs button.on { background:var(--cyan); color:#06121a; border-color:var(--cyan); }\n'
    '  .cfgrows { display:grid; grid-template-columns:repeat(auto-fill,minmax(320px,1fr)); gap:6px 14px; }\n'
    '  .cfgr { display:grid; grid-template-columns:1fr auto; gap:4px 8px; align-items:center; padding:6px 8px; border-radius:8px; background:var(--group); }\n'
    '  .cfgr.changed { outline:1px solid var(--cyan); }\n'
    '  .cfgr .n { font-weight:600; font-size:13px; }\n'
    '  .cfgr .n small { display:block; font-weight:400; color:var(--dim); font-size:11px; }\n'
    '  .cfgr .b { font-size:10px; color:var(--cyan); margin-left:5px; }\n'
    '  .cfgr select, .cfgextras select, #cfgSearch { background:#111820; color:var(--text); border:1px solid #3a4652; border-radius:7px; padding:5px 7px; font:13px system-ui,sans-serif; max-width:210px; }\n'
    '  .cfgr.off { opacity:.45; }\n'
    '  .cfgextras { margin-top:12px; padding-top:10px; border-top:1px solid var(--group); }\n'
    '  .cfge { display:flex; flex-wrap:wrap; gap:6px 12px; align-items:center; margin:6px 0; }\n'
    '  .cfge .n { font-weight:600; min-width:80px; }\n'
    '  .cfgchk { display:inline-flex; align-items:center; gap:4px; padding:4px 8px; border-radius:7px; background:var(--group); font-size:12px; cursor:pointer; }\n'
    '  .cfgchk input { accent-color:var(--cyan); }\n')
rep('<html lang="en">', '<html lang="zh-CN">')
rep('<title>WaveX DM-32 Installer</title>', '<title>WaveX DM-32 1.8 中文版：默认设置配置 + 刷机（含字库与 CPS）</title>')

# ---------- 5) JS: options helpers, image pick, mask patch ----------
rep('  if (what === "wavex") { img = Uint8Array.from(atob(WAVEX.b64), c => c.charCodeAt(0)); name = "wavex-dm32-" + WAVEX.version + ".bin";\n'
    '    if (await sha256(img) !== WAVEX.sha256) { status("This copy of the page is damaged. Download it again.", "bad"); return; }\n',
    '  if (what === "wavex") { const sel = pickImage(); img = Uint8Array.from(atob(sel.M.b64), c => c.charCodeAt(0)); name = sel.name;\n'
    '    if (await sha256(img) !== sel.M.sha256) { status("本页文件损坏，请重新下载。", "bad"); return; }\n'
    '    if (sel.hide) { const o = findWXAPPS(img); if (o < 0) { status("固件缺少 WXAPPS 模块掩码，无法应用模块选择。", "bad"); return; }\n'
    '      const v = ((img[o+8] | img[o+9] << 8 | img[o+10] << 16 | img[o+11] << 24) | sel.hide) >>> 0;\n'
    '      img[o+8] = v & 255; img[o+9] = (v >>> 8) & 255; img[o+10] = (v >>> 16) & 255; img[o+11] = (v >>> 24) & 255;\n'
    '      log("已应用模块选择：应用掩码 0x" + ("00000000" + sel.hide.toString(16)).slice(-8)); }\n')

helpers = '''const HOW = () => "nokeys";
// ---- 模块化选择：语言 / P25 集群 / 应用掩码 (WXAPPS: 镜像内 "WXAPPS" 后 4 字节小端位图, bit i 隐藏 apps[i]) ----
function apmBits() { let m = 0; for (const c of document.querySelectorAll("input.apm")) if (!c.checked) for (const b of c.getAttribute("data-bits").split(",")) m = (m | 1 << +b) >>> 0; return m >>> 0; }
function findWXAPPS(b) { for (let i = 0; i + 12 <= b.length; i++) if (b[i] === 87 && b[i+1] === 88 && b[i+2] === 65 && b[i+3] === 80 && b[i+4] === 80 && b[i+5] === 83) return i; return -1; }
function pickImage() {
  const lang = (document.querySelector("input[name=lang]:checked") || { value: "zh" }).value;
  if (lang === "en") return { M: WAVEX_EN, name: "wavex-dm32-1.8-official-en.bin", hide: apmBits() };
  const p25 = $("modP25").checked;
  return { M: p25 ? WAVEX : WAVEX_NOP25, name: p25 ? "wavex-dm32-1.8-zh.bin" : "wavex-dm32-1.8-zh-nop25.bin", hide: apmBits() };
}'''
rep('const HOW = () => (document.querySelector("input[name=how]:checked") || { value: "keys" }).value;', helpers)

rep('function goGate() { $("btnGo").disabled = !$("agree").checked || !$("betaOk").checked || !("serial" in navigator); }\n'
    '$("agree").onchange = goGate; $("betaOk").onchange = goGate;',
    'function goGate() { $("btnGo").disabled = !("serial" in navigator); }\n'
    'function syncOpts() { const en = (document.querySelector("input[name=lang]:checked") || { value: "zh" }).value === "en";\n'
    '  const p = $("modP25"); p.disabled = en; p.parentElement.style.opacity = en ? ".45" : "1";\n'
    '  $("fontcard").style.display = en ? "none" : "block";\n'
    '  $("modHint").textContent = en ? "（英文原版 = 官方原始固件：无 P25 集群、无静噪修复；应用模块勾选仍生效）" : "（勾选 = 保留；取消的应用从 Apps 宫格隐藏）"; }\n'
    'for (const el of document.querySelectorAll("input[name=lang]")) el.onchange = syncOpts;\n'
    'for (const el of document.querySelectorAll("input.apm,#modP25")) el.onchange = syncOpts;\n'
    'syncOpts();')

# ---------- 6) visible strings to Chinese (same wording as the simple page) ----------
rep('"Looking for the radio in update mode…"', '"正在等待对讲机响应…"')
rep('"Erasing the old firmware (up to 15 seconds)…", "ask"', '"正在擦除旧固件（最多 15 秒）…", "ask"')
rep('"Installing… don\'t unplug the cable.", "ask"', '"正在写入固件…请勿拔线。", "ask"')
rep('"Now switch the radio on, normally, no keys (if it\'s on, switch it off and on again).", "ask"',
    '"请正常开机（不按任何按键）；若已开机，请先关机再开机。", "ask"')
rep('"The radio answered. Loading the installer into it..."',
    '"对讲机已响应，正在载入刷机程序…"')
rep('"Checking it\'s a DM-32..."', '"正在确认机型为 DM-32…"')
rep('"Writing the firmware. Don\'t switch the radio off."', '"正在写入固件，请勿关机。"')
rep('"Pick a firmware file first.", "bad"', '"请先选择固件文件。", "bad"')
rep('log("with the voice codec from your Baofeng file (" + codecSlot.length + " bytes at 0x030E8000)");',
    'log("已随附数字语音声码器（" + codecSlot.length + " 字节，写入 0x030E8000）");')
rep('log("port open, installing " + name + " (" + img.length + " bytes) without the keys, through the radio\'s boot ROM");',
    'log("串口已打开，正在免按键刷入 " + name + "（" + img.length + " 字节）");')
rep('log((sim ? "practice loader" : "port open") + ", installing " + name + " (" + img.length + " bytes)");',
    'log("串口已打开，正在刷入 " + name + "（" + img.length + " 字节）");')
rep('status(sim ? "Practice run finished: with your radio it now restarts into " + (what === "wavex" ? "WaveX." : "the new firmware.")\n'
    '               : "Installed. The radio restarts by itself" + (what === "wavex" ? " into WaveX. If the screen stays dark, take the battery off and on." : "."), "ok");',
    'status("刷机完成，对讲机将自动重启。若屏幕未亮，取下电池再装回。", "ok");')
rep('const NKM = { "rom-none": "The radio didn\'t answer. Switch it off, click Connect and install, then switch it on normally (no keys) within a minute and a half.",\n'
    '  "rom-booted": "The radio started its own firmware without the installer. Switch it off, click Connect and install again, then switch it on.",\n'
    '  "rom-late": "The radio\'s boot ROM stopped waiting before the answer got through the cable. Try again, or use update mode (PTT + SK1). Nothing was written.",\n'
    '  "rom-deaf": "The radio greeted, but nothing the cable sends reached it. Use update mode (PTT + SK1). Nothing was written.",\n'
    '  "rom-garbled": "The radio greeted, but the cable read its bytes wrong. Unplug and replug the cable and try again, or use update mode (PTT + SK1). Nothing was written.",\n'
    '  "rom-block": "The radio didn\'t take the installer through the cable. Try again, or use update mode (PTT + SK1). Nothing was written.",\n'
    '  "not-dm32": "This radio\'s bootloader doesn\'t say it\'s a DM-32 (BFUV32-V2), so nothing was written: it restarts into its own firmware. Is it the right radio for this page?" };',
    'const NKM = { "rom-none": "对讲机未响应：请关机，点开始刷机并在 90 秒内正常开机（不按按键）。",\n'
    '  "rom-booted": "对讲机直接启动了原固件：请关机后重新点开始刷机，再正常开机。",\n'
    '  "rom-late": "对讲机等待超时。请重来一次；未写入任何数据。",\n'
    '  "rom-deaf": "对讲机有应答但收不到数据。请检查写频线后重试；未写入任何数据。",\n'
    '  "rom-garbled": "串口数据异常。请拔插写频线后重试；未写入任何数据。",\n'
    '  "rom-block": "刷机程序未能载入。请重试；未写入任何数据。",\n'
    '  "not-dm32": "该设备不是 DM-32（BFUV32-V2），未写入任何数据，请确认机型。" };')
rep('status(NKM[e.code] || "The install without keys stopped: " + m + ". Switch the radio off, then install again (either way works: the radio\'s bootloader wasn\'t touched).", "bad");',
    'status(NKM[e.code] || ("刷机中断：" + m + "。请关机后重试，引导区未被修改。"), "bad");')
rep('const M = { NO_LOADER: "The radio didn\'t answer. Each try needs a fresh start in update mode: turn the radio off, then hold PTT + SK1 while turning it on until the green light shows, and try again. On Linux, keep holding both until after you press Connect and install. Or pick No keys (beta) in step 2.",\n'
    '      NOT_DM32: "That radio\'s update mode isn\'t a DM-32\'s. Nothing was written.", LOADER_ODD: "The radio\'s update mode answered unexpectedly. Nothing was written. Save the log (it says what happened).",\n'
    '      ERASE_FAILED: "The radio didn\'t confirm the erase. Put it in update mode again and install again.", WRITE_FAILED: "A block didn\'t go through. Put the radio in update mode again and install again: nothing is lost." };',
    'const M = { NO_LOADER: "对讲机未响应。请关机后重新点开始刷机，再正常开机重试。",\n'
    '      NOT_DM32: "该设备不是 DM-32，未写入任何数据。", LOADER_ODD: "对讲机应答异常，未写入任何数据。请保存日志。",\n'
    '      ERASE_FAILED: "擦除未确认，请重新刷机。", WRITE_FAILED: "写入中断，请重新刷机；引导区未受损。" };')
rep('status(M[m] || (e && e.name === "NotFoundError" ? "No port picked." : e && (e.name === "NetworkError" || e.name === "InvalidStateError") && !link ? openHelp(e) : "Something went wrong: " + m), "bad");',
    'status(M[m] || (e && e.name === "NotFoundError" ? "未选择串口。" : e && (e.name === "NetworkError" || e.name === "InvalidStateError") && !link ? openHelp(e) : ("刷机出错：" + m)), "bad");')
rep('const x = new Error("No port picked.");', 'const x = new Error("未选择串口。");')
rep('if (n === "NetworkError") return "Windows wouldn\'t open that port: another program has it open. Quit RGB lighting software (SignalRGB holds serial ports for itself), CHIRP, the Baofeng software and 3D printer software such as Cura, and close other WaveX pages that are connected. Then unplug the cable from the computer, plug it back in and press Connect again. If the list showed more than one port, try the other one. On Linux: add yourself to the dialout group and stop ModemManager.";',
    'if (n === "NetworkError") return "串口被占用：请退出 CHIRP、宝峰写频软件、灯控/3D 打印软件及其他已连接的刷机页，拔插写频线后重试；若列表有多个串口，换一个试试。";')
rep('if (n === "InvalidStateError") return "That port is already open in this page: reload the page and try again.";',
    'if (n === "InvalidStateError") return "该串口已被本页占用，请刷新页面后重试。";')

# ---------- 7) embedded external Chinese font pack + 'z' uploader ----------
font_js = r'''
// ---- 外置中文字库上传（固件 port.c 'z' 命令，数据闪存 0x748000）----
const FONTPACK = Uint8Array.from(atob("__FONT_B64__"), c => c.charCodeAt(0));
const fU32 = (b, o) => (b[o] | b[o+1]<<8 | b[o+2]<<16 | b[o+3]<<24) >>> 0;
function fCrc32(bytes, from, to) {
  let c, crc = 0xFFFFFFFF;
  for (let i = from; i < to; i++) {
    c = (crc ^ bytes[i]) & 0xFF;
    for (let k = 0; k < 8; k++) c = (c & 1) ? (0xEDB88320 ^ (c >>> 1)) : (c >>> 1);
    crc = (crc >>> 8) ^ c;
  }
  return (crc ^ 0xFFFFFFFF) >>> 0;
}
const fTotal = fU32(FONTPACK, 28), fCrcHdr = fU32(FONTPACK, 32);
const fSecs = Math.ceil(fTotal / 4096);
const fSetSt = (s, cls) => { const e = $("fSt"); e.textContent = s; e.className = "status " + (cls || ""); };
let fPort = null, fWriter = null, fReader = null, fRx = [], fWaiter = null, fReading = false;

function fFeed(chunk) {
  for (const b of chunk) fRx.push(b);
  while (fRx.length >= 6 && !(fRx[0] === 0xAB && fRx[1] === 0xCD)) fRx.shift();
  if (fRx.length >= 5) {
    const n = fRx[3] | fRx[4] << 8;
    if (fRx.length >= 6 + n) {
      const frame = fRx.splice(0, 6 + n);
      let s = 0; for (let i = 2; i < 5 + n; i++) s += frame[i];
      if ((s & 0xFF) !== frame[5 + n]) { log("字库应答校验错，丢弃"); return; }
      const cmd = frame[2], payload = frame.slice(5, 5 + n);
      if (fWaiter) { const w = fWaiter; fWaiter = null; w({ cmd, payload }); }
    }
  }
}
async function fReadLoop() {
  fReading = true;
  while (fReading && fReader) {
    try { const { value, done } = await fReader.read(); if (done) break; if (value) fFeed(value); }
    catch (e) { break; }
  }
  fReading = false;
}
function fSendFrame(cmd, payload) {
  const n = payload.length, f = new Uint8Array(6 + n);
  f[0] = 0xAB; f[1] = 0xCD; f[2] = cmd; f[3] = n & 0xFF; f[4] = n >> 8;
  let s = cmd + f[3] + f[4];
  for (let i = 0; i < n; i++) { f[5 + i] = payload[i]; s += payload[i]; }
  f[5 + n] = s & 0xFF;
  return fWriter.write(f);
}
function fWaitReply(cmd, ms) {
  return new Promise((res, rej) => {
    const t = setTimeout(() => { fWaiter = null; rej(new Error("timeout")); }, ms);
    fWaiter = r => { clearTimeout(t); if (r.cmd !== (cmd | 0x80)) rej(new Error("bad cmd " + r.cmd)); else res(r.payload); };
  });
}
async function fSector(s) {
  for (let part = 0; part < 4; part++) {
    const p = new Uint8Array(3 + 1024);
    p[0] = s & 0xFF; p[1] = (s >> 8) & 0xFF; p[2] = part;
    const off = s * 4096 + part * 1024;
    for (let i = 0; i < 1024; i++) p[3 + i] = FONTPACK[off + i];
    let ok = false;
    for (let tryN = 0; tryN < 3 && !ok; tryN++) {
      try {
        const rp = fWaitReply(0x7A, 600);
        await fSendFrame(0x7A, p);
        const ans = await rp;
        ok = ans[0] === 1;
      } catch (e) { if (tryN === 2) throw new Error("扇区 " + s + " 第 " + (part + 1) + " 块无应答"); }
    }
    if (!ok) throw new Error("扇区 " + s + " 第 " + (part + 1) + " 块写入失败");
  }
}
async function fClose() {
  fReading = false;
  try { if (fReader) fReader.releaseLock(); } catch (e) {}
  try { if (fWriter) fWriter.releaseLock(); } catch (e) {}
  try { if (fPort) await fPort.close(); } catch (e) {}
  fPort = fWriter = fReader = null;
}
$("btnFConn").onclick = async () => {
  if (!("serial" in navigator)) { fSetSt("此浏览器不支持 WebSerial，请用 Chrome/Edge 104+ 打开", "bad"); return; }
  if (fPort && fWriter) { fSetSt("已连接，可以开始上传", "ok"); $("btnFGo").disabled = false; return; }
  try {
    fPort = await navigator.serial.requestPort();
    await fPort.open({ baudRate: 115200 });
    fWriter = fPort.writable.getWriter();
    fReader = fPort.readable.getReader();
    fRx = []; fWaiter = null; fReadLoop();
    fSetSt("已连接，可以开始上传", "ok");
    $("btnFGo").disabled = false;
    log("字库通道已打开串口 115200");
  } catch (e) { fPort = fWriter = fReader = null; fSetSt("打开串口失败：" + e.message, "bad"); }
};
$("btnFGo").onclick = async () => {
  $("btnFGo").disabled = true; $("btnFConn").disabled = true;
  $("fFill").style.width = "0";
  const t0 = Date.now();
  let done = 0; const N = fSecs * 4;
  try {
    fSetSt("上传中… 0%", "");
    // 数据扇区先写 (1..fSecs-1)，0 号头扇区最后写，避免半途掉线被当成有效字库
    for (let s = 1; s < fSecs; s++) {
      await fSector(s); done += 4;
      $("fFill").style.width = (done / N * 100).toFixed(1) + "%";
      fSetSt("上传中… " + (done / N * 100).toFixed(0) + "%", "");
    }
    await fSector(0); done = N; $("fFill").style.width = "100%";
    fSetSt("完成：中文字库已写入，屏幕应显示「中文字库已写入」（" + ((Date.now() - t0) / 1000).toFixed(0) + " 秒）", "ok");
    log("中文字库写入完成，共 " + fSecs + " 扇区");
  } catch (e) {
    fSetSt("失败：" + e.message, "bad");
    log("字库失败于 " + done + "/" + N + " 块：" + e.message);
  }
  await fClose();
  $("btnFConn").disabled = false;
};
if (FONTPACK[0] !== 0x57 || FONTPACK[1] !== 0x58 || FONTPACK[2] !== 0x47 || FONTPACK[3] !== 0x46)
  fSetSt("页面内嵌字库包损坏（魔数不对）", "bad");
else if ((fCrc32(FONTPACK, 64, fTotal) >>> 0) !== fCrcHdr)
  fSetSt("页面内嵌字库包校验失败（CRC32）", "bad");
else if (FONTPACK.length !== __FONT_LEN__)
  fSetSt("页面内嵌字库包长度不对", "bad");
'''.replace('__FONT_B64__', font_b64).replace('__FONT_LEN__', str(font_len))

cps_launch_js = r'''
// ---- 内嵌中文版 CPS：点击跳转（同页 document.write，保留 file:// 的 WebSerial 上下文）----
const CPS_B64 = "__CPS_B64__";
function openCps() {
  const bin = atob(CPS_B64), a = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) a[i] = bin.charCodeAt(i);
  document.open();
  document.write(new TextDecoder("utf-8").decode(a));
  document.close();
}
$("btnCps").onclick = openCps;
'''.replace('__CPS_B64__', cps_b64)

cfg_js = io.open(os.path.join(WORK, 'config_page_js.js'), encoding='utf-8').read().replace('__SETCAT__', catalog)
assert '</script' not in cfg_js.lower()
assert s.count('</script>') == 1
s = s.replace('</script>', cfg_js + '\n' + font_js + '\n' + cps_launch_js + '\n</script>')

assert s != orig
with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    f.write(s)
print('wrote', OUT, os.path.getsize(OUT), 'bytes')
print('variants: zh+p25', zh_len, zh_sha[:16], '| zh-nop25', zl_len, zl_sha[:16], '| en', en_len, en_sha[:16], '| codec', len(codec), '| font', font_len, font_sha[:16], font_secs, 'sectors')
print('cps:', cps_len, 'bytes', cps_sha[:16], 'base64', len(cps_b64))
