#!/usr/bin/env python3
"""Предварительные Z0 и время распространения. Только медь платы, без моделей выводов."""
import csv
import math
import sys
from pathlib import Path

import pcbnew as k
from usb2_impedance import impedance

# 10 слоёв PCBWay Regular, 1,6 мм, 1 oz. Толщины PP после прессования, мкм.
STACKS = {1:(92.5, 175), 2:(85.5, 161), 3:(105.5, 147)}
LAYERS = {'F.Cu':0,'In2.Cu':2,'In3.Cu':3,'In5.Cu':5,'In7.Cu':7,'B.Cu':9}


def depths(outer, inner):
    z = [0.]
    for h in (outer,130,inner,130,inner,130,inner,130,outer):
        z.append(z[-1]+(h+35)/1000)
    return z


def main(out):
    board = k.LoadBoard(str(Path(__file__).resolve().parents[1]/'hardware/RPU-1.kicad_pcb'))
    dt = {}
    with (out/'fifo-impedance.csv').open('w',newline='') as stream:
        writer = csv.writer(stream,lineterminator='\n')
        writer.writerow('profile w_um reference_um foil_um opposite_plane mesh_um Z0_ohm ps_mm'.split())
        for label,h,cover in [('outer',85.5,False),('inner',130,False),
                              ('inner_both',130,True),('L6_open_L7',161,False)]:
            dk = (4.74,4.6) if h==161 else (4.6,4.74)
            for mesh in (5,2.5):
                z,dt[label] = impedance(130,None,h,35,label!='outer',cover,15,mesh,dk)
                writer.writerow((label,130,h,35,int(cover),mesh,round(z,3),round(dt[label],5)))
    with (out/'fifo.csv').open() as f:
        nets = list(csv.DictReader(f))
    routes = routes_by_layer(board, nets, depths(*STACKS[2]), dt)
    clock = routes['FIFO_CLK'][1]
    with (out/'fifo-delay.csv').open('w',newline='') as stream:
        writer = csv.writer(stream,lineterminator='\n')
        writer.writerow('net xy_mm z_mm flight_ps delta_CLK_ps'.split())
        for net in nets:
            n = net['net']
            depth,delay = routes[n]
            writer.writerow((n,net['main_mm'],round(depth,5),round(delay,3),round(delay-clock,3)))

    # Одинаковая геометрия, для сравнения по одной опорной плоскости на слой.
    with (out/'fifo-stacks.csv').open('w',newline='') as stream:
        writer = csv.writer(stream,lineterminator='\n')
        writer.writerow('regular outer_um inner_pp_um outer_ohm L6_ohm clk_ps first_ps last_ps '
                        'lead_min_ps lead_max_ps spread_ps'.split())
        for num,(outer,inner) in STACKS.items():
            zo,to = impedance(130,None,outer,35,pitch=2.5)
            zi,ti = impedance(130,None,inner,35,True,False,15,2.5,(4.74,4.6))
            values = routes_by_layer(board,nets,depths(outer,inner),dict(dt,outer=to,L6_open_L7=ti))
            if num == 2:
                assert values == routes
            clk = values.pop('FIFO_CLK')[1]
            times = [t for _,t in values.values()]
            low,high = min(times),max(times)
            writer.writerow([num,outer,inner,*(round(x,3) for x in
                             (zo,zi,clk,low,high,low-clk,high-clk,high-low))])


def routes_by_layer(board, nets, z, dt):
    routes = {}
    tracks = list(board.GetTracks())
    for net in nets:
        n = net['net']
        items = [t for t in tracks if t.GetNetname()==n]
        segments = {(t.GetLayerName(), k.ToMM(t.GetStart())):t for t in items if not isinstance(t,k.PCB_VIA)}
        vias = {k.ToMM(t.GetPosition()) for t in items if isinstance(t,k.PCB_VIA)}
        point = k.ToMM(board.FindFootprintByReference('U1').FindPadByNumber(net['U1']).GetPosition())
        layer,depth,delay,planar = 0,0.,0.,0.
        while True:
            choices = [(l,p) for l,p in segments if p==point and (point in vias or LAYERS[l]==layer)]
            if not choices:
                break
            key, = choices
            t = segments.pop(key)
            target = LAYERS[key[0]]
            depth += abs(z[target]-z[layer])
            layer = target
            profile = 'outer' if layer in (0,9) else 'L6_open_L7' if layer==5 else 'inner'
            planar += t.GetLength()/1e6
            delay += t.GetLength()/1e6*dt[profile]
            point = k.ToMM(t.GetEnd())
        assert layer==0 and abs(planar-float(net['main_mm']))<1e-5
        # Однородная линия в диэлектрике для участка по высоте. Без ответвлений и площадок.
        delay += depth*math.sqrt(4.6)/.299792458
        routes[n] = (depth,delay)
    return routes


if __name__=='__main__':
    main(Path(sys.argv[1]))
