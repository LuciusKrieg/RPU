#!/usr/bin/env python3
"""Лист 07. Проверка свежего XML KiCad, таблицы шаров, BOM и геометрии площадок."""
import argparse
import csv
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from validate_common_io import check

HW = Path(__file__).resolve().parents[1] / 'hardware'
sys.path.insert(0, str(HW.parent / 'scripts'))
from sexpr import get, load

SHEET = '/07_AD9364_RF/'
SMA = 'SMA-J-P-H-ST-EM1'
TCM = 'MiniCircuits_PL364'
FEED = '+1V3_RF_D'


def rows(path):
    with (HW / path).open(encoding='utf-8') as stream:
        return list(csv.DictReader(stream))


def lands():
    # Вид с лицевой стороны, размеры в мм. У SMA четыре лапки с одним номером 2.
    spec = {
        TCM: [(str(i), x, y, .762, 1.651, 'F')
              for y, pins in [(-1.5875, (1, 2, 3)), (1.5875, (6, 5, 4))]
              for x, i in zip((-1.27, 0, 1.27), pins, strict=True)],
        SMA: [('1', 0, -1.90, 1.27, 3.60, 'F')] +
             [('2', x, -2.10, 1.35, 4.20, side) for x in (-2.825, 2.825) for side in 'FB'],
    }
    for name, gap, width, height in [('Coilcraft_0402HP', .51, .36, .66),
                                     ('Coilcraft_0402DF', .635, .36, .66),
                                     ('TDK_C1005_Soft', .40, .40, .50)]:
        dx = round((width + gap) / 2, 5)
        spec[name] = [('1', -dx, 0, width, height, 'F'), ('2', dx, 0, width, height, 'F')]
    for name, expected in spec.items():
        fp = load(HW / 'libraries/footprints/RPU_RF.pretty' / (name + '.kicad_mod'))
        actual = []
        for pad in get(fp, 'pad'):
            layers = set(get(pad, 'layers')[0][1:])
            side = 'F' if 'F.Cu' in layers else 'B'
            required = {side + '.Cu', side + '.Mask'}
            if name != SMA:
                required.add('F.Paste')
            check(layers == required and pad[2:4] == ['smd', 'rect'], name + ' / слои')
            dims = get(pad, 'at')[0][1:] + get(pad, 'size')[0][1:]
            actual.append((pad[1], *map(float, dims), side))
        check(sorted(actual) == sorted(expected), name + ' / площадки')


def parts(tree):
    comps = {c.get('ref'): c for c in tree.findall('./components/comp')
             if c.find('sheetpath').get('names') == SHEET and c.get('ref') != 'U43'}
    bom = rows('bom/rf07.csv')
    check(len(bom) == len(comps) == 17 and set(comps) == {p['reference'] for p in bom}, 'BOM 07')
    for p in bom:
        ref = p['reference']
        comp = comps[ref]
        mpn = comp.findtext('./fields/field[@name="MPN"]', '')
        check(mpn == p['manufacturer_part'] and comp.findtext('value') == p['value']
              and comp.findtext('footprint') == p['footprint'], ref + ' / BOM')
        check(comp.find('./property[@name="dnp"]') is None, ref + ' / DNP')
    for refs, value, mpn, fp in [
        ('J5 J6', SMA, SMA, SMA), ('T1', 'TCM2-33WX+', 'TCM2-33WX+', TCM),
        ('T2', 'TCM1-63AX+', 'TCM1-63AX+', TCM),
        ('C900 C901 C902 C903', '330pF', 'C1005C0G1H331J050BE', 'TDK_C1005_Soft'),
        ('L40 L41', '2.2nH', '0402HP-2N2XJRW', 'Coilcraft_0402HP'),
        ('L42 L43', '220nH', '0402DF-221XJRW', 'Coilcraft_0402DF'),
    ]:
        for ref in refs.split():
            c = comps[ref]
            check(c.findtext('value') == value and c.findtext('./fields/field[@name="MPN"]') == mpn
                  and c.findtext('footprint') == 'RPU_RF:' + fp, ref + ' / исполнение')
    for ref, value in [('R590', '0R'), ('R591', '0R'), ('C904', '10uF 10V'),
                       ('C905', '100nF'), ('C906', '1nF C0G')]:
        check(comps[ref].findtext('value') == value, ref + ' / номинал')


def validate(xml):
    tree = ET.parse(xml)
    check(len(tree.findall('./components/comp[@ref="U43"]')) == 1, 'Количество U43')
    pins, nets, nodes = {}, {}, {}
    for net in tree.findall('./nets/net'):
        name = net.get('name')
        members = nets.setdefault(name, set())
        for node in net.findall('node'):
            key = node.get('ref') + '.' + node.get('pin')
            check(key not in pins, 'Повтор ' + key)
            pins[key], nodes[key] = name, node
            members.add(key)

    balls = rows('pinout/ad9364_bbcz.csv')
    check(len(balls) == len({r['ball'] for r in balls}) ==
          sum(k.startswith('U43.') for k in pins) == 144, 'Число шаров AD9364')
    for row in balls:
        key = 'U43.' + row['ball']
        check(key in nodes and nodes[key].get('pinfunction') == row['name'] and
              nodes[key].get('pintype').split('+')[0] == row['pin_type'], 'Карта ' + key)

    expected = {
        'RX_IN': 'J5.1 T1.6', 'RX_BAL_N': 'T1.4 C900.1', 'RX_BAL_P': 'T1.3 C901.1',
        'RX_L_N': 'C900.2 L40.1', 'RX_L_P': 'C901.2 L41.1',
        'RF_RX_N': 'L40.2 U43.M2', 'RF_RX_P': 'L41.2 U43.M1',
        'RF_TX_N': 'U43.M8 L42.2 C902.1', 'RF_TX_P': 'U43.M7 L43.2 C903.1',
        'TX_BAL_N': 'C902.2 T2.6', 'TX_BAL_P': 'C903.2 T2.4', 'TX_OUT': 'T2.3 J6.1',
        'TXB_P_BIAS': 'U43.M9 R590.1', 'TXB_N_BIAS': 'U43.M10 R591.1',
    }
    for name, contacts in expected.items():
        check(nets.get(SHEET + name) == set(contacts.split()), 'Состав цепи ' + name)
    for name, contacts in [
        ('GND', 'J5.2 J6.2 T1.2 T1.5 T2.2 C904.2 C905.2 C906.2 U43.H1 U43.J1 '
                'U43.K1 U43.L1 U43.G1 U43.A12 U43.L5 U43.M5'),
        (FEED, 'U39.1 U39.2 L42.1 L43.1 R590.2 R591.2 C904.1 C905.1 C906.1'),
    ]:
        check(set(contacts.split()) <= nets.get(name, set()), name + ' / возврат или питание')
    for key in 'U43.A3 U43.M3 U43.B3 U43.C3 T1.1 T2.1 T2.5'.split():
        check(key in pins and pins[key].startswith('unconnected-') and nets[pins[key]] == {key}
              and nodes[key].get('pintype').endswith('no_connect'), 'NC ' + key)
    parts(tree)
    lands()
    print('PASS 07 — один U43, 144 шара, 14 цепей RF, GND, питание TX, NC, 17 позиций и 5 посадочных мест.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--netlist', required=True, type=Path)
    validate(parser.parse_args().netlist)
