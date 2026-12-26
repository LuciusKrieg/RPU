#!/usr/bin/env python3
"""Изменения зазоров на этапах до и после FIFO. Единицы измерения — мм."""
import csv
import gzip
import math
import sys
import tempfile
from collections import defaultdict
from pathlib import Path
import pcbnew as k

ROOT = Path(__file__).resolve().parents[1]


def write(folder, filename, header, rows):
    with (folder/filename).open('w',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(header.split())
        writer.writerows(sorted(rows))


def distance(p,a,b):
    # При отсутствии пересечений минимум достигается хотя бы на одном из четырёх концов.
    x,y = b[0]-a[0], b[1]-a[1]
    t = max(0,min(1,((p[0]-a[0])*x+(p[1]-a[1])*y)/(x*x+y*y)))
    return math.hypot(p[0]-a[0]-t*x,p[1]-a[1]-t*y)


def main(out):
    pcb = k.LoadBoard(str(ROOT/'hardware/RPU-1.kicad_pcb'))
    with tempfile.TemporaryDirectory() as d:
        path = Path(d)/'before.kicad_pcb'
        path.write_bytes(gzip.decompress((ROOT/'docs/validation/fifo/before.kicad_pcb.gz').read_bytes()))
        old = k.LoadBoard(str(path))
    old_ids = {t.m_Uuid.AsString() for t in old.GetTracks()}
    layers = defaultdict(list)
    vias = []
    for t in pcb.GetTracks():
        if isinstance(t,k.PCB_VIA):
            if t.m_Uuid.AsString() in old_ids:
                vias.append(t)
        else:
            layers[t.GetLayerName()].append((t.GetNetname(),k.ToMM(t.GetStart()),
                                            k.ToMM(t.GetEnd()),t.GetWidth()/2e6))
    changes = []
    before = {z.GetZoneName():z for z in old.Zones()}
    for z in pcb.Zones():
        if z.GetIsRuleArea():
            continue
        name = z.GetZoneName()
        prior = before[name].GetFilledPolysList(z.GetFirstLayer()) if name in before else None
        current = z.GetFilledPolysList(z.GetFirstLayer())
        for v in vias:
            pos = v.GetPosition()
            if v.GetNetname()==z.GetNetname() or not current.Collide(pos,420000):
                continue
            def gap(poly):
                if poly is None:
                    return math.inf  # Новая заливка, прежнего зазора нет.
                return (math.sqrt(poly.SquaredDistance(pos))-v.GetDrillValue()/2)/1e6
            new = gap(current)
            if new<.254 and new<gap(prior)-.001:
                changes.append((round(new,6),name,v.GetNetname(),*k.ToMM(pos),round(gap(prior),6)))
    write(out,'fifo-old-drills.csv','gap_mm zone net x_mm y_mm before_mm',changes)
    rows = []
    for layer,items in layers.items():
        for i,(net,a,b,r) in enumerate(items):
            if not net.startswith('FIFO_'):
                continue
            for j,(other,p,q,s) in enumerate(items):
                if net==other or (j<i and other.startswith('FIFO_')):
                    continue
                if any(min(u,v)>max(w,x)+.6 or min(w,x)>max(u,v)+.6 for u,v,w,x in zip(a,b,p,q)):
                    continue
                gap = min(distance(p,a,b),distance(q,a,b),distance(a,p,q),distance(b,p,q))-r-s
                if gap<.127-1e-8:
                    rows.append((round(gap,7),layer,net,other,*a,*b,*p,*q))
    write(out,'fifo-spacing.csv','gap_mm layer net other x1 y1 x2 y2 x3 y3 x4 y4',rows)
    assert all(v[0]>=.2032 for v in changes) and all(v[0]>=.1016 for v in rows)
    print(f'OPEN — прежние сверления с уменьшением зазора более 1 мкм ниже 10 mil — {len(changes)}.')
    print(f'OPEN — пары отрезков с FIFO ближе 5 mil — {len(rows)}, минимум {min(rows)[0]} мм.')


if __name__=='__main__':
    main(Path(sys.argv[1]))
