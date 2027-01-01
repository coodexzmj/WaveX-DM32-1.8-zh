# -*- coding: utf-8 -*-
"""Bring the no-P25 build (v18n) to the external glyph pack: same zh.* / gfx.c / flash.* / port.c 'z'."""
import io, shutil, os

ROOT = r'C:/Users/Zhang minjun/WorkBuddy/2026-12-11-20-58-37/dm32-wavex-zh/'
A = ROOT + 'v18/src/src/'
B = ROOT + 'v18n/src/src/'

for f in ['zh.c', 'zh.h', 'zh_data.h', 'gfx.c', 'flash.h', 'flash.c']:
    shutil.copyfile(A + f, B + f)

# port.c: include zh.h + the 'z' command (same insertion as v18)
p = B + 'port.c'
s = io.open(p, encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in s else '\n'
if '#include "zh.h"' not in s:
    old = '#include "pcread.h"\n#include "contacts.h"\n'
    assert s.count(old.replace('\n', nl)) == 1
    s = s.replace(old.replace('\n', nl),
                  ('#include "pcread.h"\n#include "contacts.h"\n#include "zh.h"\n').replace('\n', nl))
if "case 'z':" not in s:
    old = "\tcase 'D': {\t\t\t\t\t// the DMR ID database: sector (2), part 0-3, 1024 bytes; sector 0 (the header) last\n"
    assert s.count(old.replace('\n', nl)) == 1
    new = (
        "\tcase 'z': {\t\t\t\t\t// 2027-01: the Chinese glyph pack: sector (2), part 0-3, 1024 bytes; sector 0 (the header) last\n"
        "\t\tif (n != 3 + 1024) break;\n"
        "\t\tuint32_t s = (uint32_t)(p[0] | p[1] << 8); int part = p[2];\n"
        "\t\tif (s >= (FLASH_FONT_END - FLASH_FONT) / 4096u || part > 3) break;\n"
        "\t\tmemcpy(sect + 1024 * part, p + 3, 1024);\n"
        "\t\ta[0] = 1;\n"
        "\t\tif (part == 3) { a[0] = (uint8_t)flash_save(FLASH_FONT + 4096u * s, sect, 4096); if (!s) zh_font_reset(); }\n"
        "\t\tif (part == 3) { if (s) ui_pc_note(\"writing Chinese font\", s, 0, 0); else ui_pc_note(\"Chinese font written\", 0, 0, 1); }\n"
        "\t\treply(cmd, a, 1);\n"
        "\t\treturn;\n"
        "\t}\n"
        "\tcase 'D': {\t\t\t\t\t// the DMR ID database: sector (2), part 0-3, 1024 bytes; sector 0 (the header) last\n"
    )
    s = s.replace(old.replace('\n', nl), new.replace('\n', nl), 1)
io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('v18n synced')
