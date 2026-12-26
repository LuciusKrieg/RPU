"""Физическая связность входа PD, дежурного питания и сброса. Запуск из validate_fanout."""
import csv
import gzip
import math
import tempfile
from collections import defaultdict
from pathlib import Path

import pcbnew as k

from validate_common_io import check
from validate_flyby import connected, plane_anchors
from validate_root import PROJECT, get, load

USB = '/10_USB/'
PD = USB + '10B_PD/'
POWER = '/13_Power_Management/'
AON, MIO = '+3V3_AON', '+3V3_MIO'


def preserve_zynq(now, board, out, stage='aon-reset', segments=2870, vias=958):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'before.kicad_pcb'
        path.write_bytes(gzip.decompress((PROJECT/'docs/validation'/stage/'before.kicad_pcb.gz').read_bytes()))
        old = load(path)
    from validate_hub_control import preserved_nets
    preserved_nets(old, now)
    for kind, count in [('footprint',608), ('segment',segments), ('via',vias)]:
        items = {get(t,'uuid')[0][1]:t for t in get(now,kind)}
        prev = get(old,kind)
        check(len(prev) == count and all(items.get(get(t,'uuid')[0][1]) == t for t in prev), kind)
    def zone(z):
        return [v for v in z if not (isinstance(v, list) and v[0] == 'filled_polygon')]
    zones = {get(z,'uuid')[0][1]:zone(z) for z in get(now,'zone')}
    for z in get(old,'zone'):
        check(zones[get(z,'uuid')[0][1]] == zone(z), 'Изменён исходный контур полигона')
    print(f'PASS — на этапе {stage} все 608 позиций, {segments} отрезков, {vias} переходов и контуры полигонов сохранены.')


def uid(item):
    return item.m_Uuid.AsString()


def drill_review(board, out, previous):
    """Пары с зазором меньше 10 mil, у которых сверление или отрезок появились на этом этапе."""
    def xy(v):
        return v.x/1e6, v.y/1e6

    holes = [(t.GetNetname(), *xy(t.GetPosition()), t.GetDrillValue()/2e6, uid(t) not in previous)
             for t in board.GetTracks() if isinstance(t, k.PCB_VIA)]
    rows = []
    for t in board.GetTracks():
        if isinstance(t, k.PCB_VIA) or not t.GetLayerName().startswith('In'):
            continue
        x0,y0 = xy(t.GetStart())
        x1,y1 = xy(t.GetEnd())
        dx,dy = x1-x0,y1-y0
        new,net = uid(t) not in previous, t.GetNetname()
        xmin,xmax = min(x0,x1)-1, max(x0,x1)+1
        ymin,ymax = min(y0,y1)-1, max(y0,y1)+1
        for other,x,y,r,new_hole in holes:
            if net == other or not (new or new_hole) or not (xmin < x < xmax and ymin < y < ymax):
                continue
            u = max(0, min(1, ((x-x0)*dx + (y-y0)*dy)/(dx*dx + dy*dy)))
            gap = math.hypot(x-x0-u*dx, y-y0-u*dy) - t.GetWidth()/2e6 - r
            if gap < .254 - 1e-9:
                rows.append((round(gap,6),t.GetLayerName(),net,other,x,y,x0,y0,x1,y1,new,new_hole))
    with (out / 'drill-review.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow('gap_mm layer track_net via_net via_x via_y start_x start_y end_x end_y new_track new_via'.split())
        writer.writerows(sorted(rows))
    if not rows:
        print("PASS — у новых пар переход–отрезок на внутренних слоях нет зазоров менее 10 mil.")
    else:
        print(f'OPEN — для DFM PCBWay пар переход–отрезок с зазором менее 10 mil на этом этапе {len(rows)}, минимум {min(rows)[0]} мм.')


def name(pad):
    return pad.GetParentFootprint().GetReference() + '.' + pad.GetNumber()


def standby(board, out, zones, amd):
    pads, tracks = defaultdict(list), defaultdict(list)
    for p in board.GetPads():
        if p.GetNumber():
            pads[p.GetNetname()].append(p)
    for t in board.GetTracks():
        tracks[t.GetNetname()].append(t)
    for part, balls in amd.items():
        check(balls['C7'] == 'PS_POR_B_500' and balls['B10'] == 'PS_SRST_B_501', part)
    exact = {
        'PS_POR_B': 'U1.C7 U36.1 R442.2 TP40.1 U40.3',
        'PS_SRST_B': 'U1.B10 R443.2 TP41.1',
        'Net-(U36-CT)': 'U36.4 R452.1',
        POWER+'PS_MON': 'U36.5 R439.2 R440.1',
        POWER+'PG_SYS': 'R441.2 U33.9 U35.4 U36.3',
        POWER+'RUN_15': 'U20.3 U21.1 U21.6 U22.4 R400.2 U23.3 U24.3',
        POWER+'UV_MON': 'U21.3 R401.2 R402.1', POWER+'OV_MON': 'U21.4 R403.2 R404.1',
        POWER+'AON_DLY': 'U20.7 C602.1',
        'PDO2_N': 'U10.20 R309.2 U22.2 TP35.1',
        PD+'PDO3_N': 'U10.14 R310.2 TP36.1',
        PD+'PD_RST': 'U10.6 R302.1 TP33.1', PD+'PD_ALERT_N': 'U10.19 R311.2 TP32.1',
        PD+'PD_SCL': 'U10.7 TP30.1', PD+'PD_SDA': 'U10.8 TP31.1',
        PD+'LOAD_DIS': 'U10.9 R306.2', PD+'VBUS_MON': 'U10.18 R301.2',
        PD+'REG12': 'U10.21 C502.1', PD+'REG27': 'U10.23 C503.1',
        PD+'SNK_EN_N': 'U10.16 R304.2',
        PD+'PMOS_GATE': 'R303.2 Q1.4 Q2.4 R304.1 R305.1',
        PD+'PMOS_SRC': 'R303.1 Q1.1 Q1.2 Q1.3 Q2.1 Q2.2 Q2.3',
        'Net-(C500-Pad1)': 'R300.2 C500.1 R301.1', 'Net-(C504-Pad1)': 'R305.2 C504.1',
        USB+'USB_CC1': 'J3.A5 U10.1 U10.2 D1.1', USB+'USB_CC2': 'J3.B5 U10.4 U10.5 D1.2',
        USB+'SS_SEL': 'U10.17 R307.2 U9.9', USB+'SS_OE_N': 'U10.11 R308.2 U9.2',
        AON: 'U20.1 U21.5 U22.5 U36.6 U42.6 C601.1 C603.1 C604.1 C687.1 C883.1 R309.1 R400.1 R449.1 R452.2',
        'VBUS_USB_IN': 'J3.A4 J3.A9 J3.B4 J3.B9 Q1.5 Q1.5 Q1.5 D2.1 U10.24 C501.1 R300.1 C300.1'
    }
    for net, expected in exact.items():
        check(sorted(expected.split()) == sorted(map(name,pads[net])), net)
    planes = {AON:'Standby-east-L8', 'VBUS_USB_IN':'VBUS-input-L4', PD+'PMOS_SRC':'PMOS-source-L6',
              '+3V3_USB':'USB-control-L3', 'GND':'GND-L2', MIO:'Zynq-MIO-L3', 'PD_VSNK':'PD-input-L3'}
    partial = {
        '+3V3_USB': 'C422.1 C423.1 C424.1 R307.1 R308.1 R310.1 R311.1 U9.6 L31.2 C682.1 C683.1',
        MIO: 'R442.1 R443.1',
        'GND': ('J3.A1 J3.A12 J3.B1 J3.B12 TP34.1 TP42.1 D1.3 D2.2 D3.2 U9.5 U9.11 U9.20 U9.21 '
                'U10.10 U10.12 U10.13 U10.22 U10.25 U20.4 U20.9 U21.2 U22.3 U36.2 U42.2 '
                'R302.2 R402.2 R404.2 R440.2 C300.2 C422.2 C423.2 C424.2 C500.2 C501.2 C502.2 '
                'C503.2 C600.2 C601.2 C602.2 C603.2 C604.2 C682.2 C683.2 C687.2 C883.2')}
    rows = []
    nets = set(exact) | set(planes)
    for net in sorted(nets):
        pp = pads[net]
        if net in partial:
            required = set(partial[net].split())
            pp = [p for p in pp if name(p) in required]
            check(set(map(name, pp)) == required, net)
        objects = tracks[net] + pp
        check(pp and tracks[net], f'Нет дорожек {net}')
        if net not in planes:
            check(connected(board, pp[0]) == set(map(uid,objects)), f'Обрыв {net}')
        else:
            zone = zones[planes[net]]
            layer = zone.GetFirstLayer()
            check(zone.GetNetname() == net and zone.IsFilled()
                  and zone.GetFilledPolysList(layer).OutlineCount() == 1, planes[net])
            anchors = plane_anchors(board, zone, tracks[net])
            # Вторая область MIO и три соединяющих перехода проверены в distribution().
            if net == MIO:
                objects = pp
            todo = {uid(t):t for t in objects}
            while todo:
                t = next(iter(todo.values()))
                group = connected(board,t)
                check(group & anchors, f'Обрыв {net} у {t.GetPosition()}')
                for i in group:
                    todo.pop(i,None)
        for p in pp:
            pos = p.GetPosition()
            rows.append((net,name(p),pos.x/1e6,pos.y/1e6,planes.get(net,'tracks')))
    check(len(rows) == 192 and len(nets) == 34, 'Состав проверяемого узла')
    with (out / 'standby.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['net','contact','x_mm','y_mm','connection'])
        writer.writerows(sorted(rows))
    direct = {PD+'REG12', PD+'REG27', PD+'SNK_EN_N', POWER+'AON_DLY', 'Net-(C500-Pad1)', 'PS_SRST_B'}
    check(all(t.GetLayer() == k.F_Cu for t in tracks['PS_SRST_B']), 'Слой SRST')
    print(f'PASS — PD, AON 14/14, U36, PS_POR_B 5/5, PS_SRST_B 3/3, всего {len(rows)} площадок на {len(nets)} цепях.')
    return nets, direct
