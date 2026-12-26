#!/usr/bin/env python3
"""Статическая модель отдельных заполненных полигонов. Результат в CSV, без оценки динамики."""
import csv
import sys
import pcbnew as k

from ddr_plane_dc import ROOT, contour, plane_ports, solve_plane


def main():
    with (ROOT / 'docs/validation/power/budget.csv').open() as f:
        peak, = [r for r in csv.DictReader(f) if r['mode'] == 'combined_peak']
    outputs = {'U25': 1., 'U26': 1., 'U28': 1.8, 'U29': 3.3, 'U30': 3.3, 'U31': 1.8, 'U32': 1.35}
    inputs = {r: v*float(peak[r+'_A']) / (.87*5.) for r,v in outputs.items()}
    if abs(sum(inputs.values()) - float(peak['U23_A'])) > .0001:
        raise ValueError('Изменился расчёт нагрузки U23')
    models = [
        ('Zynq-PL-L7', '+1V0_PL', 'L23', {'U1': float(peak['U26_A'])}, (.1, .05)),
        ('Zynq-PS-L6', '+1V0_PS', 'L22', {'U1': float(peak['U25_A'])}, (.1, .05)),
        ('SYS5-DDR-L7', '/13_Power_Management/SYS_5V', 'L20', inputs, (.15, .1))]
    layout = k.LoadBoard(str(ROOT / 'hardware/RPU-1.kicad_pcb'))
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow('zone pitch_mm source source_vias load load_vias load_A drop_min_mV drop_max_mV'.split())
    for zone, net, source, loads, steps in models:
        xy, ports = plane_ports(layout, zone, net, source, loads)
        if any(not v for v in ports.values()) or sum(map(len, ports.values())) != len(set.union(*ports.values())):
            raise ValueError(ports)
        bridge = None
        if zone == 'Zynq-PS-L6':
            name = 'Zynq-PS-bridge-L4'
            z, = [z for z in layout.Zones() if z.GetZoneName() == name]
            links = {(t.GetPosition().x / 1e6, t.GetPosition().y / 1e6)
                     for t in layout.GetTracks() if isinstance(t, k.PCB_VIA) and t.GetNetname() == net
                     and z.HitTestFilledArea(z.GetFirstLayer(), t.GetPosition())}
            if len(links) != 8:
                raise ValueError(links)
            ports['bridge'] = links
            # Условно 0,5 мОм на каждый переход L4–L6. Стек и металлизация ещё не утверждены.
            bridge = (contour(layout, name, net), links, .0005)
        for step in steps:
            if bridge:
                base, index = solve_plane(xy, ports, step, source, loads)
                writer.writerow([zone+'-only', step, source, len(ports[source]), 'U1', len(index['U1']),
                                 loads['U1'], round(base[index['U1']].min()*1e3, 4),
                                 round(base[index['U1']].max()*1e3, 4)])
            volts, terminals = solve_plane(xy, ports, step, source, loads, bridge)
            for ref, amps in loads.items():
                drops = volts[terminals[ref]]*1e3
                writer.writerow([zone, step, source, len(ports[source]), ref, len(drops),
                                 round(amps, 5), round(drops.min(), 4), round(drops.max(), 4)])


if __name__ == '__main__':
    main()
