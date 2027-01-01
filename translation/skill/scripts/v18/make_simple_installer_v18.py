# -*- coding: utf-8 -*-
"""Build a minimal Chinese one-button flash page from the v1.8 full Chinese installer."""
import io, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'WaveX-DM32-1.8-中文版全量刷机页.html')
OUT = os.path.join(ROOT, 'WaveX-DM32-1.8-中文版简易刷机页.html')
s = io.open(SRC, encoding='utf-8').read()
orig = s

def rep(a, b, n=1):
    global s
    c = s.count(a)
    assert c == n, f'expected {n} occurrence(s), got {c}: {a[:80]!r}'
    s = s.replace(a, b)

# Keep the PC-link card in the DOM (hidden) so all existing JS bindings stay valid.
i_pc = s.index('<div class="card" id="pc">')
i_log = s.index('  <div class="card">\n    <h2>If something goes wrong</h2>')
pc_block = s[i_pc:i_log]

new_main = '''<main>
  <header><div class="logo">W</div><h1>WaveX DM-32 1.8 中文版刷机</h1></header>
  <p class="lede">单文件一键刷机 · 已内置固件与数字语音声码器 · 含 P25 集群与静噪修复</p>
  <div class="card" id="unsupported">当前浏览器不支持串口。请在电脑上使用 <b>Chrome</b> 或 <b>Edge</b> 打开本页。</div>

  <div class="card" id="backup">
    <h2>还没备份过？建议先备份</h2>
    <p class="small">刷机会覆盖对讲机现有固件。若尚未保存校准数据与信道，请在<b>对讲机仍运行原厂固件</b>时，用 Chrome / Edge 打开官网备份页按提示备份，再回来刷机。DM-32 的引导区不会被改写，随时可通过官网恢复原厂固件。</p>
    <p class="row" style="margin:10px 0 0">
      <a class="lnk" href="https://wavexradio.com/dm32/backup" target="_blank" rel="noopener">打开官网备份页 ↗</a>
      <a class="small" href="https://wavexradio.com/dm32/" target="_blank" rel="noopener">WaveX 官网 ↗</a>
    </p>
  </div>

  <div class="card">
    <h2>刷机步骤</h2>
    <ol>
      <li>关闭对讲机，插上写频线，退出 CHIRP 与宝峰写频软件。</li>
      <li>点下方 <b>开始刷机</b>，在弹窗中选择写频线串口；然后<b>正常开机</b>（不按任何按键），保持本页面在前台。</li>
      <li>保持电池电量充足，约 1–2 分钟，期间不要拔线或关机。</li>
    </ol>
    <p class="small">刷完自动重启进入中文版；若屏幕未亮，取下电池再装回。恢复原厂固件请前往 <a href="https://wavexradio.com/dm32/install" target="_blank" rel="noopener">官网安装页 ↗</a>。</p>
    <div class="row"><button id="btnGo">开始刷机</button></div>
    <div class="bar"><div id="fill"></div></div>
    <p class="status" id="st" role="status"></p>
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
</main>'''
i0 = s.index('<main>')
i1 = s.index('</main>') + len('</main>')
s = s[:i0] + new_main + s[i1:]

rep('  #unsupported { display:none; color:var(--red); font-weight:600; }\n',
    '  #unsupported { display:none; color:var(--red); font-weight:600; }\n'
    '  a { color:var(--cyan); } a:hover { color:#7fd4ff; }\n'
    '  a.lnk { display:inline-block; background:var(--group); color:var(--text); text-decoration:none; font-weight:600; border-radius:12px; padding:11px 18px; }\n'
    '  a.lnk:hover { background:#3a3a3c; }\n')
rep('<html lang="en">', '<html lang="zh-CN">')
rep('<title>[中文版 1.8 · 小字号 2bpp] WaveX DM-32 Installer</title>', '<title>WaveX DM-32 1.8 中文版刷机</title>')
rep(re.search(r'<div style="background:#0d47a1;.*?</div>\n', s, re.S).group(0), '')

# --- JS: default single option, no-keys, no confirmation gates ---
rep('const HOW = () => (document.querySelector("input[name=how]:checked") || { value: "keys" }).value;',
    'const HOW = () => "nokeys";')
rep('function goGate() { $("btnGo").disabled = !$("agree").checked || !$("betaOk").checked || !("serial" in navigator); }\n'
    '$("agree").onchange = goGate; $("betaOk").onchange = goGate;',
    'function goGate() { $("btnGo").disabled = !("serial" in navigator); }')

# --- Visible status / log messages to Chinese ---
rep('"Looking for the radio in update mode…"', '"正在等待对讲机响应…"')
rep('"Erasing the old firmware (up to 15 seconds)…", "ask"', '"正在擦除旧固件（最多 15 秒）…", "ask"')
rep('"Installing… don\'t unplug the cable.", "ask"', '"正在写入固件…请勿拔线。", "ask"')
rep('"Now switch the radio on, normally, no keys (if it\'s on, switch it off and on again).", "ask"',
    '"请正常开机（不按任何按键）；若已开机，请先关机再开机。", "ask"')
rep('"The radio answered. Loading the installer into it..."',
    '"对讲机已响应，正在载入刷机程序…"')
rep('"Checking it\'s a DM-32..."', '"正在确认机型为 DM-32…"')
rep('"Writing the firmware. Don\'t switch the radio off."', '"正在写入固件，请勿关机。"')
rep('"This copy of the page is damaged. Download it again.", "bad"', '"本页文件损坏，请重新下载。", "bad"')
rep('"Pick a firmware file first.", "bad"', '"请先选择固件文件。", "bad"')
rep('log("with the voice codec from your Baofeng file (" + codecSlot.length + " bytes at 0x030E8000)");',
    'log("已随附数字语音声码器（" + codecSlot.length + " 字节，写入 0x030E8000）");')
rep('log("port open, installing " + name + " (" + img.length + " bytes) without the keys, through the radio\'s boot ROM");',
    'log("串口已打开，正在免按键刷入 " + name + "（" + img.length + " 字节）");')
rep('log((sim ? "practice loader" : "port open") + ", installing " + name + " (" + img.length + " bytes)");',
    'log("串口已打开，正在刷入 " + name + "（" + img.length + " 字节）");')
rep('status(sim ? "Practice run finished: with your radio it now restarts into " + (what === "wavex" ? "WaveX." : "the new firmware.")\n'
    '               : "Installed. The radio restarts by itself" + (what === "wavex" ? " into WaveX. If the screen stays dark, take the battery off and on." : "."), "ok");',
    'status("刷机完成，对讲机将自动重启进入中文版。若屏幕未亮，取下电池再装回。", "ok");')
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

assert s != orig
io.open(OUT, 'w', encoding='utf-8', newline='\n').write(s)
print('wrote', OUT, os.path.getsize(OUT), 'bytes')
