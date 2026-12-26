"""PRT_CTL1–3. Состав схемы, границы изменений PCB, связность ключей."""
import copy
import csv
import gzip
import tempfile
import uuid
from collections import defaultdict
from pathlib import Path

import pcbnew as k

from validate_aon_reset import USB, name, uid, drill_review
from validate_common_io import check
from validate_flyby import connected
from validate_root import PROJECT, get, load

VIN, V33, VIO = '+5V_USB_PROTECTED', '+3V3_USB', '+1V8_PL_IO'
P1, P2, P3 = '+3V3_P1', '+5V_P2', '+3V3_P3'
RESET = USB + '10A_FIFO/FIFO_RESET_N'
CT = 'unconnected-(U58-CT-Pad4)'
ADDED = [P1, P3, P2] + [USB+f'P{i}_{s}' for i in range(1, 4) for s in ('EN', 'ILIM')] + [CT]
LOADS = {
    P1: 'C406.1 C407.1 C408.1 C409.1 R200.1 U8.20 U8.24 U8.28 U8.38',
    P2: 'C317.1 R111.1 U6.21',
    P3: 'C325.1 C326.1 C327.1 C328.1 C329.1 C330.1 C331.1 C332.1 C335.1 C920.1 C922.1 '
        'R114.1 R115.1 R621.2 R623.2 R636.1 R637.1 R638.1 R639.1 U4.20 U4.31 U4.4 U4.42 '
        'U4.50 U4.56 U4.9 U51.1 U51.16 U51.2 U51.7 U52.1 U52.16 Y3.1 Y3.4',
}
MOVED = {p: n for n, contacts in LOADS.items() for p in contacts.split()}
SWITCH, MONITOR = 'TPS2553DBVR-1', 'TPS3808G33DBVR'
PASSIVE = (None, 'passive')
DBV = 'RPU_Power:TI_DBV0006A'
VALUES = {'U58': MONITOR, 'C343': '100nF 10V X7R'}


def parts(i):
    return (f'U{55+i}', f'R{116+3*i}', f'R{117+3*i}', f'R{118+3*i}', f'C{337+2*i}', f'C{338+2*i}')


for index in range(3):
    VALUES.update(zip(parts(index), [SWITCH, '270k 1%', '270k 1%', '49.9k 0.1%',
                                     '1uF 10V X7R', '100nF 10V X7R'], strict=True))


def update_contract(components, nets):
    """Точное преобразование предыдущего эталона XML без чтения результата."""
    check(components['R437'][0] == '100k 0.1%', 'R437 до замены')
    components['R437'] = ('102k 0.1%', *components['R437'][1:])
    check(components['R200'][0] == '4.7k', 'R200 до замены')
    components['R200'] = ('100R 1%', *components['R200'][1:])
    for ref, value in VALUES.items():
        check(ref not in components, ref)
        code = str(uuid.uuid5(uuid.NAMESPACE_URL, 'RPU-1/PRT_CTL/' + ref))
        fields = (DBV, 'RPU_Power', value) if ref[0] == 'U' else (
            f'RPU_USB:{ref[0]}_0402_1005Metric', 'RPU_USB', ref[0])
        components[ref] = (value, *fields, (code,), ())
    for n in ADDED:
        check(n not in nets, n)
        nets[n] = ('Default', {})
    for p, n in MOVED.items():
        source = VIN if n == P2 or p == 'R200.1' else V33
        nets[n][1][p] = nets[source][1].pop(p)

    def pins(ref, mapping):
        for j, (n, kind) in enumerate(mapping, 1):
            nets[n][1][f'{ref}.{j}'] = kind

    for i, (src, dst) in enumerate([(V33, P1), (VIN, P2), (V33, P3)]):
        u, down, series, limit, bypass, delay = parts(i)
        ctl, en, lim = USB+f'HUB_PORT{i+1}_CTL', USB+f'P{i+1}_EN', USB+f'P{i+1}_ILIM'
        pins(u, [(src, ('IN', 'power_in')), ('GND', ('GND', 'power_in')), (en, ('EN', 'input')),
                 (ctl, ('FAULT_N', 'open_collector')), (lim, ('ILIM', 'passive')), (dst, ('OUT', 'power_out'))])
        for r, a, b in [(down, ctl, 'GND'), (series, ctl, en), (limit, lim, 'GND'),
                        (bypass, src, 'GND'), (delay, en, 'GND')]:
            pins(r, [(a, PASSIVE), (b, PASSIVE)])
    pins('C343', [(VIO, PASSIVE), ('GND', PASSIVE)])
    pins('U58', [(RESET, ('RESET_N', 'open_collector')), ('GND', ('GND', 'power_in')),
                 (VIO, ('MR_N', 'input')), (CT, ('CT', 'passive+no_connect')),
                 (P1, ('SENSE', 'input')), (VIO, ('VDD', 'power_in'))])


def preservation(now, board, out):
    """Проверяем все 610 корпусов и исходную медь до проверок более ранних этапов."""
    source = PROJECT / 'docs/validation/port-control/before.kicad_pcb.gz'
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'before.kicad_pcb'
        path.write_bytes(gzip.decompress(source.read_bytes()))
        old = load(path)
    check(get(now, 'net') == get(old, 'net') + [['net', str(i), n] for i, n in enumerate(ADDED, 615)],
          'Изменена таблица цепей')
    code = {n[2]: n[1] for n in get(now, 'net')}

    def key(t):
        return get(t, 'uuid')[0][1]

    def by_id(kind):
        rows = get(now, kind)
        items = {key(t): t for t in rows}
        check(len(rows) == len(items), 'Повтор UUID ' + kind)
        return items

    actual = by_id('footprint')
    for f in get(old, 'footprint'):
        want = copy.deepcopy(f)
        ref = get(f, 'property')[0][2]
        if ref == 'R437':
            get(want, 'property')[1][2] = '102k 0.1%'
        if ref == 'R200':
            get(want, 'property')[1][2] = '100R 1%'
        for p in get(want, 'pad'):
            dest = MOVED.get(ref + '.' + p[1])
            if dest:
                get(p, 'net')[0][1:] = [code[dest], dest]
        check(actual.pop(key(f)) == want, f'Позиция {ref}')
    check(len(actual) == 20 and {get(f, 'property')[0][2] for f in actual.values()} == set(VALUES),
          'Новые корпуса')
    previous = set()
    # Старая линия от 5 В к R200 и два отрезка обхода у U5.
    replaced = {(153.51, 92.25), (168.75, 92.25), (174.85, 86.15), (169.44, 102.56), (172.6, 99.4)}
    for kind, count in [('segment', 3596), ('via', 1269)]:
        actual = by_id(kind)
        check(len(get(old, kind)) == count, kind)
        for t in get(old, kind):
            previous.add(key(t))
            want = copy.deepcopy(t)
            net = get(want, 'net')[0]
            x, y = map(float, get(t, 'at' if kind == 'via' else 'start')[0][1:3])
            layer = 'via' if kind == 'via' else get(t, 'layer')[0][1]
            if net[1] == code[V33]:
                if x < 140:
                    net[1] = code[P3]
                if 150 <= x < 154:
                    net[1] = code[P1]
            elif net[1] == code[VIN]:
                if (x, y) in {(153.01, 92.25), (153.51, 92.25)} and layer in ('via', 'B.Cu'):
                    net[1] = code[P1]
                if 157 <= x <= 159.6 and 129 <= y < 135:
                    net[1] = code[P2]
                if layer == 'In7.Cu' and (x, y) in replaced:
                    check(key(t) not in actual, 'Старая ветвь VBUS')
                    replaced.remove((x, y))
                    continue
            check(actual.get(key(t)) == want, f'{kind} {layer} {x} {y}')
    check(not replaced, 'Состав удалённых отрезков')
    contours = by_id('zone')

    def outline(z):
        return [v for v in z if not (isinstance(v, list) and v[0] == 'filled_polygon')]

    for z in get(old, 'zone'):
        check(outline(contours.pop(key(z))) == outline(z), 'Изменён контур')
    check(sorted(get(z, 'name')[0][1] for z in contours.values()) ==
          ['P1-USB-L3', 'P1-USB-L6', 'P2-PHY-L6', 'P3-DBG-L3', 'Port-switch-P1', 'Port-switch-P2',
           'Port-switch-P3', 'Port-switch-SENSE'], 'Полигоны и области правил ключей')
    drill_review(board, out, previous)
    plane_drills(board, out, previous)
    print('PASS — все исходные позиции, переходы и контуры. Заменены пять отрезков VBUS.')
    return old


def port_control(board, out):
    pads, tracks = defaultdict(list), defaultdict(list)
    for p in board.GetPads():
        if p.GetNumber():
            pads[p.GetNetname()].append(p)
    for t in board.GetTracks():
        tracks[t.GetNetname()].append(t)
    for r, value in VALUES.items():
        fp = board.FindFootprintByReference(r)
        check(fp.GetValue() == value and not fp.IsDNP() and fp.IsFlipped(), r)
        if r[0] != 'U':
            continue
        check(fp.GetFPIDAsString() == DBV, r)
        for i in range(1, 7):
            p = fp.FindPadByNumber(str(i))
            offset = p.GetPosition() - fp.GetPosition()
            box = p.GetBoundingBox()
            check((offset.x, offset.y, box.GetWidth(), box.GetHeight()) ==
                  (1300000 if i < 4 else -1300000, (min(i, 7-i)-2)*950000, 1100000, 600000),
                  f'{r}.{i} DBV0006A')
    for n, x in [(CT, 'U58.4'), (VIO, 'U58.3 U58.6 C343.1 R204.1')]:
        check(set(x.split()) <= set(map(name, pads[n])), n)
    check(not tracks[CT] and len(pads[CT]) == 1, CT)
    specs = {
        RESET: ('U58.1 U8.15 R204.2 C425.1', 1),
        USB+'10A_FIFO/FT_VBUS': ('U8.37 R200.2 R201.1', 1),
        USB+'PHY_VBUS_SENSE': ('U6.22 R111.2', 0),
        USB+'FTDI_RESET_N': ('U4.14 R114.2', 0),
    }
    for i in range(3):
        u, down, series, limit, bypass, delay = parts(i)
        specs[USB+f'HUB_PORT{i+1}_CTL'] = (f'U5.{36-i} {u}.4 {down}.1 {series}.1', 2)
        specs[USB+f'P{i+1}_EN'] = (f'{u}.3 {series}.2 {delay}.1', 0)
        specs[USB+f'P{i+1}_ILIM'] = (f'{u}.5 {limit}.1', 0)
    rows = []
    for n, (contacts, vias) in specs.items():
        group = pads[n] + tracks[n]
        check(sorted(contacts.split()) == sorted(map(name, pads[n])), n)
        check(tracks[n] and connected(board, group[0]) == set(map(uid, group)), 'Обрыв ' + n)
        check(sum(isinstance(t, k.PCB_VIA) for t in tracks[n]) == vias, n)
        layers = {t.GetLayerName() for t in tracks[n] if not isinstance(t, k.PCB_VIA)}
        length = sum(t.GetLength() for t in tracks[n] if not isinstance(t, k.PCB_VIA)) / 1e6
        if not vias:
            check(layers == ({'B.Cu'} if n.endswith(('_EN', '_ILIM')) else {'F.Cu'}), n)
        for p in pads[n]:
            pos = p.GetPosition()
            rows.append((n, name(p), pos.x/1e6, pos.y/1e6, vias, ' '.join(sorted(layers)), round(length, 5)))
    with (out / 'ports.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow('net contact x_mm y_mm net_vias layers net_length_mm'.split())
        writer.writerows(sorted(rows))
    print(f'PASS — U55–U58, {len(specs)} цепей управления и контроля, {len(rows)} контактов.')
    return set(specs), {n for n, (_, vias) in specs.items() if not vias}


def plane_drills(board, out, previous):
    """Фактическое расстояние от края сверления до заполненной меди другой цепи."""
    rows = []
    for z in board.Zones():
        if z.GetIsRuleArea():
            continue
        layer = z.GetFirstLayer()
        if not board.GetLayerName(layer).startswith('In'):
            continue
        shape = z.GetFilledPolysList(layer)
        for t in board.GetTracks():
            if not isinstance(t, k.PCB_VIA) or t.GetNetname() == z.GetNetname():
                continue
            if uid(t) in previous and not z.GetZoneName().startswith(('P1-', 'P2-', 'P3-')):
                continue
            p = t.GetPosition()
            if not shape.Collide(p, 500000):
                continue
            gap = (shape.SquaredDistance(p)**.5 - t.GetDrillValue()/2) / 1e6
            rows.append((round(gap, 6), z.GetZoneName(), t.GetNetname(), p.x/1e6, p.y/1e6))
    with (out / 'plane-drills.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow('gap_mm zone via_net via_x via_y'.split())
        writer.writerows(sorted(rows))
    count = sum(r[0] < .254 for r in rows)
    print(f'INFO — новые пары сверление–заливка, минимум {min(rows)[0]} мм, меньше 10 mil — {count}.')
    check(count == 0, 'Недостаточный зазор сверление–заливка в узле PRT_CTL')
