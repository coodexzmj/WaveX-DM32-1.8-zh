# -*- coding: utf-8 -*-
import io, os, shutil, subprocess, sys

root = r'C:/Users/Zhang minjun/WorkBuddy/2026-12-11-20-58-37/dm32-wavex-zh'
PY = r'C:/Users/Zhang minjun/AppData/Local/Programs/Python/Python312/python.exe'

# sync source trees + built bins into canonical v18 / v18n paths
for new, old in [('v18m', 'v18'), ('v18nm', 'v18n')]:
    src_new = os.path.join(root, new, 'src')
    src_old = os.path.join(root, old, 'src')
    bin_src = os.path.join(src_new, 'build', 'wavex-dm32.bin')
    baofeng_src = os.path.join(src_new, 'build', 'wavex-dm32-zh-baofeng.bin')
    shutil.copyfile(os.path.join(root, new, 'build.sh'), os.path.join(root, old, 'build.sh'))
    for dirpath, dirs, files in os.walk(src_new):
        rel = os.path.relpath(dirpath, src_new)
        if rel == 'build' or rel.startswith('build' + os.sep):
            continue
        dst_dir = os.path.join(src_old, rel) if rel != '.' else src_old
        os.makedirs(dst_dir, exist_ok=True)
        for f in files:
            shutil.copyfile(os.path.join(dirpath, f), os.path.join(dst_dir, f))
    os.makedirs(os.path.join(src_old, 'build'), exist_ok=True)
    shutil.copyfile(bin_src, os.path.join(src_old, 'build', 'wavex-dm32.bin'))
    shutil.copyfile(baofeng_src, os.path.join(src_old, 'build', 'wavex-dm32-zh-baofeng.bin'))
    print('synced', new, '->', old)

# update module page copy: #311 key-based framework, default Chinese, switchable to English
p = os.path.join(root, 'work', 'make_module_installer_v18.py')
s = io.open(p, encoding='utf-8').read()
old = '中文版（外置字库）<small>官方 v1.8 + 汉化（GB2312 全字库放数据闪存，13 px 全字，16/11 px 译文用字）＋ PR263 静噪修复 ＋ P1/P2 静噪 ＋ Apps 宫格改版；刷完还需上传字库（见下）</small>'
new = '中文版（外置字库）<small>官方 v1.8 + #311 多语言框架（默认简体中文，设置 → 语言 可切英文）＋ GB2312 全字外置字库（13 px 全字，16/11 px 译文用字）＋ PR262/263 ＋ P1/P2 静噪 ＋ Apps 宫格改版；刷完还需上传字库（见下）</small>'
assert old in s
s = s.replace(old, new, 1)
io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('updated module page description')

for script in ['make_module_installer_v18.py', 'make_installer_v18.py', 'make_simple_installer_v18.py']:
    r = subprocess.run([PY, os.path.join(root, 'work', script)], cwd=root, capture_output=True, text=True)
    print(script, 'exit', r.returncode, (r.stdout + r.stderr)[-300:])
    if r.returncode: sys.exit(1)
