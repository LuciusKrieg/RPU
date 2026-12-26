"""Проверка цепей пуска USB5744. Вызывается из validate_fanout.py."""
import csv
from collections import defaultdict

import pcbnew as k

from validate_aon_reset import name, uid, USB
from validate_common_io import check
from validate_flyby import connected
from validate_root import get

CT = 'unconnected-(U54-CT-Pad4)'


def preserved_nets(old, now):
    """Единственное дополнение к таблице исходных цепей — отдельный NC на CT."""
    check(get(now, 'net') == get(old, 'net') + [['net', '614', CT]], 'Замена или добавление цепи')
    def footprints(pcb):
        return {get(t, 'uuid')[0][1]: get(t, 'property')[0][2] for t in get(pcb, 'footprint')}
    previous, current = footprints(old), footprints(now)
    check(previous.items() <= current.items() and
          sorted(current[i] for i in current.keys() - previous.keys()) == ['C336', 'U54'],
          'Изменение набора позиций вне U54/C336')


def hub_control(board, out, amd):
    pads, tracks = defaultdict(list), defaultdict(list)
    by_name = {}
    for p in board.GetPads():
        if p.GetNumber():
            pads[p.GetNetname()].append(p)
            by_name[name(p)] = p
    for t in board.GetTracks():
        tracks[t.GetNetname()].append(t)
    for r, value in {
        'U5': 'USB5744/2G', 'U54': 'TPS3808G33DBVR', 'R101': '12k 1%',
        'R105': '10k 1%', 'R106': '200k 1%', 'R107': '43k 1%', 'R108': '49.9k 1%',
        'R109': '10k', 'Y1': 'SiT8008BI-12-33E-25.000000', 'C301': '10uF 10V X7R',
        'C333': '100nF 10V X7R', 'C336': '100nF 10V X7R',
    }.items():
        fp = board.FindFootprintByReference(r)
        check(fp.GetValue() == value and not fp.IsDNP(), r)

    for n, contacts in {
        '+5V_USB_PROTECTED': 'U54.3 U54.6 C336.1 R107.1',
        '+3V3_USB': 'U54.5 R105.2 R109.1 Y1.1 Y1.4 C333.1 U5.24 U5.25 U5.55',
        'GND': 'R101.2 R106.2 R108.2 C301.2 Y1.2 C333.2 U54.2 C336.2 U5.52 U5.57',
        CT: 'U54.4',
    }.items():
        for contact in contacts.split():
            check(by_name[contact].GetNetname() == n, contact)
    # Рис. 11-3 DS00001855M и SiT8008B, стр. 10. Учитываем поворот на плате.
    def land(contact, x, y, w, h):
        pad = by_name[contact]
        size = pad.GetBoundingBox()
        check((pad.GetPosition().x, pad.GetPosition().y, size.GetWidth(), size.GetHeight()) ==
              (x*1000, y*1000, w*1000, h*1000), f'Геометрия {contact}')

    for j in range(14):
        a = j * 400
        land(f'U5.{1+j}', 173100-a, 94065, 200, 800)
        land(f'U5.{15+j}', 167065, 94900+a, 800, 200)
        land(f'U5.{29+j}', 167900+a, 100935, 200, 800)
        land(f'U5.{43+j}', 173935, 100100-a, 800, 200)
    land('U5.57', 170500, 97500, 4600, 4600)
    for i, function in enumerate(['OE', 'GND', 'OUT', 'Vdd'], 1):
        land(f'Y1.{i}', 178750 if i in (1, 4) else 176850, 90550 if i < 3 else 92050, 1100, 1000)
        check(by_name[f'Y1.{i}'].GetPinFunction() == function, function)
    for i, function in [(37, 'VBUS_DET'), (40, 'CFG_BC_EN'), (41, 'CFG_NON_REM'), (42, 'RESET_N'),
                        (53, 'XTALO'), (54, 'CLK_IN'), (56, 'RBIAS')]:
        check(function in by_name[f'U5.{i}'].GetPinFunction().split('/'), function)
    # DS00001855M, табл. 3-10, 3-12 и 3-13. Порты 1–3 встроены, BC отключён.
    for i in [32, 38, 39, 53]:
        n = by_name[f'U5.{i}'].GetNetname()
        check(n.startswith('unconnected-') and len(pads[n]) == 1 and not tracks[n], n)
    check(len(pads[CT]) == 1 and not tracks[CT], CT)
    for i, suffix in enumerate(['RESET_N', 'GND', 'MR_N', 'CT', 'SENSE', 'VDD'], 1):
        p = by_name[f'U54.{i}']
        check(p.GetPinFunction() == suffix and (p.GetSize().x, p.GetSize().y) == (1100000, 600000), suffix)
        x, y = p.GetPosition().x, p.GetPosition().y
        check(x == (176250000 if i < 4 else 173650000) and
              y == 105000000 + min(i-1, 6-i)*950000, f'U54.{i} DBV0006A')

    specs = {
        'VBUS_DET': ('R107.2 R108.1 U5.37 U54.1', 1),
        'RESET_N': ('U5.42 R109.2 C301.1', 2),
        'RBIAS': ('U5.56 R101.1', 0),
        'REF_25M': ('U5.54 Y1.3', 0),
        'CFG_NON_REM': ('U5.41 R105.1', 0),
        'CFG_BC_EN': ('U5.40 R106.1', 1),
    }
    nets, direct, rows = set(), set(), []
    for suffix, (contacts, vias) in specs.items():
        n = USB + 'HUB_' + suffix
        nets.add(n)
        pp, tt = pads[n], tracks[n]
        check(sorted(contacts.split()) == sorted(map(name, pp)), n)
        check(tt and connected(board, pp[0]) == set(map(uid, pp + tt)), n)
        check(sum(isinstance(t, k.PCB_VIA) for t in tt) == vias, n)
        if not vias:
            direct.add(n)
        lengths = defaultdict(float)
        for t in tt:
            if not isinstance(t, k.PCB_VIA):
                check(t.GetLayer() in ((k.F_Cu, k.B_Cu) if vias else (k.F_Cu,)), n)
                lengths[t.GetLayerName()] += t.GetLength()/1e6
        if suffix in ('RBIAS', 'REF_25M'):
            check(lengths['F.Cu'] <= (1.5 if suffix == 'RBIAS' else 5.7), n)
        for p in pp:
            a = p.GetPosition()
            rows.append((n, name(p), a.x/1e6, a.y/1e6, vias,
                         round(lengths['F.Cu'], 5), round(lengths['B.Cu'], 5)))
    with (out / 'hub.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow('net contact x_mm y_mm net_vias net_front_mm net_back_mm'.split())
        writer.writerows(sorted(rows))
    print(f'PASS — USB5744, {len(nets)} цепей и {len(rows)} контактов. RBIAS и CLK_IN на F.Cu. U54 и C336.')

    # Между downstream 2 и USB0 находится PHY. Сверяем физические площадки и имена AMD.
    for u5, u6 in [(8, 18), (9, 19)]:
        n = by_name[f'U5.{u5}'].GetNetname()
        check({name(p) for p in pads[n]} == {f'U5.{u5}', f'U6.{u6}'}, n)
    for mio, phy, ball in zip([*range(28, 40), 52], [7, 31, 29, 2, 3, 4, 5, 6, 1, 9, 10, 13, 27],
                              'C16 C13 C15 E16 A14 D15 A12 F12 A11 A10 E13 C18 C10'.split(), strict=True):
        check(all(m[ball] == f'PS_MIO{mio}_501' for m in amd.values()), ball)
        n = by_name[f'U1.{ball}'].GetNetname()
        check(by_name[f'U6.{phy}'].GetNetname() == n, ball)
    print('PASS — XC7Z010/020 CLG400, порт 2 через USB3320, MIO28–39 и MIO52. Проверены назначения.')
    return nets, direct
