# -*- coding: utf-8 -*-
"""Extend zh_pairs.tsv with v1.8-specific UI strings -> work/zh_pairs_v18.tsv."""
import io, os
HERE = os.path.dirname(os.path.abspath(__file__))
EXTRA = [
    ('  TX late ', '  发射延迟 '),
    ('  audio ', '  音频 '),
    ('# GOTO  9 del  Up Dn  Back', '# 定位  9 删除  ▲▼ 返回'),
    ('0  drop', '0  丢弃'),
    # PR262 (P25 trunking) / PR263 (FM squelch hold) UI strings
    ('LOCK  ', '锁定  '),
    ('NO LOCK', '未锁定'),
    ('On (control ch.)', '开(控制信道)'),
    ('PH 1  ', '阶段1 '),
    ('PH 2  ', '阶段2 '),
    ('Trunk', '集群'),
    ('WEAK  ', '弱信号'),
    # P25 channel-edit labels on the same page as the new Trunk row
    ('Hear', '监听'),
    ('Module', '模块'),
    ('Ref module', '反射模块'),
    ('Ref number', '反射号'),
    ('Repeater', '中继台'),
    ('Route', '路由'),
    ('Talk to', '呼叫'),
    ('To (UR)', '目标(UR)'),
    ('Voice', '语音'),
    ('0 QSY  # GOTO  9 del  Up Dn', '0 频移  # 定位  9 删除  ▲▼'),
    ('0-9: letters (tap)   Back: delete', '0-9:字母(短按)  Back:删除'),
    ('12 dB distortion', '12 dB 失真'),
    ('2 OK  turn', '2 OK  转向'),
    ('20 min', '20 分钟'),
    ('4 6  move', '4 6  移动'),
    ('4 6 move  2 turn  8 faster  0 drop', '4 6 移动  2 转向  8 加速  0 丢弃'),
    ('60 min', '60 分钟'),
    ('8  faster', '8  加速'),
    ('Any (F7F)', '任意 (F7F)'),
    ('Channel #', '信道号'),
    ('D-STAR TX dev ', 'D-STAR 发射频偏 '),
    ("DMR messages don't get saved", 'DMR 短信不保存'),
    ('Emergency signal: FM only\\nThe position still goes out', '紧急信号：仅 FM / 位置仍会发出'),
    ('Find a room', '查找房间'),
    ('Found ', '找到 '),
    ('Gust', '阵风'),
    ('LINES', '线路'),
    ('MY POSITION', '我的位置'),
    ('Morse needs an FM channel', '莫尔斯需要 FM 信道'),
    ('My position: needs a GPS fix', '我的位置：需要 GPS 定位'),
    ('NEXT', '下一'),
    ('Needs an FM channel', '需要 FM 信道'),
    ('OK msg  # GOTO  * group  9 del', 'OK 短信  # 定位  * 分组  9 删除'),
    ('OK msg  # GOTO  * out  9 del', 'OK 短信  # 定位  * 移出  9 删除'),
    ('OK msg 0 QSY # GOTO * grp 9 del', 'OK 短信 0 频移 # 定位 * 分组 9 删除'),
    ('OK msg 0 QSY # GOTO * ungrp 9 del', 'OK 短信 0 频移 # 定位 * 解组 9 删除'),
    ('OK: Go / *: MHz', 'OK: 进入 / *: MHz'),
    ('OK: search this node', 'OK: 搜索此节点'),
    ('Off the list', '不在列表中'),
    ('P1: all   P2: FCS   Up: find by name', 'P1:全部  P2:FCS  ▲:按名称查找'),
    ('POS ', '位置 '),
    ('PTT B is the extra SK hold', 'PTT B 为 SK 长按附加功能'),
    ('QRL?', 'QRL?（有人占用吗）'),
    ('QRT', 'QRT（停止发报）'),
    ('QRV', 'QRV（就绪）'),
    ('QRZ?', 'QRZ?（谁在呼叫）'),
    ('RDS ALARM\\nEmergency announcement', 'RDS 警报 / 紧急广播'),
    ('Rain', '降雨'),
    ('ROOM NAME', '房间名'),
    ('Side B is not set', 'B 侧未设置'),
    ('Steer: Up Dn P1 P2 or 2 4 6 8', '转向：▲▼ P1 P2 或 2 4 6 8'),
    ('THANKS', '谢谢'),
    ('Type a name to find', '输入名称查找'),
    ('URGENT', '紧急'),
    ('WIRES-X rooms fit in the waterfall', 'WIRES-X 房间显示在瀑布图内'),
    ('in a call', '通话中'),
    ('no match', '无匹配'),
]
pairs = []
for line in io.open(os.path.join(HERE, 'zh_pairs.tsv'), encoding='utf-8'):
    line = line.rstrip('\n')
    if '\t' in line:
        pairs.append(tuple(line.split('\t', 1)))
have = {p[0] for p in pairs}
added = 0
for en, zh in EXTRA:
    if en not in have:
        pairs.append((en, zh))
        have.add(en)
        added += 1
out = os.path.join(HERE, 'zh_pairs_v18.tsv')
with io.open(out, 'w', encoding='utf-8', newline='\n') as f:
    for en, zh in sorted(pairs, key=lambda p: p[0].encode()):
        if '\t' not in en and '\t' not in zh:
            f.write(en + '\t' + zh + '\n')
chars = sorted({c for _, zh in pairs for c in zh if ord(c) > 0x7F}, key=ord)
print('pairs', len(pairs), 'added', added, 'cjk glyphs', len(chars), '->', out)
