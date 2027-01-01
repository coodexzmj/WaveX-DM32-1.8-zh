# -*- coding: utf-8 -*-
import io, os, shutil, subprocess

root = r'C:/Users/Zhang minjun/WorkBuddy/2026-12-11-20-58-37/dm32-wavex-zh'
nop = r'C:/Users/Zhang minjun/WorkBuddy/2026-12-11-20-58-37/work_pr311/base_nop25'
m = os.path.join(root, 'v18m', 'src')
same = ['src/gfx.c', 'src/gfx.h', 'src/fonts.h', 'src/zh.c', 'src/zh.h', 'src/zh_data.h',
        'src/port.c', 'src/ui/diagnostics.c', 'src/ui/launcher.c',
        'src/ui/language.c', 'src/ui/language.h', 'src/ui/settings_view.c', 'src/ui/clock.c',
        'src/ui/languages/en.inc', 'src/ui/languages/zh.inc']
for f in same:
    shutil.copyfile(os.path.join(m, f), os.path.join(nop, f))
print('copied', len(same))

dst = os.path.join(root, 'v18nm')
if os.path.exists(dst): shutil.rmtree(dst)
os.makedirs(dst)
shutil.copytree(nop, os.path.join(dst, 'src'), ignore=shutil.ignore_patterns('.git', 'build'))
shutil.copyfile(os.path.join(root, 'v18n', 'build.sh'), os.path.join(dst, 'build.sh'))
p = os.path.join(dst, 'build.sh')
s = io.open(p, encoding='utf-8', newline='').read()
if '-DZH_DEFAULT' not in s:
    s = s.replace('-Wall -Wextra', '-DZH_DEFAULT -Wall -Wextra', 1)
io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('prepared v18nm')
