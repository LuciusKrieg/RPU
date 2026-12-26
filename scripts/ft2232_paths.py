#!/usr/bin/env python3
"""Расстояния по оси меди. Контакты с площадками берутся в концах отрезков."""
import csv
import math
import sys
from collections import defaultdict
from pathlib import Path

import pcbnew as k

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tests'))
from validate_debug import PORTS
from validate_fifo import name, table


def branch(tracks, pads, holes, start, end, header=None):
    """Дерево одной цепи. Ветвь может приходить в середину отрезка."""
    edges = defaultdict(dict)
    terminals = {}
    points = defaultdict(set)
    for layer, a, b in tracks:
        points[layer].update((a, b))

    def link(a, b, d):
        edges[a][b] = edges[b][a] = d

    for layer, a, b in tracks:
        length = math.dist(a, b)
        on_line = sorted((math.dist(a, p), p) for p in points[layer]
                         if abs(math.dist(a, p)+math.dist(b, p)-length)<1e-8)
        for (_, p), (_, q) in zip(on_line, on_line[1:]):
            link((layer, p), (layer, q), math.dist(p, q))
    for p in holes:
        nodes = [(l, p) for l in points if p in points[l]]
        assert len(nodes)>=2, (start, p, nodes)
        for node in nodes[1:]:
            link(nodes[0], node, 0)
    for pin in (start, end, header):
        if not pin:
            continue
        pad = pads[pin]
        dist, node = min((math.dist(k.ToMM(pad.GetPosition()), p), (l, p))
                         for l in points if pad.IsOnLayer(l) for p in points[l])
        assert dist<.04, (pin, dist)
        terminals[pin] = node
    source = terminals[start]
    parent = {source: None}
    length = {source: 0.}
    todo = [source]
    while todo:
        here = todo.pop()
        for nxt, d in edges[here].items():
            if nxt==parent[here]:
                continue
            assert nxt not in parent, (start, nxt)
            parent[nxt] = here
            length[nxt] = length[here]+d
            todo.append(nxt)
    assert len(parent)==len(edges), (start, len(parent), len(edges))
    path = set()
    point = terminals[end]
    while point:
        path.add(point)
        point = parent[point]
    stub = 0.
    if header:
        point = terminals[header]
        while point not in path:
            stub += edges[point][parent[point]]
            point = parent[point]
    return length[terminals[end]], stub


def main(out):
    board = k.LoadBoard(str(ROOT/'hardware/RPU-1.kicad_pcb'))
    pads = {name(p):p for p in board.GetPads() if p.GetNumber()}
    traces, holes = defaultdict(list), defaultdict(list)
    for t in board.GetTracks():
        if isinstance(t, k.PCB_VIA):
            holes[t.GetNetname()].append(k.ToMM(t.GetPosition()))
        else:
            traces[t.GetNetname()].append((t.GetLayer(), k.ToMM(t.GetStart()), k.ToMM(t.GetEnd())))
    data = []
    for i, (n, ball, _, head, direction, ft, jp, a, b, _) in enumerate(PORTS):
        r, j = 'R'+str(624+i), 'JP'+str(jp)
        u, y = 'U4.'+str(ft), 'U1.'+ball
        mid = [(j+'.2', a), (b, r+'.1')] if direction=='input' else [(j+'.2', r+'.1'), (r+'.2', a)]
        pairs = [(u, j+'.1'), *mid, (r+'.2' if direction=='input' else b, y)]
        lengths = []
        for src, dst in pairs:
            net = pads[src].GetNetname()
            assert net==pads[dst].GetNetname()
            d, stub = branch(traces[net], pads, holes[net], src, dst, head if net==n else None)
            lengths.append(d)
        assert net==n==pads[head].GetNetname()
        data.append((n, u, y, head, *(round(x, 5) for x in [*lengths, sum(lengths), stub])))
    table(out/'ft2232-paths.csv', 'net FTDI Zynq header part1_mm part2_mm part3_mm part4_mm main_mm header_stub_mm', data)
    with (out/'ft2232.csv').open() as f:
        nets = [row['net'] for row in csv.DictReader(f)]
    returns = [(n, *p, round(min(math.dist(p,q) for q in holes['GND']), 5)) for n in nets for p in holes[n]]
    table(out/'ft2232-returns.csv', 'net x_mm y_mm nearest_GND_mm', sorted(returns))
    print(f'PASS — шесть путей U4–U1. Переходов у сигналов {len(returns)}, до ближайшего GND до {max(r[-1] for r in returns)} мм.')


if __name__ == '__main__':
    main(Path(sys.argv[1]))
