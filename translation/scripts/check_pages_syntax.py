# -*- coding: utf-8 -*-
import io, os, re, subprocess, tempfile

ROOT = r"C:/Users/Zhang minjun/WorkBuddy/2026-12-11-20-58-37/dm32-wavex-zh"
pages = [
    "WaveX-DM32-1.8-中文版模块刷机页.html",
    "WaveX-DM32-1.8-中文版简易刷机页.html",
    "WaveX-DM32-1.8-中文版全量刷机页.html",
    "WaveX-DM32-1.8-中文版刷机页.html",
]
for p in pages:
    s = io.open(os.path.join(ROOT, p), encoding="utf-8").read()
    scs = re.findall(r"<script[^>]*>(.*?)</script>", s, re.S)
    ok = True
    for i, sc in enumerate(scs):
        tmp = os.path.join(tempfile.gettempdir(), "chk.js")
        io.open(tmp, "w", encoding="utf-8").write(sc)
        r = subprocess.run(["node", "--check", tmp], capture_output=True, text=True)
        if r.returncode:
            ok = False
            print(p, "SCRIPT", i, "FAIL", r.stderr[:300])
    # codec embedded check
    has_codec = "PRECODEC" in s
    print("%-46s %9d scripts=%d node=%s codec=%s" % (p, os.path.getsize(os.path.join(ROOT, p)), len(scs), "OK" if ok else "FAIL", has_codec))
