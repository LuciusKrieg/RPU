#!/usr/bin/env python3
"""Приближённое падение напряжения в одном полигоне L7. Вывод CSV в stdout."""
import csv
import sys
from pathlib import Path

import numpy as np
import pcbnew as k
from scipy import ndimage, sparse
from scipy.sparse.linalg import spsolve

ROOT = Path(__file__).resolve().parents[1]
# Сценарий combined_peak. Распределение тока по ИС и выводам условное.
LOADS = {'U1': .30, 'U2': .60, 'U3': .60, 'U33': .45, 'R432': .0015}
NET = '+1V35_DDR'


def contour(board, zone_name, net):
    zone, = [z for z in board.Zones() if z.GetZoneName() == zone_name]
    poly = zone.GetFilledPolysList(zone.GetFirstLayer())
    if zone.GetNetname() != net or poly.OutlineCount() != 1 or poly.HoleCount(0):
        raise ValueError('Ожидается единый заполненный контур с вырезами в виде разрезов')
    ring = poly.Outline(0)
    xy = np.array([(ring.CPoint(i).x, ring.CPoint(i).y) for i in range(ring.PointCount())]) / 1e6
    return xy


def plane_ports(board, zone_name, net, source, loads):
    xy = contour(board, zone_name, net)
    board.BuildConnectivity()
    ports = {r: set() for r in [source, *loads]}
    # Доходим по внешней меди до переходов, без соединения через полигон.
    for ref, points in ports.items():
        pads = [p for p in board.FindFootprintByReference(ref).Pads() if p.GetNetname() == net]
        visited = set()
        while pads:
            p = pads.pop()
            uid = p.m_Uuid.AsString()
            if uid in visited:
                continue
            visited.add(uid)
            if p.Type() == k.PCB_VIA_T:
                pos = p.GetPosition()
                points.add((pos.x / 1e6, pos.y / 1e6))
            pads.extend(board.GetConnectivity().GetConnectedTracks(p))
            pads.extend(board.GetConnectivity().GetConnectedPads(p))
    return xy, ports


def geometry(board):
    xy, ports = plane_ports(board, 'DDR-VDDQ-L7', NET, 'L29', LOADS)
    counts = {r: len(v) for r, v in ports.items()}
    if counts != {'L29': 4, 'U1': 10, 'U2': 18, 'U3': 18, 'U33': 2, 'R432': 1}:
        raise ValueError(counts)
    return xy, ports


def raster(xy, pitch):
    """Пересечение фактического контура с горизонталями через центры ячеек."""
    origin = xy.min(axis=0) - pitch
    width, height = np.ceil((xy.max(axis=0)-origin)/pitch).astype(int) + 1
    x, y = ((xy - origin)/pitch).T
    u, v = np.roll(x, 1), np.roll(y, 1)
    mask = np.zeros((height, width), dtype=bool)
    for row in range(height):
        i = (y > row + .5) != (v > row + .5)
        cuts = x[i] + (row+.5-y[i])*(u[i]-x[i])/(v[i]-y[i])
        for a, b in np.ceil(np.sort(cuts)-.5).astype(int).reshape(-1, 2):
            mask[row, a:b] = True
    # Отсечь мелкие фрагменты, потерявшие связь при дискретизации контура.
    labels, _ = ndimage.label(mask)
    return labels == (1 + np.argmax(np.bincount(labels.ravel())[1:])), origin


def mesh(xy, ports, pitch):
    mask, origin = raster(xy, pitch)
    ids = np.full(mask.shape, -1, dtype=int)
    ids[mask] = np.arange(mask.sum())
    terminals = {}
    for ref, pins in ports.items():
        # Идеальный контакт в центре каждого перехода. Ствол и наружные дорожки не моделируются.
        cols, rows = np.floor((np.array(sorted(pins)) - origin)/pitch).astype(int).T
        terminals[ref] = ids[rows, cols]
        if (terminals[ref] < 0).any():
            raise ValueError(f'{ref} вне меди')
    a = np.r_[ids[1:].ravel(), ids[:, 1:].ravel()]
    b = np.r_[ids[:-1].ravel(), ids[:, :-1].ravel()]
    ok = (a >= 0) & (b >= 0)
    edge = sparse.coo_matrix((np.ones(ok.sum()), (a[ok], b[ok])), shape=(mask.sum(),)*2)
    lap = sparse.csgraph.laplacian(edge + edge.T).tocsr()
    return lap, terminals


def solve_plane(xy, ports, pitch, source, loads, bridge=None):
    ohm_sq = 1.724e-8 / 18e-6  # Медь 18 мкм, 20 °C
    lap, terminals = mesh(xy, ports, pitch)
    if bridge:
        ring, links, resistance = bridge
        other, taps = mesh(ring, {'bridge': links}, pitch)
        i = terminals['bridge']
        j = lap.shape[0] + taps['bridge']
        lap = sparse.block_diag([lap, other], format='csr')
        edge = sparse.coo_matrix((np.full(len(i), ohm_sq / resistance), (i, j)), shape=lap.shape)
        lap += sparse.csgraph.laplacian(edge + edge.T).tocsr()
    current = np.zeros(lap.shape[0])
    for ref, amps in loads.items():
        current[terminals[ref]] = amps / len(terminals[ref])
    # Все переходы источника считаем эквипотенциальными.
    free = np.ones(lap.shape[0], bool)
    free[terminals[source]] = False
    volts = np.zeros_like(current)
    volts[free] = spsolve(lap[free][:, free], current[free]*ohm_sq)
    residual = lap @ volts / ohm_sq - current
    if np.max(abs(residual[free])) > 1e-8 or abs(residual[~free].sum() + sum(loads.values())) > 1e-7:
        raise ValueError('Нарушен баланс тока')
    return volts, terminals


def estimate(xy, ports, pitch):
    volts, terminals = solve_plane(xy, ports, pitch, 'L29', LOADS)
    tap = volts[terminals['R432'][0]]
    for ref, pts in terminals.items():
        drops = volts[pts]*1000
        err = .5 * np.max(abs(drops-1000*tap))
        yield [pitch, ref, len(pts), *[round(v, 4) for v in (drops.min(), drops.max(), err)]]


if __name__ == '__main__':
    with (ROOT / 'docs/validation/power/budget.csv').open() as f:
        peak, = [r for r in csv.DictReader(f) if r['mode'] == 'combined_peak']
        if abs(sum(LOADS.values()) - float(peak['U32_A'])) > 1e-6:
            raise ValueError('Изменился расчётный ток U32')
    layout = k.LoadBoard(str(ROOT / 'hardware/RPU-1.kicad_pcb'))
    model = geometry(layout)
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['pitch_mm', 'ref', 'vias', 'drop_min_mV', 'drop_max_mV', 'abs_half_delta_to_R432_max_mV'])
    for step in (.1, .05):
        writer.writerows(estimate(*model, step))
