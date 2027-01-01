# -*- coding: utf-8 -*-
import base64, hashlib, io, re, struct, sys

ROOT = r"C:/Users/Zhang minjun/WorkBuddy/2026-12-11-20-58-37/dm32-wavex-zh"
OFFICIAL = ROOT + "/work/wavex-dm32-1.8-installer.html"

s = io.open(OFFICIAL, encoding="utf-8").read()
m = re.search(r'const WAVEX = \{ version: "1\.8", b64: "([^"]+)", sha256: "([0-9a-f]+)" \}', s)
assert m, "WAVEX not found"
b64, sha = m.group(1), m.group(2)
raw = base64.b64decode(b64 + "=" * (-len(b64) % 4))
got = hashlib.sha256(raw).hexdigest()
print("official en bin:", len(raw), "sha", got[:16], "match" if got == sha else "SHA MISMATCH " + sha)
out = ROOT + "/work/wavex-dm32-1.8-official-en.bin"
open(out, "wb").write(raw)

bins = {
    "zh+p25": ROOT + "/v18/src/build/wavex-dm32.bin",
    "zh-nop25": ROOT + "/v18n/src/build/wavex-dm32.bin",
    "en-official": out,
}
for name, p in bins.items():
    b = open(p, "rb").read()
    off = b.find(b"WXAPPS")
    mask = struct.unpack_from("<I", b, off + 8)[0] if off >= 0 else None
    print(f"{name:12s} {len(b):>7} sha {hashlib.sha256(b).hexdigest()[:16]} WXAPPS@{off:#x} mask={mask if mask is None else hex(mask)}")
    if off >= 0:
        print("   bytes:", b[off:off+16].hex())
        # aligned to 4?
        print("   off%4 =", off % 4)
