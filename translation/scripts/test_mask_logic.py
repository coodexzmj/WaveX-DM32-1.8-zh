# -*- coding: utf-8 -*-
import io, re, subprocess

s = io.open(r"C:/Users/Zhang minjun/WorkBuddy/2026-12-11-20-58-37/dm32-wavex-zh/WaveX-DM32-1.8-中文版模块刷机页.html", encoding="utf-8").read()
js = re.search(r"<script[^>]*>(.*?)</script>", s, re.S).group(1)
a = js.index("function apmBits()")
marker = "hide: apmBits() };\n}"
k = js.index(marker)
end = k + len(marker)
code = js[a:end]

harness = """
const boxes = [ {checked:true, bits:"17"}, {checked:false, bits:"21"}, {checked:false, bits:"1,2,15,16"} ];
const document = { querySelectorAll(sel){ if (sel === "input.apm") return boxes.map(b=>({checked:b.checked, getAttribute:()=>b.bits})); return []; },
  querySelector(sel){ if (sel.includes("lang")) return {value: globalThis.LANG || "zh"}; return null; } };
const $ = id => id === "modP25" ? { checked: globalThis.P25 !== false } : null;
const WAVEX = {b64:"zh",sha256:"s"}, WAVEX_NOP25 = {b64:"lite",sha256:"s"}, WAVEX_EN={b64:"en",sha256:"s"};
""" + code + """
console.log("mask", apmBits());
console.log("zh p25", JSON.stringify(pickImage()));
globalThis.P25=false; console.log("zh lite", pickImage().M.b64, pickImage().name);
globalThis.LANG="en"; console.log("en", pickImage().M.b64, pickImage().name, "hide", pickImage().hide);
const fs=require("fs"); const buf=fs.readFileSync("v18/src/build/wavex-dm32.bin");
const off=findWXAPPS(buf); console.log("findWXAPPS", off, buf[off]||buf.at(off));
"""
open(r"C:/Users/Zhang minjun/WorkBuddy/2026-12-11-20-58-37/dm32-wavex-zh/work/_test_mask.js", "w", encoding="utf-8").write(harness)
r = subprocess.run(["node", "work/_test_mask.js"], capture_output=True, text=True,
                   cwd=r"C:/Users/Zhang minjun/WorkBuddy/2026-12-11-20-58-37/dm32-wavex-zh")
print(r.stdout)
print(r.stderr[:600])
