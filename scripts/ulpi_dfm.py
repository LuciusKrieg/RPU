#!/usr/bin/env python3
"""Расстояния от новой меди до прежних сверлений и соседних дорожек."""
import gzip
import math
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

import pcbnew as k
from fifo_dfm import ROOT, distance, write


def main(out, stage='ulpi'):
    board = k.LoadBoard(str(ROOT/'hardware/RPU-1.kicad_pcb'))
    with tempfile.TemporaryDirectory() as d:
        path = Path(d)/'before.kicad_pcb'
        path.write_bytes(gzip.decompress((ROOT/'docs/validation'/stage/'before.kicad_pcb.gz').read_bytes()))
        old = k.LoadBoard(str(path))
    original = {t.m_Uuid.AsString() for t in old.GetTracks()}
    layers = defaultdict(list)
    vias = []
    for t in board.GetTracks():
        changed = t.m_Uuid.AsString() not in original
        if isinstance(t,k.PCB_VIA):
            if not changed:
                vias.append(t)
        else:
            layers[t.GetLayerName()].append((t.GetNetname(),k.ToMM(t.GetStart()),
                                            k.ToMM(t.GetEnd()),t.GetWidth()/2e6,changed))
    before = {z.GetZoneName():z for z in old.Zones()}
    reductions = []
    for z in board.Zones():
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
                reductions.append((round(new,6),name,v.GetNetname(),*k.ToMM(pos),round(gap(prior),6)))
    write(out,stage+'-old-drills.csv','gap_mm zone net x_mm y_mm before_mm',reductions)
    rows = []
    for layer,items in layers.items():
        for i,(net,a,b,r,new) in enumerate(items):
            if not new:
                continue
            for j,(other,p,q,s,changed) in enumerate(items):
                if net==other or (j<i and changed):
                    continue
                if any(min(u,v)>max(w,x)+.6 or min(w,x)>max(u,v)+.6 for u,v,w,x in zip(a,b,p,q)):
                    continue
                gap = min(distance(p,a,b),distance(q,a,b),distance(a,p,q),distance(b,p,q))-r-s
                if gap<.127-1e-8:
                    rows.append((round(gap,7),layer,net,other,*a,*b,*p,*q))
    write(out,stage+'-spacing.csv','gap_mm layer net other x1 y1 x2 y2 x3 y3 x4 y4',rows)
    assert not reductions and all(v[0]>=.1016 for v in rows)
    print('PASS — нет уменьшений более 1 мкм ниже 10 mil от сохранённых сверлений до полигонов.')
    if rows:
        print(f'OPEN — зазоры между участками разных цепей ниже 5 mil. Пар {len(rows)}, минимум {min(rows)[0]} мм.')


if __name__=='__main__':
    main(Path(sys.argv[1]), *sys.argv[2:])
