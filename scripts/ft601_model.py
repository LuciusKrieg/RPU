#!/usr/bin/env python3
"""Чувствительность FT_CORE и внешней нагрузки Y4. Без модели кристалла FT601Q."""
import argparse
import csv
import math
from pathlib import Path

import numpy as np
import pcbnew as k
from scipy import sparse
from scipy.sparse.linalg import spsolve
from ddr_plane_dc import contour, mesh, ROOT
from usb2_impedance import impedance

CORE = '/10_USB/10A_FIFO/FT_CORE'
RHO = 1.724e-8  # Ом·м, медь при 20 °C
F, B = k.F_Cu, k.B_Cu


def dc(board, pitch, inner):
    """Сетка L4 и резисторы наружных отрезков и стволов. Возврат GND идеальный."""
    area = contour(board,'FT-core-L4',CORE)
    zone = next(z for z in board.Zones() if z.GetZoneName()=='FT-core-L4')
    paths = [t for t in board.GetTracks() if t.GetNetname()==CORE]
    holes = [t for t in paths if isinstance(t,k.PCB_VIA)]
    taps = sorted(k.ToMM(t.GetPosition()) for t in holes
                  if zone.HitTestFilledArea(k.In3_Cu,t.GetPosition()))
    lap, ids = mesh(area,{'core':taps},pitch)
    size = lap.shape[0]
    indexes = {}
    edges = []

    def node(layer, p):
        return indexes.setdefault((layer,p),size+len(indexes))

    for t in paths:
        if isinstance(t,k.PCB_VIA):
            continue
        a,b = (k.ToMM(p) for p in (t.GetStart(),t.GetEnd()))
        r = RHO / 35e-6 * math.dist(a,b) / k.ToMM(t.GetWidth())
        edges.append((node(t.GetLayer(),a),node(t.GetLayer(),b),1/r))
    # Оценка по средней окружности стенки и номинальной толщине гальваники 18 мкм.
    r_mm = RHO * 1e-3 / (math.pi * .20e-3 * 18e-6)
    for via in holes:
        p = k.ToMM(via.GetPosition())
        top, bottom = node(F,p),node(B,p)
        if p in taps:
            center = ids['core'][taps.index(p)]
            edges += [(top,center,1/(.48*r_mm)),(bottom,center,1/(1.12*r_mm))]
        else:
            edges.append((top,bottom,1/(1.60*r_mm)))
    fp = board.FindFootprintByReference('U8')
    pins = {int(p.GetNumber()):indexes[F,k.ToMM(p.GetPosition())] for p in fp.Pads() if p.GetNetname()==CORE}
    assert sorted(pins)==[2,3,30,33,39,48] and len(taps)==5
    source = pins.pop(39)
    a,b,c = zip(*edges)
    size += len(indexes)
    links = sparse.coo_matrix((c,(a,b)),shape=(size,size))
    plane = sparse.block_diag([lap*(inner*1e-6/RHO),sparse.csr_matrix((len(indexes),)*2)])
    matrix = (plane+sparse.csgraph.laplacian(links+links.T)).tocsr()
    free = np.arange(size)!=source
    loads = np.zeros((size,1+len(pins)))
    for i, index in enumerate(pins.values(),1):
        loads[index,0] = .100/len(pins)
        loads[index,i] = .100
    v = np.zeros_like(loads)
    v[free] = spsolve(matrix[free][:,free],loads[free])
    error = matrix@v-loads
    assert np.max(abs(error[free]))<1e-8 and np.max(abs(error[source]+.100))<1e-8
    for i,key in enumerate(['equal', *pins]):
        yield [pitch,inner,key,100,*[round(v[j,i]*1000,5) for j in pins.values()]]


def crystal(board):
    """Ёмкость площадок над плоскостью и коротких отрезков вне площадок, в пФ."""
    z,dt = impedance(145,None,85.5,35,pitch=2.5)
    result = []
    for pin in ('21','22'):
        net = board.FindFootprintByReference('U8').FindPadByNumber(pin).GetNetname()
        pads = [p for p in board.GetPads() if p.GetNetname()==net]
        assert len(pads)==3
        area = sum(p.GetSize().x*p.GetSize().y for p in pads)/1e12
        # Прямоугольные площадки, краевые поля и взаимная связь не учтены.
        cap = 8.8541878128e-12*4.45*area*1e-6/85.5e-6*1e12
        exposed = 0.
        for t in board.GetTracks():
            if t.GetNetname()!=net:
                continue
            assert t.GetLayer()==k.F_Cu and t.GetWidth()==145000
            a,b = k.ToMM(t.GetStart()),k.ToMM(t.GetEnd())
            length = math.dist(a,b)
            count = math.ceil(length/.005)
            for i in range(count):
                p = k.VECTOR2I(*(round(1e6*(x+(y-x)*(i+.5)/count)) for x,y in zip(a,b)))
                if not any(pad.GetBoundingBox().Contains(p) for pad in pads):
                    exposed += length/count
        result.append((net,area,cap,exposed,exposed*dt/z,cap+exposed*dt/z))
    return result


def report(out):
    board = k.LoadBoard(str(ROOT/'hardware/RPU-1.kicad_pcb'))
    with (out/'ft-core-dc.csv').open('w',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow('mesh_mm L4_um load_at total_mA U8_2_mV U8_3_mV U8_30_mV U8_33_mV U8_48_mV'.split())
        for pitch in (.10,.05):
            for inner in (18,35):
                writer.writerows(dc(board,pitch,inner))
    sides = crystal(board)
    with (out/'ft-quartz.csv').open('w',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow('net area_mm2 pad_pF trace_mm trace_pF pcb_pF'.split())
        for net,*row in sides:
            writer.writerow([net,*[round(x,4) for x in row]])
    with (out/'ft-load.csv').open('w',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow('external_each_pF assumed_extra_each_pF series_load_pF'.split())
        for external in (27,30,33):
            for extra in (1,3,5):
                a,b = [x[-1]+external+extra for x in sides]
                writer.writerow([external,extra,round(a*b/(a+b),4)])


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    report(parser.parse_args().folder)
