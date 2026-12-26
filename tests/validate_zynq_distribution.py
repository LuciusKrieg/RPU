"""Контроль меди питания Zynq. Вызывается из validate_fanout.py."""
import csv
from collections import defaultdict

import pcbnew as k

from validate_common_io import check
from validate_flyby import connected, plane_anchors
from validate_root import get
from validate_zynq_power import ADC, AUX, CFG, DDR, IO, MIO, PL, PLL, POWER, PREFIX, PS

MOVES = {'C103': ['133.9', '110.3', '-90'],
 'C104': ['128.2', '120'],
 'C105': ['135.7', '104.45', '180'],
 'C112': ['140', '112.7', '180'],
 'C116': ['141.8', '103.2', '90'],
 'C117': ['138', '127.63', '-90'],
 'C120': ['140', '124.42', '-90'],
 'C201': ['140.86', '121.92', '-90'],
 'C130': ['135.52', '130.5', '-90'],
 'C129': ['132.32', '132.3'],
 'C132': ['129.28', '131.05', '180'],
 'C136': ['126.9', '112.5', '-90'],
 'C139': ['125.2', '112.55', '-90'],
 'C148': ['128.3', '107.9', '90'],
 'C150': ['138.9', '102.7', '180'],
 'C203': ['136', '125.2'],
 'C204': ['135.2', '123.1', '180'],
 'C636': ['123.68', '97.55'],
 'FB1': ['142.4', '122.5', '-90'],
 'R414': ['129', '101.04', '90']}


def preservation(old, now):
    """Отдельный переход от снимка DDR к текущей плате. Все сигналы сохраняются."""
    from validate_hub_control import preserved_nets
    preserved_nets(old, now)
    nets = {n[1]: n[2] for n in get(old, 'net')}
    removed = {('142.4', '115.1'), ('137.6', '118.3'), ('142.4', '116.7'),
               ('143.2', '118.3'), ('140.8', '118.3'), ('142.4', '118.3')}
    for kind, count in [('segment', 2114), ('via', 613), ('footprint', 608)]:
        items = {get(t, 'uuid')[0][1]: t for t in get(now, kind)}
        before = get(old, kind)
        check(len(before) == count, kind)
        pairs = [(t, items.get(get(t, 'uuid')[0][1])) for t in before]
        delta = [(t, u) for t, u in pairs if t != u]
        if kind != 'footprint':
            loc = 'at' if kind == 'via' else 'end'
            check(len(delta) == 6 and all(nets[get(t, 'net')[0][1]] == 'GND' for t, _ in delta)
                  and {tuple(get(t, loc)[0][1:]) for t, _ in delta} == removed, kind)
            continue
        check(len(items) == 610 and {get(t, 'property')[0][2] for t, _ in delta} == set(MOVES),
              'Состав или размещение компонентов')
        for t, u in delta:
            ref = get(t, 'property')[0][2]
            check(u and t[1] == u[1] and get(t, 'layer') == get(u, 'layer')
                  and get(u, 'at')[0][1:] == MOVES[ref], ref)
            def fields(fp):
                return ([v[1:3] for v in get(fp, 'property')], get(fp, 'attr'),
                        [(p[1:4], *[get(p, key) for key in ('uuid','net','size','layers')])
                         for p in get(fp, 'pad')])
            check(fields(t) == fields(u), ref)
    print('PASS — от этапа DDR сохранены 2108 отрезков и 607 переходов. Перенос 20 позиций и 6 выходов GND.')


def check_holes(board):
    """Охватить и площадки собственной цепи, в том числе на обратной стороне."""
    holes = [(v.GetPosition(), v.GetDrillValue() // 2)
             for v in board.GetTracks() if isinstance(v, k.PCB_VIA)]
    for p in board.GetPads():
        if p.GetAttribute() != k.PAD_ATTRIB_SMD:
            continue
        box = p.GetBoundingBox()
        box.Inflate(150000)
        shape = p.GetEffectiveShape(p.GetLayer())
        for pos, r in holes:
            if box.Contains(pos):
                check(not shape.Collide(pos, r), f'Отверстие на {p.GetParentFootprint().GetReference()} {pos}')
    print(f'PASS — {len(holes)} номинальных сверлений переходов вне SMD-площадок.')


def uid(item):
    return item.m_Uuid.AsString()


def bypass(board, tracks, amd):
    """UG933, стр. 53–54. Измерить B.Cu от центров площадок именно до переходов шаров U1."""
    u1 = board.FindFootprintByReference('U1')
    for cap, pins, function in [('C120', ('G9','B11'), 'VCCPAUX'), ('C201', ('G8','C9'), 'VCCPLL')]:
        fp = board.FindFootprintByReference(cap)
        check(fp.GetValue() == '470nF', cap)
        lengths = []
        for i, ball in enumerate(pins):
            check(all(m[ball] == ('GND' if i else function) for m in amd.values()), ball)
            pad = fp.FindPadByNumber(str(i+1))
            land = u1.FindPadByNumber(ball)
            net = pad.GetNetname()
            check(net == land.GetNetname(), cap)
            via, = [t.GetEnd() for t in tracks[net] if t.GetLayer() == k.F_Cu
                    and t.GetStart() == land.GetPosition() and not isinstance(t, k.PCB_VIA)]
            check(any(isinstance(t, k.PCB_VIA) and t.GetPosition() == via for t in tracks[net]), ball)
            pos, length = pad.GetPosition(), 0
            for _ in range(10):
                if pos == via:
                    break
                segment, = [t for t in tracks[net] if t.GetLayer() == k.B_Cu and t.GetStart() == pos]
                pos = segment.GetEnd()
                length += segment.GetLength()/1e6
            check(pos == via, f'{cap} не доходит до U1.{ball}')
            lengths.append(length)
        total = sum(lengths)
        check(total < 200*.0254, cap)
        print(f'PASS — {cap} до переходов U1.{pins[0]} и {pins[1]} на B.Cu суммарно {total:.3f} мм.')


def distribution(board, out, zones, amd):
    check_holes(board)
    pads, tracks = defaultdict(list), defaultdict(list)
    for p in board.GetPads():
        if p.GetNumber():
            pads[p.GetNetname()].append(p)
    for t in board.GetTracks():
        tracks[t.GetNetname()].append(t)

    def ref(p):
        return p.GetParentFootprint().GetReference()
    bypass(board, tracks, amd)
    for part, balls in amd.items():
        required = {ball: POWER[fn][1] for ball, fn in balls.items() if fn in POWER}
        check(len(required) == 124, part)
        for ball, n in required.items():
            check(any(ref(p) == 'U1' and p.GetNumber() == ball for p in pads[n]), f'XC7Z{part} {ball} {n}')
    sys5 = PREFIX + 'SYS_5V'
    usb = '+5V_USB_PROTECTED'
    planes = {PL: 'Zynq-PL-L7', PS: 'Zynq-PS-L6 Zynq-PS-bridge-L4', AUX: 'Zynq-AUX-L4', PLL: 'Zynq-PLL-L8',
              ADC: 'Zynq-XADC-L6', CFG: 'Zynq-Config-L3', IO: 'Zynq-IO-L8',
              MIO: 'Zynq-MIO-L3 Zynq-MIO-bridge-L4', 'PD_VSNK': 'PD-input-L3',
              sys5: 'SYS5-DDR-L7', usb: 'USB5-source-L4', 'GND': 'GND-L2', DDR: 'DDR-VDDQ-L7'}
    counts = {PL: 28, PS: 17, AUX: 28, PLL: 4, ADC: 4, sys5: 46, 'PD_VSNK': 18, DDR: 82}
    buck = (25, 28, 29, 30, 31)
    switches = {f'Net-(L{i}-Pad1)' for i in (22, 25, 26, 27, 28)}
    switches.update(PREFIX + f'U{i}_SW' for i in (23, 24, 26))
    surface = switches | {PREFIX + 'PL_SS'}
    surface.update(PREFIX + f'U{i}_{suffix}' for i in buck for suffix in ('FB', 'SS'))
    surface.update(PREFIX + f'U{i}_{suffix}' for i in (23, 24) for suffix in ('BOOT', 'VCC'))
    local = surface | {PREFIX + s for s in ('PL_BOOT', 'PL_LDO', 'PL_MODE', 'PG_5', 'PG_CORE',
                                            'PS_MON', 'RUN_15', 'U23_FB', 'U24_FB', 'U26_FB')}
    ground = {'U1','U23','U24','U25','U26','U28','U29','U30','U31','R440','D3'}
    ground.update(f'C{i}' for i in [*range(100,153), *range(200,205),318,319,320,600,
                                    *range(605,639), *range(644,664)])
    ground.update(f'R{i}' for i in (406,409,411,413,416,421,424,426,429))
    targets = {
        MIO: 'U1 U6 C320 L26 C649 C650 U29 R423 R442 R443'.split() + [f'C{i}' for i in range(127,133)],
        IO: 'U1 L28 C659 C660 U31 R428 U58 R204 C343'.split() + [f'C{i}' for i in range(133,152)],
        CFG: 'U1 C152 R640 R641 R642 L27 C654 C655 U30 R425 R427 R441 C669 U33'.split(),
        usb: 'L21 C613 C614 C615 C616 R408'.split(), 'GND': ground}
    rows = []
    for n in sorted(set(planes) | local):
        pp = [p for p in pads[n] if n not in targets or ref(p) in targets[n]]
        check(pp and tracks[n] and len(pp) == counts.get(n, len(pp)), f'Состав {n} {len(pp)}')
        if n in targets and n != 'GND':
            check({ref(p) for p in pp} == set(targets[n]), n)
        objects = tracks[n] + pp
        if n not in planes:
            check(connected(board, pp[0]) == {uid(p) for p in objects}, f'Обрыв {n}')
            if n in switches:
                check(len({t.GetLayer() for t in tracks[n]}) == 1
                      and tracks[n][0].GetLayer() in (k.F_Cu, k.B_Cu), n)
        else:
            anchors = set()
            for name in planes[n].split():
                z = zones[name]
                lay = z.GetFirstLayer()
                check(z.GetNetname() == n and z.IsFilled() and z.GetFilledPolysList(lay).OutlineCount() == 1, name)
                hits = plane_anchors(board, z, tracks[n])
                if anchors:
                    check(len(hits & anchors) == {MIO: 3, PS: 8}[n], f'Нет связи полигонов {n}')
                anchors.update(hits)
            if n == MIO:
                extension = plane_anchors(board, zones["Boot-MIO-L6"], tracks[n])
                main = plane_anchors(board, zones["Zynq-MIO-L3"], tracks[n])
                check(len(extension & main) >= 2, "Связь питания памяти L3–L6")
                anchors.update(extension)
            todo = {uid(t): t for t in objects}
            while todo:
                t = next(iter(todo.values()))
                group = connected(board, t)
                check(group & anchors, f'Обрыв {n} у {t.GetPosition()}')
                for i in group:
                    todo.pop(i, None)
        for p in pp:
            xy = p.GetPosition()
            rows.append((n, ref(p)+'.'+p.GetNumber(), xy.x/1e6, xy.y/1e6, planes.get(n, 'tracks')))
    with (out / 'zynq.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['net','contact','x_mm','y_mm','connection'])
        writer.writerows(sorted(rows))
    print(f'PASS — {len(rows)} площадок, все 124 вывода питания и земли обеих CLG400, SYS_5V 46/46, 8 петель SW.')
    return set(planes) | local, surface
