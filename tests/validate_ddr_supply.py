"""Проверки питания на плате. Вызываются из validate_fanout.py после обновления полигонов."""
import csv
import math
from collections import defaultdict

import pcbnew as k

from validate_common_io import check
from validate_flyby import connected, plane_anchors
from validate_root import PROJECT

VDD = '+1V35_DDR'
VREF = 'DDR_VREF'
PWR = '/13_Power_Management/'
SYS = PWR + 'SYS_5V'
CONFIG = '+3V3_CONFIG'
SW = 'Net-(L29-Pad1)'


def uid(obj):
    return obj.m_Uuid.AsString()


def audit_supply(board, out, traces, vias, zones, amd):
    pads = defaultdict(list)
    tracks = defaultdict(list)
    for p in board.GetPads():
        if p.GetNumber():
            pads[p.GetParentFootprint().GetReference() + '.' + p.GetNumber()].append(p)
    for item in board.GetTracks():
        tracks[item.GetNetname()].append(item)

    def verify(n, refs):
        for key in refs:
            check(pads[key] and all(p.GetNetname() == n for p in pads[key]), f'{key} вне {n}')

    for pin, function in [('H6', 'VREF0'), ('P6', 'VREF1'), ('G5', 'VRN'), ('H5', 'VRP')]:
        check(all(m[pin] == f'PS_DDR_{function}_502' for m in amd.values()), f'AMD {pin}')
    for part, pins in amd.items():
        vcco = {'U1.' + p for p, fn in pins.items() if fn == 'VCCO_DDR_502'}
        check(len(vcco) == 10 and vcco == {key for key, pp in pads.items()
              if key.startswith('U1.') and pp[0].GetNetname() == VDD}, f'VCCO_DDR XC7Z{part}')
    exact = {
        VREF: 'U1.H6 U1.P6 U2.H1 U2.M8 U3.H1 U3.M8 U33.6 C1.1 C2.1 C3.1 C673.1',
        'DDR_VRN': 'U1.G5 R4.2', 'DDR_VRP': 'U1.H5 R3.1',
        PWR+'VTT_IN': 'U33.1 R432.2 R433.1 C672.1',
        PWR+'U32_FB': 'U32.5 R430.2 R431.1', PWR+'U32_SS': 'U32.9 C668.1',
        SW: 'U32.1 U32.2 U32.3 L29.1',
        PWR+'PG_AUX': 'U28.4 R422.2 U29.13 U30.13 U31.13 U32.13',
        PWR+'PG_IO': 'U29.4 U30.4 U31.4 U32.4 R427.2 U33.7 U34.13 U37.13',
        PWR+'PG_SYS': 'U33.9 U35.4 U36.3 R441.2'
    }
    for net, keys in exact.items():
        check(set(keys.split()) == {p for p, v in pads.items() if v[0].GetNetname() == net}, net)
    vdd = {p for p, v in pads.items() if v[0].GetNetname() == VDD}
    check(len(vdd) == 82, VDD)
    verify(VDD, 'U32.14 L29.2 C664.1 C665.1 R430.1 R4.1 R432.1 C670.1 C671.1 U33.2'.split())
    ground = 'R3.2 R431.2 R433.2 U32.6 U32.7 U32.8 U32.15 U32.16 U32.17 U33.4 U33.8 U33.11'
    caps = [1, 2, 3, 605, 607, 654, 655, *range(664, 677), *range(121, 127), *range(800, 820)]
    targets = {n: sorted(s.split()) for n, s in exact.items()}
    targets.update({VDD: sorted(vdd), 'GND': ground.split()+[f'C{i}.2' for i in caps],
                    SYS: 'L20.2 C605.1 C607.1 R422.1 C666.1 C667.1 U32.10 U32.11 U32.12'.split(),
                    CONFIG: 'L27.2 C654.1 C655.1 R427.1 R441.1 C669.1 U33.10'.split()})
    planes = {CONFIG: 'Zynq-Config-L3', SYS: 'SYS5-DDR-L7', VDD: 'DDR-VDDQ-L7', 'GND': 'GND-L2'}
    rows = []
    for n, keys in targets.items():
        verify(n, keys)
        objects = tracks[n] + [p for key in keys for p in pads[key]]
        if n in planes:
            z = zones[planes[n]]
            layer = z.GetFirstLayer()
            check(z.GetNetname() == n and z.IsFilled() and z.GetFilledPolysList(layer).OutlineCount() == 1,
                  f'Нарушена сплошность {n}')
            # GetConnectedTracks не проходит сквозь полигоны. Объединяем только компоненты,
            # действительно касающиеся единственной области меди через переход.
            anchors = plane_anchors(board, z, tracks[n])
            remaining = {uid(t): t for t in objects}
            while remaining:
                item = next(iter(remaining.values()))
                group = connected(board, item)
                check(group & anchors, f'Обрыв {n} у {item.GetPosition()}')
                for i in group:
                    remaining.pop(i, None)
        else:
            check(connected(board, objects[0]) == {uid(t) for t in objects}, f'Обрыв {n}')
        for key in keys:
            p = pads[key][0].GetPosition()
            rows.append([n, key, p.x/1e6, p.y/1e6, planes.get(n, 'tracks'), len(pads[key])])
    with (out / 'supply.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['net', 'contact', 'x_mm', 'y_mm', 'connection', 'pad_count'])
        writer.writerows(rows)

    def value(r):
        return board.FindFootprintByReference(r).GetValue()
    check(value('R3') == value('R4') == '80.6R 1%', 'DCI')
    check(value('R432') == value('R433') == '499R 0.01%' and value('C672') == '1n', 'Делитель REFIN')
    # Оценка по TI SLUS812E §5.5 и Micron Rev. M табл. 24. Ток REFIN при 0,675 В требует проверки.
    resistance, tolerance = value('R432').split()
    vddq = 1.35
    err_mv = 12 + float(resistance[:-1]) * .0005 + vddq * 5 * float(tolerance[:-1])
    check(err_mv < 10 * vddq, 'Выход за допуск VREF при номинальном VDDQ')
    print(f'ASSUMED — VREF при 1,35 В, оценка ошибки {err_mv:.3f} мВ, запас {10*vddq-err_mv:.3f} мВ.')
    check(value('R430') == '110k 0.1%' and value('R431') == '160k 0.1%', 'Делитель U32')
    check(value('C673') == '100n' and all(value(r) == '10nF' for r in ('C1','C2','C3')), 'REFOUT')
    check(not vias.get(SW) and all(l == 'F.Cu' for l, *_ in traces[SW]), 'Петля SW')
    gap = sum(math.dist(a, b) for layer, a, b, _ in traces[VREF] if layer == 'In6.Cu')
    check(0 < gap < 2.8, 'Участок VREF в полигоне VDDQ')
    print(f'PASS — {len(rows)} контактов. VDDQ 82, VREF 11, DCI, U32/U33, PG_AUX/IO/SYS, ветви L20 и L27.')
    print(f'OPEN — на L7 проходит {gap:.3f} мм VREF. Проверить шум, возвратный ток и распределение питания.')
    before = PROJECT / 'docs/validation/flyby/flyby.csv'
    after = out / 'flyby.csv'
    def read(path):
        with path.open() as f:
            return {r['net']:r for r in csv.DictReader(f)}
    old, new = read(before), read(after)
    changed = {n for n in old if old[n] != new[n]}
    check(changed == {'DDR_A[2]', 'DDR_A[4]', 'DDR_A[10]'}, f'Изменены трассы {changed}')
    for n in changed:
        leg = 'TL2_mm' if n == 'DDR_A[4]' else 'TL0_mm'
        measured = {'DDR_A[2]': -.424264, 'DDR_A[4]': .574070, 'DDR_A[10]': .234314}
        for key in ('TL0_mm', 'TL1_mm', 'TL2_mm'):
            delta = float(new[n][key]) - float(old[n][key])
            check(abs(delta - (measured[n] if key == leg else 0)) < 1e-6, f'Изменена длина {n} {key}')
    return set(exact) | {SYS, CONFIG}, {SW, PWR+'U32_SS', PWR+'U32_FB'}
