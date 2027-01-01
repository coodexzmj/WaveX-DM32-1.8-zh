# -*- coding: utf-8 -*-
import io
for root in [r'C:/Users/Zhang minjun/WorkBuddy/2026-12-11-20-58-37/dm32-wavex-zh/v18m/src',
             r'C:/Users/Zhang minjun/WorkBuddy/2026-12-11-20-58-37/work_pr311/base']:
    p = root + '/src/ui/channel_views.c'
    s = io.open(p, encoding='utf-8', newline='').read()
    lines = [
        '\t"Timeslot", "Call", "RX list", "Squelch", "Power", "Scan",\n',
        '\t"My ID", "NAC", "TX NAC", "Hear", "RAN", "TX RAN", "Color code", "DG-ID TX", "DG-ID RX", "Room",\n',
        '\t"CAN", "Hear", "Talk to", "Reflector", "Module", "Route", "Repeater", "To (UR)", "Reflector", "Ref number", "Ref module", "Voice", TXT_TRUNK };\n',
    ]
    for l in lines:
        assert s.count(l) == 1, (root, l[:40])
        s = s.replace(l, '', 1)
    io.open(p, 'w', encoding='utf-8', newline='').write(s)
    print('cleaned', root)
