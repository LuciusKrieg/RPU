#!/usr/bin/env python3
"""Статическая модель меди шин USB по совмещённым заливкам и фактическим переходам."""
import csv
import sys
from port_limits import budget, EXTRA
import numpy as np
import pcbnew as k
from scipy import sparse
from scipy.sparse.linalg import spsolve
from ddr_plane_dc import ROOT, mesh, plane_ports

SHEET = 1.724e-8 / 18e-6  # Ом на квадрат при 20 °C
LINK = .0005  # Ом между двумя слоями, оценка


def region(board, names, net):
    zones = {z.GetZoneName(): z for z in board.Zones()}
    poly = k.SHAPE_POLY_SET()
    points = set()
    for name in names:
        z = zones[name]
        assert z.GetNetname() == net and z.IsFilled()
        layer = z.GetFirstLayer()
        poly.BooleanAdd(z.GetFilledPolysList(layer))
        for t in board.GetTracks():
            if isinstance(t, k.PCB_VIA) and t.GetNetname() == net and z.HitTestFilledArea(layer, t.GetPosition()):
                points.add((t.GetPosition().x / 1e6, t.GetPosition().y / 1e6))
    poly.Fracture()
    assert poly.OutlineCount() == 1 and not poly.HoleCount(0)
    ring = poly.Outline(0)
    xy = np.array([(ring.CPoint(i).x,ring.CPoint(i).y) for i in range(ring.PointCount())])/1e6
    return xy, points


def evaluate(board, net, names, source, loads, pitch):
    """Порты на заданном слое. Если у нагрузки несколько точек, ток делится поровну."""
    regions = [region(board, group, net) for group in names]
    _, pins = plane_ports(board,names[0][0],net,source,loads)
    layers = {ref: i for ref,(i,amps) in loads.items()}
    layers[source] = 0
    blocks, nodes, links = [], {}, []
    for i,(xy,points) in enumerate(regions):
        ports = {ref: pins[ref] & points for ref,j in layers.items() if i == j}
        if i:
            ports['left'] = regions[i-1][1] & points
            assert len(ports['left']) >= 2
        if i+1 < len(regions):
            ports['right'] = regions[i+1][1] & points
        assert all(ports.values())
        lap, ids = mesh(xy,ports,pitch)
        offset = sum(m.shape[0] for m in blocks)
        if i:
            links.append((nodes['right'], ids['left']+offset))
        nodes.update({ref: index+offset for ref,index in ids.items()})
        blocks.append(lap)
    matrix = sparse.block_diag(blocks, format='csr')
    for u,v in links:
        g = sparse.coo_matrix((np.full(len(u), SHEET/LINK), (u,v)), shape=matrix.shape)
        matrix += sparse.csgraph.laplacian(g+g.T).tocsr()
    current = np.zeros(matrix.shape[0])
    for ref,(_,amps) in loads.items():
        np.add.at(current, nodes[ref], amps/len(nodes[ref]))
    free = np.ones_like(current, dtype=bool)
    free[nodes[source]] = False
    volts = np.zeros_like(current)
    volts[free] = spsolve(matrix[free][:,free], current[free]*SHEET)
    residual = matrix @ volts / SHEET - current
    assert np.max(abs(residual[free])) < 1e-8 and abs(residual[~free].sum()+current.sum()) < 1e-7
    for ref,(layer,amps) in loads.items():
        drop = volts[nodes[ref]]*1e3
        yield [net,pitch,source,len(nodes[source]),ref,len(nodes[ref]),round(amps,6),
               round(drop.min(),4),round(drop.max(),4)]


def main():
    board = k.LoadBoard(str(ROOT/'hardware/RPU-1.kicad_pcb'))
    peak, = [r for r in budget() if r['mode']=='combined_peak']
    # Распределение 60 мА на тактирование и коммутатор условное. Ток U6 — остаток бюджета.
    usb = {'U4':(0,.13+EXTRA), 'U5':(1,.13), 'U8':(1,.25+EXTRA), 'U51':(0,.004), 'U52':(0,.004),
           'U9':(0,.015), 'Y1':(0,.015), 'Y2':(1,.015), 'Y3':(0,.015)}
    assert abs(sum(i for _,i in usb.values()) - float(peak['U35_A'])) < 1e-7
    vin = {r:(layer,float(peak[r+'_A'])*v/(5*.87)) for r,layer,v in
           [('U34',0,1.2),('U35',0,3.35),('U37',1,1.8)]}
    vin['U6'] = (2,float(peak['U24_A'])-sum(i for _,i in vin.values()))
    assert vin['U6'][1] > 0
    debug = {r: usb.pop(r) for r in ('U4', 'U51', 'U52', 'Y3')}
    fifo = {'U8': usb.pop('U8')}
    usb['U55'] = (0, fifo['U8'][1])
    usb['U57'] = (0, sum(i for _, i in debug.values()))
    vin['U56'] = vin.pop('U6')
    models = [
        ('+3V3_P1', [['P1-USB-L3'], ['P1-USB-L6']], 'U55', fifo),
        ('+5V_P2', [['P2-PHY-L6']], 'U56', {'U6': (0, vin['U56'][1])}),
        ('+3V3_P3', [['P3-DBG-L3']], 'U57', debug),
        ('+1V2_USB_HUB',[['USB-Hub-L4']],'L30',{'U5':(0,float(peak['U34_A']))}),
        ('+3V3_USB',[['USB-logic-L3','USB-control-L3'],['USB-logic-L6']],'L31',usb),
        ('+5V_USB_PROTECTED',[['USB5-source-L4','USB5-North-L4'],['USB5-south-L3'],['USB5-sense-L6']],'L21',vin)]
    writer = csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow('net pitch_mm source source_vias load load_vias load_A drop_min_mV drop_max_mV'.split())
    for model in models:
        for step in (.15,.10):
            writer.writerows(evaluate(board,*model,step))


if __name__ == '__main__':
    main()
