"""Проверки Fly-by на медных слоях платы. Точка входа — validate_fanout.py."""
import csv
import math
import gzip
import tempfile
from pathlib import Path
from collections import Counter, defaultdict

from validate_common_io import check
from validate_root import HW, PROJECT, get, load

CA = [f'DDR_A[{i}]' for i in range(15)] + [f'DDR_BA[{i}]' for i in range(3)]
CA += ['DDR_RAS_B', 'DDR_CAS_B', 'DDR_WE_B', 'DDR_CS_B', 'DDR_CKE', 'DDR_ODT']
CLOCK = ['DDR_CK_P', 'DDR_CK_N']
RESET = 'DDR_RESET_B'
VTT = 'DDR_VTT'


# Каждый кортеж задаёт непрерывную область одного слоя. Межслойные связи
# проверяем по общим переходам. Полигон с прежним именем остаётся исходным.
EXTENSIONS = {
    'Zynq-IO-L8': [('Zynq-IO-L8',), ('FT-IO-L6',)],
    'P1-USB-L3': [('P1-USB-L3',), ('P1-USB-L6',)],
    'GND-L2': [('GND-L2', 'Ground-USB-L2')],
    'USB5-source-L4': [('USB5-source-L4', 'USB5-North-L4'), ('USB5-south-L3',), ('USB5-sense-L6',)],
    'USB-control-L3': [('USB-control-L3', 'USB-logic-L3'), ('USB-logic-L6',)]
}


def plane_anchors(board, zone, tracks):
    """Только переходы и PTH на связной заливке своей цепи."""
    import pcbnew as k
    contacts = [t for t in tracks if isinstance(t, k.PCB_VIA)]
    contacts.extend(p for p in board.GetPads() if p.GetAttribute() == k.PAD_ATTRIB_PTH)
    zones = {z.GetZoneName(): z for z in board.Zones()}
    name = zone.GetZoneName()
    net = zone.GetNetname()
    result = set()
    for names in EXTENSIONS.get(name, [(name,)]):
        layer = zones[names[0]].GetFirstLayer()
        copper = k.SHAPE_POLY_SET()
        for item in names:
            z = zones[item]
            check(z.GetNetname() == net and z.GetFirstLayer() == layer and z.IsFilled(), item)
            shape = z.GetFilledPolysList(layer)
            check(shape.OutlineCount() == 1, item)
            copper.BooleanAdd(shape)
        check(copper.OutlineCount() == 1, f'Разрыв заливки {names}')
        anchors = {t.m_Uuid.AsString() for t in contacts if t.GetNetname() == net
                   and t.IsOnLayer(layer) and any(zones[n].HitTestFilledArea(layer, t.GetPosition()) for n in names)}
        check(anchors and (not result or len(anchors & result) >= 2), f'Нет мостов {names}')
        result.update(anchors)
    return result


def connected(board, start):
    """Физические контакты по модели KiCad, включая площадки и переходы."""
    todo = [start]
    seen = set()
    conn = board.GetConnectivity()
    while todo:
        item = todo.pop()
        uid = item.m_Uuid.AsString()
        if uid not in seen:
            seen.add(uid)
            todo.extend(conn.GetConnectedTracks(item))
            todo.extend(conn.GetConnectedPads(item))
    return seen


def unchanged(prior):
    """Сравниваем с сохранённой платой после этапа Fly-by."""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'before.kicad_pcb'
        path.write_bytes(gzip.decompress((PROJECT / 'docs/validation/ddr-power/before.kicad_pcb.gz').read_bytes()))
        old = load(path)
        path.write_bytes(gzip.decompress((PROJECT / 'docs/validation/zynq-power/before.kicad_pcb.gz').read_bytes()))
        now = load(path)
    from validate_zynq_distribution import preservation
    preservation(now, prior)
    nets = {n[1]: n[2] for n in get(old, 'net')}
    moves = {'C1': ['159.5', '128.75'], 'R4': ['146.6', '126.3'], 'R433': ['171.75', '109.3', '180']}
    for kind, count in (('footprint', 608), ('segment', 1858), ('via', 536)):
        items = {get(t, 'uuid')[0][1]: t for t in get(now, kind)}
        originals = get(old, kind)
        check(len(originals) == count, kind)
        delta = [t for t in originals if items.get(get(t, 'uuid')[0][1]) != t]
        if kind == 'footprint':
            refs = {get(t, 'property')[0][2] for t in delta}
            check(len(items) == 608 and len(delta) == 4 and refs == set(moves) | {'R432'},
                  'Состав или размещение компонентов')
            for t in delta:
                r = get(t, 'property')[0][2]
                u = items[get(t, 'uuid')[0][1]]
                value = get(t, 'property')[1]
                if r in ('R432', 'R433'):
                    check(value[1:3] == ['Value', '10k 0.1%'], r)
                    value[2] = '499R 0.01%'
                check(value[2] == get(u, 'property')[1][2], r)
                if r == 'R432':
                    check(t == u, r)
                    continue
                check(t[1] == u[1] and get(t, 'layer') == get(u, 'layer')
                      and get(u, 'at')[0][1:] == moves[r], r)
                for key in ('uuid', 'net', 'size', 'layers'):
                    check([get(p, key) for p in get(t, 'pad')] == [get(p, key) for p in get(u, 'pad')], r)
        elif kind == 'via':
            check(len(delta) == 1 and get(delta[0], 'at')[0][1:] == ['161.7', '120.2']
                  and nets[get(delta[0], 'net')[0][1]] == '+1V35_DDR', 'Перенос перехода U2.N9')
        else:
            changes = Counter(nets[get(t, 'net')[0][1]] for t in delta)
            check(changes == {'DDR_A[2]': 4, 'DDR_A[4]': 3, 'DDR_A[10]': 2, 'DDR_WE_B': 4,
                              '+1V35_DDR': 1}, f'Изменены исходные сегменты {changes}')
    check(get(old, 'net') == get(now, 'net'), 'Изменились номера или имена цепей')
    print('PASS — 604 неизменные позиции, 3 правки размещения и 2 номинала, сохранены 1844 отрезка и 535 переходов.')


def drill_clearance(traces, board):
    """От кромки номинального сверления до чужих трасс на внутренних слоях."""
    gaps = {}
    holes = [(v.GetNetname(), v.GetPosition().x/1e6, v.GetPosition().y/1e6, v.GetDrillValue()/2e6)
             for v in board.GetTracks() if hasattr(v, 'GetDrillValue')]
    for net, lines in traces.items():
        for layer, p, q, width in lines:
            if not layer.startswith('In'):
                continue
            x0, y0 = p
            dx, dy = q[0] - x0, q[1] - y0
            x1, x2 = min(x0, q[0]) - 1, max(x0, q[0]) + 1
            y1, y2 = min(y0, q[1]) - 1, max(y0, q[1]) + 1
            for other, x, y, radius in holes:
                if net == other or not (x1 < x < x2 and y1 < y < y2):
                    continue
                t = max(0, min(1, ((x-x0)*dx + (y-y0)*dy) / (dx*dx + dy*dy)))
                gap = math.hypot(x-x0-t*dx, y-y0-t*dy) - width/2e6 - radius
                gaps[layer] = min(gaps.get(layer, math.inf), gap)
    check(len(gaps) == 5 and min(gaps.values()) >= 8*.0254, 'Менее 8 mil от сверления до внутренней трассы')
    print('Минимальные зазоры от края отверстия до внутренних дорожек других цепей, мм',
          {k: round(v, 5) for k, v in sorted(gaps.items())})


def validate(board, out, traces, vias, pads, edges, amd, prior):
    unchanged(prior)
    drill_clearance(traces, board)
    terms = {n: (f'R{i}', '1') for i, n in enumerate(CA, 500)}
    terms.update({CLOCK[0]: ('R524', '1'), CLOCK[1]: ('R524', '2'), RESET: ('R525', '1')})
    bus = set(terms) | {VTT}
    for net in bus:
        objects = [t for t in (*board.GetPads(), *board.GetTracks()) if t.GetNetname() == net]
        check(objects and connected(board, objects[0]) == {t.m_Uuid.AsString() for t in objects},
              f'Неполная связность дорожек или площадок {net}')
    load = {(f'R{i}', '2') for i in range(500, 524)}
    load.update({('C674', '1'), ('C675', '1'), ('C676', '1'), ('U33', '3'), ('U33', '5')})
    check({key for key, (_, n) in pads.items() if n == VTT} == load, 'Состав DDR_VTT')
    pull = board.FindFootprintByReference('R525').FindPadByNumber('2')
    ids = connected(board, pull)
    check(pull.GetNetname() == 'GND' and any(v.m_Uuid.AsString() in ids for v in board.GetTracks()
          if v.GetNetname() == 'GND' and hasattr(v, 'GetDrillValue')), 'Возврат R525')
    rows, legs = [], {}
    for net, term in terms.items():
        check(pads[term][1] == net, f'{net} {term}')
        parts = {r: (ball, pos) for (r, ball), (pos, n) in pads.items() if n == net and r != term[0]}
        check(set(parts) == {'U1', 'U2', 'U3'} and sum(n == net for pos, n in pads.values()) == 4, net)
        ball = parts['U1'][0]
        signal = net.replace('[', '').replace(']', '').replace('CK_', 'CK').replace('RESET_B', 'DRST_B')
        function = 'PS_' + signal + '_502'
        check(all(pinmap[ball] == function for pinmap in amd.values()), f'AMD CLG400 {ball} {function}')
        points = [parts[r][1] for r in ('U1', 'U2', 'U3')]
        taps = [edges[p][0] for p in points]
        check(set(taps) <= set(vias[net]) and len(vias[net]) == (4 if net in CA else 3), net)
        # На сквозном переходе все сигнальные слои образуют один узел.
        def node(layer, p):
            return ('via' if p in vias[net] else layer, p)
        adj = defaultdict(list)
        for layer, p, q, width in traces[net]:
            check(width == 130000, f'Ширина {net}')
            a, b = node(layer, p), node(layer, q)
            adj[a].append((b, layer))
            adj[b].append((a, layer))
        for p, tap in zip(points, taps):
            pad = ('F.Cu', p)
            end = ('via', tap)
            check(adj.pop(pad) == [(end, 'F.Cu')], f'Выход {net} {p}')
            adj[end].remove((pad, 'F.Cu'))
        prev = None
        here = ('via', taps[0])
        finish = ('B.Cu', pads[term][0])
        passed, lengths, layers = [], [0., 0., 0.], [set(), set(), set()]
        while True:
            if here[0] == 'via':
                passed.append(here[1])
            nxt = [(v, l) for v, l in adj.pop(here) if v != prev]
            if here == finish:
                check(not nxt and not adj, f'Остаток цепи у {term}')
                break
            check(len(nxt) == 1, f'Ветвь или обрыв {net} у {here}')
            prev = here
            here, layer = nxt[0]
            idx = min(len(passed)-1, 2)
            lengths[idx] += math.dist(prev[1], here[1])
            layers[idx].add(layer)
        check(passed[:3] == taps and sorted(passed) == sorted(vias[net]), f'Порядок Fly-by {net}')
        check(len(layers[0]) == len(layers[1]) == 1, f'Смена слоя в пролёте {net}')
        tails = [math.dist(p, t) for p, t in zip(points, taps)]
        lengths[0] += tails[0]
        if net != RESET:
            check(lengths[0] <= 134.62 and 8.89 <= lengths[1] <= 19.05 and
                  lengths[2] <= 25.4 and sum(lengths) <= 217.17, f'Проекция UG933 {net}')
        lay = ['+'.join(sorted(s)) for s in layers]
        legs[net] = lengths, lay
        nearby = [min(math.dist(p, g) for g in vias['GND']) for p in passed]
        check(max(nearby) <= 2., f"Удалённый переход GND у {net}")
        if len(nearby) == 3:
            nearby.append(None)
        rows.append([net, ball, function, parts['U2'][0], parts['U3'][0], '.'.join(term), *lay,
                     *lengths, *tails[1:], lengths[0]+tails[1], sum(lengths[:2])+tails[2], nearby])
    p, lp = legs[CLOCK[0]]
    n, ln = legs[CLOCK[1]]
    check(lp == ln == ['In2.Cu', 'In5.Cu', 'B.Cu'] and
          all(abs(a-b) < .00001 for a, b in zip(p, n)), 'Геометрия CK')
    with (out / 'flyby.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(('net U1_pin AMD_010_020 U2_pin U3_pin end TL0_layer TL1_layer TL2_layers '
                         'TL0_mm TL1_mm TL2_mm U2_tap_mm U3_tap_mm to_U2_mm to_U3_mm '
                         'delta_U2_vs_CK_mm delta_U3_vs_CK_mm '
                         'gnd_U1_mm gnd_U2_mm gnd_U3_mm gnd_term_mm').split())
        for row in rows:
            diffs = [row[i]-rows[len(CA)][i] for i in (-3, -2)] if row[0] != RESET else [None, None]
            data = row[9:-1] + diffs + row[-1]
            writer.writerow(row[:9] + [f'{v:.6f}' if v is not None else '' for v in data])
    print('Максимум до ближайшего перехода GND около R500–R523, мм',
          round(max(r[-1][3] for r in rows[:len(CA)]), 3))
    print('PASS — все 27 путей U1 → U2 → U3, обе карты AMD, контакты R500–R525 и DDR_VTT.')
    for j in (0, 1, 2):
        data = [legs[n][0][j] for n in CA]
        print(f'TL{j} — CA {min(data):.3f}…{max(data):.3f} мм, CK {p[j]:.3f} мм в плоскости.')
    print('OPEN — задержки корпусов, вертикальных переходов и линий, допуск ±10 пс и импеданс.')
    return bus
