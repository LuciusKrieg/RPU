"""Полная связность ветвей USB, регуляторов и общей готовности. Вызов из validate_fanout."""
import csv
from collections import defaultdict

import pcbnew as k

from validate_aon_reset import name, uid, POWER
from validate_common_io import check
from validate_flyby import connected, plane_anchors

VIN = '+5V_USB_PROTECTED'
HUB = '+1V2_USB_HUB'
USB = '+3V3_USB'


def usb_power(board, out, zones, amd):
    planes = {VIN: 'USB5-source-L4', HUB: 'USB-Hub-L4', USB: 'USB-control-L3', 'GND': 'GND-L2'}
    exact = {
        VIN: 'C317.1 C613.1 C614.1 C615.1 C616.1 C679.1 C680.1 C684.1 C685.1 C690.1 C691.1 '
             'C336.1 U54.3 U54.6 L21.2 R107.1 R111.1 R200.1 R408.1 R436.1 R446.1 U34.10 U34.11 U34.12 U35.10 '
             'U35.11 U35.12 U37.10 U37.11 U37.12 U6.21 U7.5',
        HUB: 'C302.1 C303.1 C304.1 C305.1 C306.1 C307.1 C308.1 C309.1 C314.1 C677.1 C678.1 '
             'L30.2 R434.1 U34.14 U5.5 U5.12 U5.15 U5.21 U5.28 U5.33 U5.43 U5.49',
        USB: 'C310.1 C311.1 C312.1 C313.1 C315.1 C325.1 C326.1 C327.1 C328.1 C329.1 C330.1 C331.1 '
             'C332.1 C333.1 C334.1 C335.1 C406.1 C407.1 C408.1 C409.1 C422.1 C423.1 C424.1 C682.1 '
             'C683.1 C920.1 C922.1 L31.2 R105.2 R109.1 R114.1 R115.1 R307.1 R308.1 R310.1 R311.1 '
             'R437.1 R621.2 R623.2 R636.1 R637.1 R638.1 R639.1 U35.14 U4.4 U4.9 U4.20 U4.31 U4.42 '
             'U4.50 U4.56 U5.16 U5.24 U5.25 U5.31 U5.44 U5.55 U51.1 U51.2 U51.7 U51.16 U52.1 U52.16 '
             'U8.20 U8.24 U8.28 U8.38 U9.6 U54.5 Y1.1 Y1.4 Y2.1 Y2.4 Y3.1 Y3.4',
        POWER+'PG_SYS': 'R441.2 U33.9 U35.4 U36.3',
        POWER+'PG_HUB': 'R436.2 U34.4 U35.13',
        POWER+'PG_IO': 'R427.2 U29.4 U30.4 U31.4 U32.4 U33.7 U34.13 U37.13',
        POWER+'U34_FB': 'R434.2 R435.1 U34.5', POWER+'U34_SS': 'C681.1 U34.9',
        POWER+'U35_FB': 'R437.2 R438.1 U35.5', POWER+'U35_SS': 'C686.1 U35.9',
        'Net-(L30-Pad1)': 'L30.1 U34.1 U34.2 U34.3', 'Net-(L31-Pad1)': 'L31.1 U35.1 U35.2 U35.3',
    }
    from validate_port_control import LOADS, MOVED, P1, P2, P3, VALUES
    planes.update({P1: 'P1-USB-L3', P2: 'P2-PHY-L6', P3: 'P3-DBG-L3'})
    for n, extra in [(USB, 'U55.1 U57.1 C337.1 C341.1'), (VIN, 'U56.1 C339.1')]:
        exact[n] = ' '.join(p for p in exact[n].split() if p not in MOVED) + ' ' + extra
    for n, source in [(P1, 'U55.6 U58.5'), (P2, 'U56.6'), (P3, 'U57.6')]:
        exact[n] = LOADS[n] + ' ' + source
    exact[P3] = exact[P3].replace("Y3.1 Y3.4", "U59.8")
    refs = {p.split('.')[0] for n in [VIN, HUB, USB, P1, P2, P3] for p in exact[n].split()}
    refs.update(VALUES)
    refs.update(['R201', 'C425'])
    refs.update('C301 R101 R106 R108 R435 R438 U33 U36 C681 C686'.split())
    pads, tracks = defaultdict(list), defaultdict(list)
    for p in board.GetPads():
        if p.GetNumber() and (p.GetNetname() != 'GND' or p.GetParentFootprint().GetReference() in refs):
            pads[p.GetNetname()].append(p)
    for t in board.GetTracks():
        tracks[t.GetNetname()].append(t)
    for part, balls in amd.items():
        check(balls['C7'] == 'PS_POR_B_500' and balls['B10'] == 'PS_SRST_B_501', part)
    for r in ['U34','U35']:
        fp = board.FindFootprintByReference(r)
        check(fp.GetValue() == 'TPS62130ARGTR', r)
        check({p.GetNumber() for p in fp.Pads() if p.GetNetname() == 'GND'} == {'6','7','8','15','16','17'}, r)
    rows = []
    nets = set(exact) | set(planes)
    planar = {n for n in exact if n.endswith(('_FB','_SS')) or n.startswith('Net-')}
    for n in sorted(nets):
        pp = pads[n]
        if n in exact:
            check(sorted(exact[n].split()) == sorted(map(name, pp)), n)
        objects = tracks[n] + pp
        check(pp and tracks[n], n)
        if n not in planes:
            check(connected(board, pp[0]) == set(map(uid, objects)), f'Обрыв {n}')
            if n in planar:
                check(all(t.GetLayer() == k.B_Cu and not isinstance(t, k.PCB_VIA) for t in tracks[n]), n)
        else:
            anchors = plane_anchors(board, zones[planes[n]], tracks[n])
            todo = {uid(t): t for t in objects}
            while todo:
                t = next(iter(todo.values()))
                group = connected(board,t)
                check(group & anchors, f'Обрыв {n} у {t.GetPosition()}')
                for i in group:
                    todo.pop(i,None)
        for p in pp:
            v = p.GetPosition()
            rows.append((n,name(p),v.x/1e6,v.y/1e6,planes.get(n,'tracks')))
    with (out / 'usb.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['net','contact','x_mm','y_mm','connection'])
        writer.writerows(sorted(rows))
    count = ', '.join(f'{n} {len(pads[n])}' for n in (VIN, HUB, USB, P1, P2, P3))
    print(f'PASS — {len(rows)} площадок в {len(nets)} цепях. {count}. PG_IO, PG_HUB и PG_SYS.')
    return nets, planar
