#!/usr/bin/env python3
"""Лист 15. Проверка цепей по экспорту KiCad, картам AMD и чертежам TI и JST."""
import argparse
import csv
import xml.etree.ElementTree as ET
from pathlib import Path

from validate_common_io import check
from validate_rf_digital import HW, VIO, check_lands, package, rows
from sexpr import get, load

SHEET = '/15_Synchronization/'
CONFIG = '+3V3_CONFIG'
# J7, цепь, шар, имя функции в CLG400, направление относительно U1, канал U50.
PORTS = [
    (1, 'PPS_IN', 'R14', 'IO_L6N_T0_VREF_34', 'input', 1),
    (3, 'PPS_OUT', 'W14', 'IO_L8P_T1_34', 'output', 2),
    (5, 'TRIGGER_IN', 'Y16', 'IO_L7P_T1_34', 'input', 4),
    (7, 'TRIGGER_OUT', 'Y17', 'IO_L7N_T1_34', 'output', 5),
]
# SCES381O рис. 4-1, SCES880D табл. 4-1, SLVSBO7O табл. 4-2.
DEVICES = {
    'U48': ('SN74LVC2G17DBVR', 'TI_DBV0006A', '1A GND 2A 2Y VCC 1Y'),
    'U49': ('SN74AXC2T45DCTR', 'TI_DCT0008A', 'VCCA A1 A2 GND DIR B2 B1 VCCB'),
    'U50': ('TPD4E05U06DQAR', 'TI_DQA0010A', 'D1+ D1- GND D2+ D2- NC NC GND NC NC'),
    'J7': ('BM08B-SRSS-TB', 'JST_SH_BM08B-SRSS-TB_1x08-1MP_P1.00mm_Vertical',
           'PPS_IN GND PPS_OUT GND TRIG_IN GND TRIG_OUT GND MOUNT'),
}


def footprints():
    # Размеры в мм, начало координат в центре корпуса. У DQA контакты 3 и 8 шире.
    for ref, count, x, pitch, w, h in [('U48', 6, 1.3, .95, 1.1, .6),
                                       ('U49', 8, 1.9, .65, 1.1, .4),
                                       ('U50', 10, .4175, .5, .565, .2)]:
        expected = []
        for i in range(count // 2):
            y = round((i - (count // 2 - 1) / 2) * pitch, 5)
            height = .4 if ref == 'U50' and i == 2 else h
            expected.extend([(str(1+i), -x, y, w, height), (str(count-i), x, y, w, height)])
        yield 'RPU_Sync:' + DEVICES[ref][1], expected
    contacts = [(str(i), i-4.5, 1.325, .6, 1.55) for i in range(1, 9)]
    yield 'RPU_Sync:' + DEVICES['J7'][1], contacts + [('MP', x, -1.2, 1.2, 1.8) for x in (-4.8, 4.8)]
    for name, x, w in [('Panasonic_ERJ2R_1005', .5125, .475), ('TDK_C1005_Reflow', .4, .4)]:
        yield 'RPU_Passive:' + name, [('1', -x, 0, w, .5), ('2', x, 0, w, .5)]


def check_parts(comps, functions):
    expected = {}
    for ref, (mpn, land, pins) in DEVICES.items():
        expected[ref] = (mpn, 'RPU_Sync:'+land, mpn)
        numbers = ['MP' if name == 'MOUNT' else str(i) for i, name in enumerate(pins.split(), 1)]
        check({k: v for k, v in functions.items() if k.startswith(ref+'.')} ==
              {ref+'.'+n: v for n, v in zip(numbers, pins.split())}, 'Назначения '+ref)
    for i, (value, code) in enumerate([('10k', '1002'), ('1k', '1001'), ('33R', '33R0'),
                                       ('1k', '1001'), ('330R', '3300'), ('47k', '4702')]):
        for n in (600+2*i, 601+2*i):
            expected[f'R{n}'] = (value+' 1%', 'RPU_Passive:Panasonic_ERJ2R_1005', 'ERJ2RKF'+code+'X')
    for n in range(910, 913):
        expected[f'C{n}'] = ('100nF', 'RPU_Passive:TDK_C1005_Reflow', 'C1005X7R1C104M050BC')
    data = rows(HW/'bom/sync15.csv')
    refs = {r for r, c in comps.items() if c.find('sheetpath').get('names') == SHEET}
    check(len(data) == 19 and {r['reference'] for r in data} == refs == expected.keys(), 'Состав 15')
    for row in data:
        ref = row['reference']
        comp = comps[ref]
        check((row['value'], row['footprint'], row['candidate']) == expected[ref] ==
              (comp.findtext('value'), comp.findtext('footprint'),
               comp.findtext('fields/field[@name="MPN_candidate"]')), 'BOM '+ref)
        check(row['XC7Z010'] == row['XC7Z020'] == 'FIT' and
              comp.find('property[@name="dnp"]') is None, 'Комплектация '+ref)
    for land, pads in footprints():
        lib, name = land.split(':')
        fp = load(HW/'libraries/footprints'/(lib+'.pretty')/(name+'.kicad_mod'))
        actual = []
        for pad in get(fp, 'pad'):
            check(pad[2] == 'smd' and set(get(pad, 'layers')[0][1:]) ==
                  {'F.Cu', 'F.Mask', 'F.Paste'}, 'Слои '+land)
            at = get(pad, 'at')[0]
            check(len(at) == 3 or float(at[3]) == 0, 'Поворот '+land)
            actual.append((pad[1], *map(float, at[1:3]), *map(float, get(pad, 'size')[0][1:])))
        check(sorted(actual) == sorted(pads), 'Площадки '+land)


def validate(xml, output=None):
    root = ET.parse(xml)
    comps = {c.get('ref'): c for c in root.findall('components/comp')}
    pins, nets, functions = {}, {}, {}
    for net in root.findall('nets/net'):
        name = net.get('name')
        for node in net:
            key = node.get('ref')+'.'+node.get('pin')
            check(key not in pins, 'Повтор '+key)
            pins[key] = name
            nets.setdefault(name, set()).add(key)
            functions[key] = node.get('pinfunction')
    check_parts(comps, functions)

    def circuit(members, name=None):
        keys = members.split()
        name = name or pins[keys[0]]
        check(nets.get(name) == set(keys), f'{name} / {members}')

    circuit('U1.P14 U43.H5 R577.1', 'RF_SYNC_IN')
    for name, members in [
        (VIO, 'U48.5 U49.1 U49.5 C910.1 C911.1'),
        (CONFIG, 'U49.8 C912.1'),
        ('GND', 'J7.2 J7.4 J7.6 J7.8 U48.2 U49.4 U50.3 U50.8 U1.U13 '
                'C910.2 C911.2 C912.2 R600.2 R601.2 R606.2 R607.2 R610.2 R611.2'),
    ]:
        check(set(members.split()) <= nets[name], 'Питание / '+name)
    for key in ('J7.MP', 'U50.6', 'U50.7', 'U50.9', 'U50.10'):
        check(pins[key].startswith('unconnected-') and nets[pins[key]] == {key}, key)
    for i in range(2):
        circuit(f'R{602+i}.2 U48.{1+2*i}')
        circuit(f'R{604+i}.1 U48.{6-2*i}')
        circuit(f'R{608+i}.1 U49.{7-i}')

    maps = [package(part) for part in ('010', '020')]
    check_lands(comps['U1'], set(maps[0]))
    sheet = load(HW/'schematics/15_Synchronization.kicad_sch')
    ports = {x[1]: get(x, 'shape')[0][1] for x in get(sheet, 'hierarchical_label')}
    report = []
    for pin, net, ball, function, direction, esd in PORTS:
        check(all(m[ball][1] == function and m[ball][3] == '34' and m[ball][6] == 'HR'
                  for m in maps) and functions['U1.'+ball] == function, 'AMD '+ball)
        check(ports[net] == ('output' if direction == 'input' else 'input'), 'Порт 15 / '+net)
        i = (pin-1)//4
        if direction == 'input':
            pl = f'R{604+i}.2'
            external = f'R{600+i}.1 R{602+i}.1'
        else:
            pl = f'R{606+i}.1 U49.{2+i}'
            external = f'R{608+i}.2 R{610+i}.1'
        cable = SHEET + net.replace('TRIGGER', 'TRIG') + '_3V3'
        circuit(f'J7.{pin} U50.{esd} '+external, cable)
        circuit(f'U1.{ball} '+pl, net)
        report.append([pin, pin+1, cable, esd, net, direction, ball, *[m[ball][1] for m in maps],
                       'HR34', VIO, pl])
    if output:
        with output.open('w', newline='') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            writer.writerow(['J7', 'J7_GND', 'net_3V3', 'U50', 'net_PL', 'direction_U1', 'ball',
                             'XC7Z010', 'XC7Z020', 'bank', 'VCCO', 'PL_endpoints'])
            writer.writerows(report)
    print('PASS 15 — четыре цепи J7 ↔ PL на обеих CLG400, питание, ESD, отдельный RF_SYNC_IN.')
    print('PASS 15 — 19 позиций BOM, назначения TI и JST, шесть посадочных мест.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--netlist', type=Path, required=True)
    parser.add_argument('--csv', type=Path)
    args = parser.parse_args()
    validate(args.netlist, args.csv)
