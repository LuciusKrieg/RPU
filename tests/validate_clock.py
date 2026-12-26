"""Проверка опоры U43 по XML KiCad, картам AMD и чертежам производителей."""
import argparse
import csv
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from validate_common_io import check, pinout

ROOT = Path(__file__).resolve().parents[1]
HW = ROOT / 'hardware'
sys.path.insert(0, str(ROOT / 'scripts'))
from sexpr import get, load

# Нумерация по ECS-TXO-2016 и таблицам назначения контактов TI.
DEVICES = {
    'Y6': ('ECS-TXO-2016-18-400-TR', 'RPU_Clock:ECS_TXO_2016', 'OE GND OUT VDD'),
    'U45': ('TPS7A2018PDBVR', 'RPU_Power:TI_DBV0005A', 'IN GND EN NC OUT'),
    'U46': ('SN74LVC1G06DBVR', 'RPU_Power:TI_DBV0005A', 'NC A GND Y VCC'),
    'U47': ('TMUX136RSER', 'RPU_Clock:TI_RSE0010A', 'A1 A2 B1 B2 GND ~{EN} COM2 COM1 SEL VCC'),
}


def footprints():
    # Размеры и центры площадок в мм, вид сверху, порядок по номерам.
    dbv = [(-1.3, y, 1.1, .6) for y in (-.95, 0, .95)] + [(1.3, y, 1.1, .6) for y in (.95, -.95)]
    ecs = [(-.65, .5, .8, .7), (.65, .5, .8, .7), (.65, -.5, .8, .7), (-.65, -.5, .8, .7)]
    rse = [(-.675, -.75, .55, .25), (-.675, -.25, .55, .2), (-.675, .25, .55, .2),
           (-.675, .75, .55, .25), (0, .9, .3, .6), (.675, .75, .55, .25),
           (.675, .25, .55, .2), (.675, -.25, .55, .2), (.675, -.75, .55, .25), (0, -.9, .3, .6)]
    for ref, expected in [('U45', dbv), ('U46', dbv), ('Y6', ecs), ('U47', rse)]:
        lib, part = DEVICES[ref][1].split(':')
        mod = load(HW / 'libraries/footprints' / (lib + '.pretty') / (part + '.kicad_mod'))
        pads = get(mod, 'pad')
        check(len(pads) == len(expected), ref)
        if lib == 'RPU_Clock':
            check(float(get(mod, 'solder_mask_margin')[0][1]) == .05, ref)
        for i, pad in enumerate(sorted(pads, key=lambda p: int(p[1])), 1):
            at = get(pad, 'at')[0]
            check(pad[1] == str(i) and set(get(pad, 'layers')[0][1:]) == {'F.Cu', 'F.Mask', 'F.Paste'}, ref)
            dimensions = list(map(float, get(pad, 'size')[0][1:]))
            if len(at) == 4 and float(at[3]) % 180 == 90:
                dimensions.reverse()
            xywh = tuple(map(float, at[1:3])) + tuple(dimensions)
            check(xywh == expected[i-1], f'{ref}.{i} {xywh}')
            if ref == 'U47':
                r = min(dimensions) * float(get(pad, 'roundrect_rratio')[0][1])
                check(math.isclose(r, .05, abs_tol=1e-6), f'Радиус {ref}.{i}')


def validate(xml):
    tree = ET.parse(xml)
    comps = {c.get('ref'): c for c in tree.findall('./components/comp')}
    nets, pins, nodes = {}, {}, {}
    for net in tree.findall('./nets/net'):
        name = net.get('name').removeprefix('/09_Clocking/')
        check(name not in nets, name)
        nets[name] = set()
        for node in net.findall('node'):
            key = node.get('ref') + '.' + node.get('pin')
            check(key not in pins, key)
            nets[name].add(key)
            pins[key], nodes[key] = name, node

    with (HW / 'bom/clock09.csv').open() as stream:
        bom = list(csv.DictReader(stream))
    expected = {**{ref: d[0] for ref, d in DEVICES.items()}, 'TP50': 'EXT_REF_IN', 'TP51': 'GND'}
    for start, k, values in [
        (580, 'R', ['1k 1%', '1k 1%', '33R 1%', '56.2R 1%', '820R 1%', '820R 1%'] + ['49.9R 1%'] * 3),
        (890, 'C', ['4.7uF 10V'] * 2 + ['100nF'] * 3 + ['1nF C0G', '15pF 1% C0G', '8.2pF 1% C0G']),
    ]:
        expected.update({k + str(i): v for i, v in enumerate(values, start)})
    check(len(bom) == len(expected) and {r['reference'] for r in bom} == set(expected), 'BOM 09')
    for row in bom:
        ref = row['reference']
        check(comps[ref].findtext('value') == row['value'] == expected[ref], ref)
        check(comps[ref].findtext('footprint') == row['footprint'], ref)
    for ref, (_, fp, names) in DEVICES.items():
        check(comps[ref].findtext('footprint') == fp, ref)
        for i, name in enumerate(names.split(), 1):
            pin = f'{ref}.{i}'
            check(nodes[pin].get('pinfunction') == name, pin)

    for name, members in {
        'PS_CLK': 'U1.E7 Y5.3',
        'REF_SELECT': 'U1.Y14 R580.1 U46.2',
        'CLK_INT_EN': 'R581.2 U46.4 U47.9 Y6.1',
        'CLK_VDD_1V8': 'C891.1 C892.1 R581.1 R584.1 U45.5 Y6.4',
        'CLK_XO': 'R582.1 Y6.3',
        'CLK_INT': 'R582.2 U47.3',
        'EXT_REF_IN': 'TP50.1 R583.1 C895.1',
        'CLK_EXT': 'C895.2 R584.2 R585.1 U47.1',
        'CLK_MUX': 'U47.8 C896.1',
        'RF_REF_CLK': 'C896.2 C897.1 U43.M12',
        'CLK_TERM2': 'U47.2 R586.1',
        'CLK_TERM4': 'U47.4 R587.1',
        'CLK_TERM7': 'U47.7 R588.1',
    }.items():
        check(nets.get(name) == set(members.split()), f'{name} {nets.get(name)}')
    for name, members in {
        '+1V3_RF_A': 'U45.3 U38.1',
        '+1V8_PL_IO': 'U46.5 C893.1 U43.H12',
        '+3V3_CONFIG': 'U45.1 U47.10 C890.1 C894.1',
        'GND': ('U45.2 U46.3 U47.5 U47.6 U1.U13 Y6.2 R580.2 R583.2 R585.2 R586.2 R587.2 '
                'R588.2 C890.2 C891.2 C892.2 C893.2 C894.2 C897.2 TP51.1'),
    }.items():
        check(set(members.split()) <= nets[name], f'{name} {set(members.split()) - nets[name]}')
    for pin in ('U43.M11', 'U45.4', 'U46.1'):
        check(pins[pin].startswith('unconnected-') and nets[pins[pin]] == {pin}
              and 'no_connect' in nodes[pin].get('pintype'), pin)
    check(nodes['U43.M11'].get('pinfunction') == 'XTALP'
          and nodes['U43.M12'].get('pinfunction') == 'XTALN', 'U43E')
    check(pinout('010')['Y14'] == pinout('020')['Y14'] == nodes['U1.Y14'].get('pinfunction')
          == 'IO_L8N_T1_34', 'Y14')
    check(comps['C658'].findtext('value') == '3.3n' and pins['C658.1'] == pins['U30.9'], 'U30 SS/TR')
    footprints()
    print('PASS 09 — 23 компонента, U43E, Y14 обеих CLG400, PS_CLK, питание, выбор и обе ветви 40 МГц.')
    print('PASS 09 — номера, координаты и размеры площадок ECS, TI DBV0005A и RSE0010A.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--netlist', required=True, type=Path)
    validate(parser.parse_args().netlist)
