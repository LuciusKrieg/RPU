#!/usr/bin/env python3
"""Проверка выходов из BGA и опорных слоёв RPU-D1 на сохранённой плате KiCad 9."""
import argparse
import csv
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

import pcbnew as k
from validate_common_io import check, pinout
from validate_root import HW, PROJECT, get, load

BGA = ('U1', 'U2', 'U3', 'U43')


def xy(p):
    return p.x / 1e6, p.y / 1e6


def verify_drc(files):
    def signatures(path):
        report = json.loads(path.read_text())
        check(not report['schematic_parity'], f'Расхождение со схемой {path}')
        return Counter((v['type'], v['severity'], tuple(sorted(i['uuid'] for i in v['items'])))
                       for v in report['violations'])
    ref = signatures(PROJECT / 'docs/validation/placement/DRC.json')
    for path in files:
        check(signatures(path) == ref, f'Изменился состав замечаний DRC {path}')
    print(f'OPEN — в обеих сборках те же {sum(ref.values())} замечаний J3/J5/J6, расхождений PCB со схемой 0.')


def group(net):
    if net.startswith('DDR_'):
        bit = int(re.search(r'\[(\d+)\]', net)[1])
        return 'DDR' + str(bit // 8 if net.startswith('DDR_DQ[') else bit)
    return 'RX' if 'RX' in net or net == 'RF_DATA_CLK' else 'TX'


def write_table(out, name, columns, rows):
    with (out / name).open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(columns.split())
        writer.writerows(rows)


def reference_check(board, zones, traces, vias):
    """Выборка вдоль оси дорожек вне собственного антипада. Не заменяет SI."""
    samples = 0
    # Сквозные сигнальные контакты J1/J2/J3 образуют собственные антипады, как и переходы.
    pth = defaultdict(list)
    for pad in [p for r in ('J1','J2','J3') for p in board.FindFootprintByReference(r).Pads()]:
        if pad.GetAttribute() == k.PAD_ATTRIB_PTH and (pad.GetShape() == k.PAD_SHAPE_CIRCLE or pad.GetParentFootprint().GetReference() != 'J3'):
            pth[pad.GetNetname()].append((xy(pad.GetPosition()), pad.GetSize().x/2e6, pad.GetShape() == k.PAD_SHAPE_RECT))
    def on_ground(i, point):
        return any(zones[s].HitTestFilledArea(zones[s].GetFirstLayer(), point)
                   for s in (f'GND-L{i}', f'Ground-USB-L{i}'))

    for n, sections in traces.items():
        if n in ('GND', '+1V35_DDR'):
            for x, y in vias[n]:
                for layer in ((2, 5, 9) if n == 'GND' else (7,)):
                    z = zones[f'GND-L{layer}' if n == 'GND' else 'DDR-VDDQ-L7']
                    point = k.VECTOR2I(round(x*1e6), round(y*1e6))
                    check(on_ground(layer, point) if n == 'GND' else z.HitTestFilledArea(z.GetFirstLayer(), point), f'{n} вне полигона {x} {y}')
            continue
        for layer, a, b, _ in sections:
            if layer == 'In6.Cu':
                check(n in ('DDR_VREF', '/13_Power_Management/SYS_5V'), 'Посторонняя цепь L7')
                continue  # Локальная трасса VREF на слое питания проверяется отдельно.
            if n == 'DDR_VTT':
                continue
            reference = {'F.Cu': 2, 'In2.Cu': 2, 'In3.Cu': 5, 'In5.Cu': 5, 'In7.Cu': 9, 'B.Cu': 9}
            steps = math.ceil(math.dist(a, b) / .05)
            for i in range(steps + 1):
                p = tuple(u + (v-u)*i/steps for u, v in zip(a, b))
                if any(math.dist(v, p) < (.34 if n.startswith('DDR_') else .49) for v in vias.get(n, ())):
                    continue
                if any((math.dist(v, p) if not square else max(abs(a-b) for a,b in zip(v,p)))
                       <= radius + .200001 for v, radius, square in pth.get(n, ())):
                    continue
                point = k.VECTOR2I(*(round(x*1e6) for x in p))
                check(on_ground(reference[layer], point), f'Нет GND под {n} {p}')
                samples += 1
    print(f'PASS — опорная медь под осями трасс, {samples} отсчётов. Проверены переходы GND и DDR.')


def audit(out):
    pcb = HW / 'RPU-1.kicad_pcb'
    board = k.LoadBoard(str(pcb))
    check(board.GetCopperLayerCount() == 10, 'Стек')
    zones = {z.GetZoneName(): z for z in board.Zones()}
    for i, n in [(2, 'GND'), (5, 'GND'), (7, '+1V35_DDR'), (9, 'GND')]:
        z = zones['DDR-VDDQ-L7' if i == 7 else f'GND-L{i}']
        layer = board.GetLayerID(f'In{i-1}.Cu')
        check(z.GetNetname() == n and z.IsOnLayer(layer) and z.IsFilled()
              and z.GetFilledPolysList(layer).OutlineCount() == 1, f'Заливка L{i}')
    check((HW / 'RPU-1.kicad_dru').is_file(), 'Нет файла правил')
    for area in ('Fanout-AD9364', 'Fanout-PS-PL-DDR', 'Fanout-DDR-CA', 'Fanout-DDR-Power', 'Fanout-DDR-SYS5', 'Fanout-Zynq-Power', 'CMOS-Data'):
        check(zones[area].GetIsRuleArea(), area)
    traces, vias, edges = defaultdict(list), defaultdict(list), {}
    starts = {xy(p.GetPosition()) for r in BGA for p in board.FindFootprintByReference(r).Pads()}
    for item in board.GetTracks():
        n = item.GetNetname()
        check(n and not n.startswith('unconnected-'), f'Медь на {n}')
        if isinstance(item, k.PCB_VIA):
            check(item.GetViaType() == k.VIATYPE_THROUGH and item.GetDrillValue() in (200000, 300000),
                  f'Переход {n}')
            vias[n].append(xy(item.GetPosition()))
        else:
            a, b = xy(item.GetStart()), xy(item.GetEnd())
            dx, dy = abs(a[0]-b[0]), abs(a[1]-b[1])
            check(a != b and (not dx or not dy or abs(dx-dy) < 1e-6), f'Угол {n} {a}')
            layer = item.GetLayerName()
            traces[n].append((layer, a, b, item.GetWidth()))
            if layer == 'F.Cu' and a in starts:
                check(a not in edges, f'Повтор выхода {a}')
                edges[a] = (b, n)
    from validate_aon_reset import preserve_zynq, standby
    native = load(pcb)
    from validate_port_control import preservation, port_control
    from validate_usb2 import unchanged as before_usb2, paths as usb2_paths
    from validate_usb3 import unchanged as before_ss, paths as ss_paths
    from validate_ft601 import preserve, verify_ft
    from validate_fifo import BUS, verify_fifo
    from validate_ulpi import BUS as ULPI, BIAS, REF, LDO, verify_ulpi
    from validate_ft2232 import DEBUG, verify as verify_debug
    from validate_boot_routing import preserve_boot, verify_boot
    ft, ft_pcb = preserve_boot(native, board, out)
    # Исторические ограничения 10 mil проверяются на меди до FIFO.
    # Изменения этого этапа и все живые цепи проверяются на текущей плате.
    ss_board = preserve(ft, ft_pcb, out)
    usb2_board = before_ss(ss_board, ft_pcb, out)
    baseline = before_usb2(usb2_board, ft_pcb, out)
    prior = preservation(baseline, ft_pcb, out)
    from validate_usb_power import usb_power
    preserve_zynq(prior, board, out)
    preserve_zynq(prior, board, out, 'usb-power', 3208, 1061)
    preserve_zynq(prior, board, out, 'hub-control', 3535, 1262)
    sizes = Counter((get(v, 'size')[0][1], get(v, 'drill')[0][1]) for v in get(native, 'via'))
    check(sizes == {('0.404', '0.2'): 1687, ('0.56', '0.3'): 38}, f'Переходы {sizes}')
    # Выходы в два отрезка, включая пары CONFIG N6–M6 и R6–T6.
    longer = {('U1', 'A8'): (142.725, 126.3), ('U1', 'P6'): (143.2, 113.5), ('U2', 'H1'): (158.5, 128.), ('U2', 'N9'): (162.5, 118.6),
              ('U1', 'D7'): (141.6, 122.3), ('U1', 'G13'): (138.4, 121.5),
              ('U1', 'N6'): (143.2, 116.7), ('U1', 'R6'): (143.2, 112.7)}
    pads = {}
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if p.GetNumber():
                pads[fp.GetReference(), p.GetNumber()] = (xy(p.GetPosition()), p.GetNetname())
    amd = {part: pinout(part) for part in ('010', '020')}
    fifo_surface, first = verify_fifo(board, out, amd)
    ulpi_surface, ulpi_first = verify_ulpi(board, out, amd)
    debug_nets, debug_surface, debug_first = verify_debug(board, out, amd)
    boot, boot_surface, boot_first = verify_boot(board, out, amd)
    rows, ends = [], defaultdict(list)
    for (r, ball), (p, net) in sorted(pads.items()):
        if r not in BGA:
            continue
        funcs = [amd[part][ball] if r == 'U1' else '' for part in amd]
        if funcs[0] != funcs[1]:
            check(funcs[0] == 'NC' and net.startswith('unconnected-') and p not in edges, ball)
        state = 'NC' if net.startswith('unconnected-') else 'OPEN'
        v = ('', '')
        if p in edges:
            v, name = edges[p]
            if net in boot:
                check(r == 'U1' and name == net, ball)
                rows.append((r, ball, net, *funcs, 'BOOT', *p, *boot_first[net]))
                continue
            if net in DEBUG:
                check(net == name and r == 'U1', ball)
                rows.append((r, ball, net, *funcs, 'DEBUG', *p, *debug_first[net]))
                continue
            if net in ULPI:
                check(net == name and r == 'U1', ball)
                rows.append((r, ball, net, *funcs, 'ULPI', *p, *ulpi_first.get(net, ('',''))))
                continue
            if net in BUS:
                check(net == name and r == 'U1', ball)
                rows.append((r, ball, net, *funcs, 'FIFO', *p, *first.get(net, ('',''))))
                continue
            if r == 'U1' and ball in ('C7', 'B10'):
                # Два сигнала выходят между рядами BGA до перехода POR или до R443 на F.Cu.
                end = (143.575, 127.2) if ball == 'C7' else pads['R443', '2'][0]
                check(net == name == ('PS_POR_B' if ball == 'C7' else 'PS_SRST_B'), ball)
                for _ in range(8):
                    if v == end:
                        break
                    v, = [b for layer,a,b,w in traces[name] if layer == 'F.Cu' and a == v]
                check(v == end, f'Выход {ball}')
                if ball == 'B10':
                    rows.append((r, ball, net, *funcs, 'DIRECT', *p, '', ''))
                    continue
                edges[p] = (end, name)
            elif (r, ball) in longer:
                end = longer[r, ball]
                check(any(l == 'F.Cu' and a == v and b == end for l, a, b, w in traces[name]),
                      f'Обрыв выхода {r}.{ball}')
                v = end
                edges[p] = (v, name)
            check(net == name and state != 'NC' and v in vias[name], f'{r}.{ball}')
            check((r, ball) in longer or (r, ball) == ('U1', 'C7') or all(abs(abs(i-j)-.4) < 1e-6 for i, j in zip(p, v)), f'Смещение {r}.{ball}')
            state = 'VIA'
            ends[net].append((r + '.' + ball, p))
        rows.append((r, ball, net, *funcs, state, *p, *v))
    states = Counter(row[5] for row in rows)
    check(len(rows) == 736 and states == {'VIA': 507, 'DIRECT': 1, 'NC': 92, 'OPEN': 61, 'BOOT': 14, 'DEBUG': 6, 'FIFO': 42, 'ULPI': 13}, str(states))
    check(len(ends['GND']) == 168 and len(ends['+1V35_DDR']) == 46, 'Выходы питания')
    check(len(edges) == states['VIA'] + states['DIRECT'] + states['FIFO'] + states['ULPI'] + states['DEBUG'] + states['BOOT'], 'Посторонние выходы на F.Cu')
    write_table(out, 'balls.csv', 'ref ball net AMD010 AMD020 status x_mm y_mm via_x_mm via_y_mm', rows)
    print('PASS — все 736 площадок. Выходы', Counter(r[0] for r in rows if r[5] in ('VIA','DIRECT','FIFO','ULPI','DEBUG','BOOT')))
    signals = {f'DDR_DQ[{i}]' for i in range(32)}
    signals.update(f'DDR_{kind}[{i}]' for kind in ('DQS_P', 'DQS_N', 'DM') for i in range(4))
    signals.update(f'RF_{side}_DATA[{i}]' for side in ('RX', 'TX') for i in range(12))
    signals.update(('RF_RX_FRAME', 'RF_TX_FRAME', 'RF_FB_CLK', 'RF_DATA_CLK'))
    from validate_flyby import validate
    bus = validate(board, out, traces, vias, pads, edges, amd, prior)
    from validate_ddr_supply import audit_supply
    extra, surface = audit_supply(board, out, traces, vias, zones, amd)
    from validate_zynq_distribution import distribution
    power, local = distribution(board, out, zones, amd)
    controls, direct = standby(board, out, zones, amd)
    usb, planar = usb_power(board, out, zones, amd)
    from validate_hub_control import hub_control
    hub, direct_hub = hub_control(board, out, amd)
    power.update(hub)
    ports, direct_ports = port_control(board, out)
    power.update(usb2_paths(board, out, vias['GND']))
    ss, planar_ss = ss_paths(board, out, vias["GND"])
    power.update(ss)
    ft_nets, ft_direct = verify_ft(board, out, zones)
    power.update(boot)
    surface.update(boot_surface)
    power.update(debug_nets)
    surface.update(debug_surface)
    power.update(ULPI)
    power.update((BIAS, REF, LDO))
    surface.update(ulpi_surface)
    power.update(BUS)
    surface.update(fifo_surface)
    power.update(ft_nets)
    surface.update(ft_direct)
    surface.update(planar_ss)
    power.update(ports)
    surface.update(direct_ports)
    surface.update(direct_hub)
    power.update(usb)
    surface.update(planar)
    power.update(controls)
    surface.update(direct)
    surface.update(local)
    expected = power | signals | bus | extra | {'GND', '+1V35_DDR', 'U2_ZQ', 'U3_ZQ'}
    check(set(traces) == expected and set(vias) == expected - surface, 'Состав цепей')
    reference_check(board, zones, traces, vias)
    lengths = {}
    stats = []
    for n in sorted(signals, key=lambda x: (group(x), x)):
        (src, a), (dst, b) = ends[n]
        inner = {layer for layer, *_ in traces[n] if layer != 'F.Cu'}
        check(len(inner) == 1 and len(vias[n]) == 2, n)
        layer = inner.pop()
        check(layer in ('In2.Cu', 'In5.Cu', 'B.Cu'), layer)
        # На каждом конце свой ровно один переход. Проверяем весь путь в графе (слой, X, Y).
        adj = defaultdict(list)
        for l, p, q, width in traces[n]:
            check(width == 130000, f'Ширина {n}')
            adj[l, p].append((l, q))
            adj[l, q].append((l, p))
        for v in vias[n]:
            adj['F.Cu', v].append((layer, v))
            adj[layer, v].append(('F.Cu', v))
        start, finish = ('F.Cu', a), ('F.Cu', b)
        seen = set()
        todo = [start]
        while todo:
            u = todo.pop()
            if u in seen:
                continue
            seen.add(u)
            check(len(adj[u]) == (1 if u in (start, finish) else 2), f'Ветвь или обрыв {n}')
            todo.extend(adj[u])
        check(finish in seen and len(seen) == len(adj), f'Неполная цепь {n}')
        lengths[n] = sum(math.dist(p, q) for _, p, q, _ in traces[n])
        near = [min(math.dist(v, g) for g in vias['GND']) for v in vias[n]]
        stats.append((group(n), n, src, dst, layer, f'{lengths[n]:.5f}', *(f'{x:.3f}' for x in near)))
    for i in range(4):
        pair = [f'DDR_DQS_{pol}[{i}]' for pol in 'PN']
        check(abs(lengths[pair[0]]-lengths[pair[1]]) < 1e-6 and
              all(l in ('F.Cu', 'In2.Cu') for n in pair for l, *_ in traces[n]), pair)
    write_table(out, 'routes.csv', 'group net source target signal_layer planar_mm near_gnd_1_mm near_gnd_2_mm', stats)
    for g in sorted(set(r[0] for r in stats)):
        values = [lengths[r[1]] for r in stats if r[0] == g]
        print(f'{g} — {len(values)} цепей, длины в плоскости {min(values):.3f}…{max(values):.3f} мм.')
    ck = sum(math.dist(p, q) for layer, p, q, _ in traces['DDR_CK_P'] if layer == 'In2.Cu') + 2 * math.hypot(.4, .4)
    check(all(ck >= v for n, v in lengths.items() if n.startswith('DDR_DQS')), 'CK короче DQS на плате')
    for j in (2, 3):
        n = f'U{j}_ZQ'
        check(len(vias[n]) == 1 and (f'U{j}.L8', pads[f'U{j}', 'L8'][0]) in ends[n], n)
        check(any(pads[f'R{j-1}', '1'][0] in (a, b) for _, a, b, _ in traces[n]), n)
    for i in [*range(121, 127), *range(800, 820)]:
        for pin in ('1', '2'):
            p, net = pads[f'C{i}', pin]
            check(any(p in (a,b) for _,a,b,_ in traces[net]), f'C{i}.{pin}')
    print('PASS — 72 пути без разрывов, 4 пары DQS, ZQ и выводы 26 конденсаторов DDR.')
    print('INFO — участков', sum(map(len, traces.values())), 'переходов', sum(map(len, vias.values())),
          'неразведённых соединений', board.GetConnectivity().GetUnconnectedCount(False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--drc', type=Path, required=True)
    parser.add_argument('--drc-010', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    verify_drc((args.drc, args.drc_010))
    audit(args.out)
