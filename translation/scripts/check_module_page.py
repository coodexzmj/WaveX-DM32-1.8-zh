# -*- coding: utf-8 -*-
"""Validate the generated modular installer page: JS syntax (node --check) + embedded image/mask simulation."""
import hashlib, io, os, re, subprocess, sys, tempfile

ROOT = r"C:/Users/Zhang minjun/WorkBuddy/2026-12-11-20-58-37/dm32-wavex-zh"
page = ROOT + "/WaveX-DM32-1.8-中文版模块刷机页.html"
s = io.open(page, encoding="utf-8").read()
scripts = re.findall(r"<script[^>]*>(.*?)</script>", s, re.S)
print("scripts:", len(scripts), "len:", [len(x) for x in scripts])
ok = True
for i, sc in enumerate(scripts):
    tmp = os.path.join(tempfile.gettempdir(), "wx_chk_%d.js" % i)
    io.open(tmp, "w", encoding="utf-8").write(sc)
    r = subprocess.run(["node", "--check", tmp], capture_output=True, text=True)
    print("script", i, "node --check:", "OK" if r.returncode == 0 else "FAIL\n" + r.stderr[:800])
    ok = ok and r.returncode == 0

js = scripts[0]
for name in ("WAVEX", "WAVEX_NOP25", "WAVEX_EN", "PRECODEC"):
    m = re.search(name + r"\s*=\s*\{[^}]*b64:\s*\"([^\"]+)\"[^}]*sha256:\s*\"([0-9a-f]+)\"", js) or \
        re.search("const " + name + r'\s*=\s*"([^"]+)"', js)
    print(name, "found" if m else "MISSING")
    if not m:
        ok = False

# simulate mask patch on each variant for a sample: hide GAMES(17) + CB(20) + SCOPE group(1,2,15,16)
def sim(b64, sha, hide):
    b = bytearray(__import__("base64").b64decode(b64 + "=" * (-len(b64) % 4)))
    assert hashlib.sha256(b).hexdigest() == sha
    off = bytes(b).find(b"WXAPPS")
    assert off >= 0, "no WXAPPS"
    import struct
    v = (struct.unpack_from("<I", b, off + 8)[0] | hide) & 0xFFFFFFFF
    b[off + 8:off + 12] = struct.pack("<I", v)
    return off, len(b)

zh_b = ROOT + "/v18m/src/build/wavex-dm32.bin"
ls_b = ROOT + "/v18nm/src/build/wavex-dm32.bin"
en_b = ROOT + "/work/wavex-dm32-1.8-official-en.bin"
import base64
for name, p in (("zh", zh_b), ("zh-nop25", ls_b), ("en", en_b)):
    raw = open(p, "rb").read()
    m = re.search(r"const " + ("WAVEX" if name == "zh" else "WAVEX_NOP25" if name == "zh-nop25" else "WAVEX_EN") +
                  r' = \{ version: "1\.8", b64: "([^"]+)", sha256: "([0-9a-f]+)" \};', js)
    assert m, name
    assert base64.b64decode(m.group(1) + "=" * (-len(m.group(1)) % 4)) == raw
    off, ln = sim(m.group(1), m.group(2), (1 << 17) | (1 << 20) | (1 << 1) | (1 << 2) | (1 << 15) | (1 << 16))
    print(name, "embedded ok, len", ln, "WXAPPS@", hex(off))

# codec embedded once and matches file
mc = re.search(r'const PRECODEC = "([^"]+)";', js)
assert mc
cd = base64.b64decode(mc.group(1) + "=" * (-len(mc.group(1)) % 4))
assert cd == open(ROOT + "/work/codec_050.slot.bin", "rb").read()
print("codec embedded ok", len(cd))
print("ALL OK" if ok else "FAILED")
sys.exit(0 if ok else 1)
