#!/usr/bin/env python3
"""Лист 04. Сверка цепей U1 и вариантов установки с картами CLG400 и UG933."""
import argparse
import csv
from collections import Counter
import xml.etree.ElementTree as ET
from pathlib import Path

from validate_common_io import check, pinout, validate as common_io
from validate_rf_digital import HW, check_lands
from sexpr import get, load

PL, PS, AUX = '+1V0_PL', '+1V0_PS', '+1V8_AUX'
IO, MIO, CFG, DDR = '+1V8_PL_IO', '+3V3_MIO', '+3V3_CONFIG', '+1V35_DDR'
PLL, ADC = '+1V8_PLL_FILTERED', '+1V8_XADC'
# UG865, табл. 1-5. Проверяется и число шаров каждого назначения.
POWER = {
    'VCCPINT': (6, PS), 'VCCPAUX': (5, AUX), 'VCCPLL': (1, PLL),
    'VCCINT': (9, PL), 'VCCBRAM': (2, PL), 'VCCAUX': (6, AUX),
    'VCCO_0': (1, CFG), 'VCCO_13': (4, IO), 'VCCO_34': (6, IO), 'VCCO_35': (6, IO),
    'VCCO_MIO0_500': (2, MIO), 'VCCO_MIO1_501': (4, MIO), 'VCCO_DDR_502': (10, DDR),
    'VCCADC_0': (1, ADC), 'VCCBATT_0': (1, 'GND'), 'GND': (59, 'GND'), 'GNDADC_0': (1, 'GND'),
}
SOURCES = {PS: (25, 22), PL: (26, 23), AUX: (28, 25), MIO: (29, 26),
           CFG: (30, 27), IO: (31, 28), DDR: (32, 29)}
PREFIX = '/13_Power_Management/'


def sources(nets, pins, components):
    for name, contacts in [
        ('GND', 'J3.A1 J3.A12 J3.B1 J3.B12 U23.1 U23.9 U26.12 U28.6'),
        ('PD_VSNK', 'U23.2'), (PREFIX+'SYS_5V', 'L20.2 U26.2 U26.11'),
        (PREFIX+'U23_SW', 'U23.8 L20.1'), (AUX, 'FB1.1 FB2.1'),
        (PREFIX+'PL_MODE', 'R415.2 R416.1 U26.18'), (PREFIX+'PL_SS', 'C638.1 U26.14'),
        (PREFIX+'PL_LDO', 'R415.1 U26.17'),
    ]:
        check(set(contacts.split()) <= nets.get(name, set()), name + ' / источник')
    for rail, (reg, coil) in SOURCES.items():
        check(pins[f'L{coil}.2'] == rail, rail + ' / дроссель')
        switch = pins[f'L{coil}.1']
        sw_pins = [6,7] if reg == 26 else [1,2,3]
        expected = {f'L{coil}.1', *[f'U{reg}.{pin}' for pin in sw_pins]}
        if reg == 26:
            expected.add('C636.2')
        check(nets[switch] == expected, rail + ' / SW')
        if reg != 26:
            check(all(pins[f'U{reg}.{p}'] == PREFIX+'SYS_5V' for p in (10, 11, 12)), rail + ' / VIN')
    check(nets[PLL] == {'FB1.2','C200.1','C201.1','U1.G8'}, 'PLL')
    check(nets[ADC] == {'FB2.2','C203.1','C204.1','U1.J9'}, 'XADC')
    check(nets[PREFIX+'PG_CORE'] == {'U25.4','U26.16','U28.13','R414.2'}, 'PG_CORE')
    check('+1V0_BRAM' not in nets and PREFIX+'PG_RAM' not in nets and 'U27' not in components,
          'Отдельный источник BRAM')
    for ref, val in [('R415','120k'), ('R416','20k'), ('C638','47n'), ('L23','680nH')]:
        check(components[ref].findtext('value') == val, ref)
    for i in range(626, 630):
        ref = f'C{i}'
        c = components[ref]
        check(c.findtext('value') == '47u 6V3' and pins[ref+'.1'] == PL and pins[ref+'.2'] == 'GND'
              and (c.find('./property[@name="dnp"]') is not None) == (i >= 628), ref)


def pdn(pins, components):
    with (HW/'bom/zynq04.csv').open() as stream:
        rows = list(csv.DictReader(stream))
    actual = {r for r,c in components.items() if r != 'U1' and
              c.find('sheetpath').get('names') == '/04_Zynq_Power/'}
    check(len(rows) == len(actual) == 60 and {r['reference'] for r in rows} == actual, 'BOM 04')
    sizes = {'100uF':'1210_3225', '47uF':'1210_3225', '4.7uF':'0805_2012',
             '10uF':'0603_1608', '470nF':'0603_1608', '100nF':'0603_1608'}
    for row in rows:
        ref, domain, val = (row[k] for k in ('reference','domain','value'))
        c = components[ref]
        check(val == c.findtext('value') and row['footprint'] == c.findtext('footprint') and
              row['candidate'] == c.findtext('./fields/field[@name="Candidate"]', ''), ref + ' / BOM')
        check(row['net'] == POWER[domain][1], ref + ' / домен')
        for part, absent in [('XC7Z020', {'C202'}), ('XC7Z010', {'C100','C102','C105','C106'})]:
            check(row[part] == ('DNP' if ref in absent else 'FIT'), part + ' / ' + ref)
        check((c.find('./property[@name="dnp"]') is not None) == (ref == 'C202'), ref + ' / DNP')
        if ref.startswith('C'):
            check(pins[ref+'.1'] == row['net'] and pins[ref+'.2'] == 'GND', ref + ' / полярность')
            if ref == 'C100':
                fp = 'KEMET_T525D_7343'
                check(c.find('libsource').get('part') == 'C_Polarized' and
                      row['candidate'] == 'T525D337M006ATE025', 'Анод C100')
            else:
                size = '0402_1005' if ref == 'C201' else sizes[val]
                fp = 'C_'+size+'Metric'
        else:
            fp = 'L_0603_1608Metric'
            check((domain,val) == {'FB1':('VCCPLL','120R @100MHz'),
                                    'FB2':('VCCADC_0','220R @100MHz')}[ref], ref)
        check(row['footprint'] == 'RPU_Passive:'+fp, ref + ' / посадочное место')
        mod = load(HW/'libraries/footprints/RPU_Passive.pretty'/(fp+'.kicad_mod'))
        pads = get(mod,'pad')
        check(len(pads) == 2 and {p[1] for p in pads} == {'1','2'}, fp)
        if ref == 'C100':
            for p in pads:
                dims = get(p,'at')[0][1:] + get(p,'size')[0][1:]
                check(list(map(float,dims)) == [-3.12 if p[1]=='1' else 3.12,0,2.37,2.43], 'KEMET D')
    # UG933 табл. 3-1 и 3-2. HRIO используют одну общую C133 по примечанию 3.
    for part in ('XC7Z020','XC7Z010'):
        groups = {
            'VCCINT': ('330uF',2,4) if part=='XC7Z020' else ('100uF',1,2),
            'VCCBRAM': ('47uF',1,1), 'VCCAUX': ('47uF',1,1), 'VCCO_0': ('47uF',0,0),
            'VCCO_13': ('47uF',2,4), 'VCCO_34': (None,2,4), 'VCCO_35': (None,2,4),
            'VCCPINT': ('100uF',1,3), 'VCCPAUX': ('100uF',1,1), 'VCCO_DDR_502': ('100uF',1,4),
            'VCCO_MIO0_500': ('100uF',1,1), 'VCCO_MIO1_501': ('100uF',1,1),
        }
        expected = {name:Counter(([bulk] if bulk else []) + ['4.7uF']*mid + ['470nF']*small)
                    for name,(bulk,mid,small) in groups.items()}
        expected['VCCPLL'] = Counter(['10uF','470nF'])
        expected['VCCADC_0'] = Counter(['470nF','100nF'])
        for domain, counts in expected.items():
            values = Counter(r['value'] for r in rows if r['reference'].startswith('C')
                             and r[part]=='FIT' and r['domain']==domain)
            check(values == counts, part+' / '+domain+' / '+str(values))
        print(f'PASS {part} — {sum(sum(c.values()) for c in expected.values())} конденсаторов и 2 феррита.')


def validate(xml, output):
    common_io(xml)
    tree = ET.parse(xml)
    comps = {c.get('ref'):c for c in tree.findall('./components/comp')}
    check(comps['U1'].findtext('value') == 'XC7Z020-1CLG400C', 'Основное исполнение')
    a, b = pinout('020'), pinout('010')
    check_lands(comps['U1'], set(a))
    pins, nets, names = {}, {}, {}
    for net in tree.findall('./nets/net'):
        name = net.get('name')
        members = nets.setdefault(name,set())
        for node in net:
            key = node.get('ref')+'.'+node.get('pin')
            check(key not in pins, 'Повтор '+key)
            pins[key] = name
            members.add(key)
            if node.get('ref') == 'U1':
                names[node.get('pin')] = node.get('pinfunction')
    check(names == a, 'Функции U1 и карта 020')
    count = Counter(t for t in a.values() if t.startswith(('VCC','GND')))
    check(count == Counter({k:v[0] for k,v in POWER.items()}) and sum(count.values()) == 124, 'Питание')
    report = []
    for ball, name in a.items():
        net = pins['U1.'+ball]
        group = 'common' if name == b[ball] else 'NC_010'
        if name in POWER:
            check(name == b[ball] and net == POWER[name][1], f'U1.{ball} {name} → {net}')
            group = 'power'
        report.append([ball,name,b[ball],net,group])
    check(sum(r[1]==r[2] for r in report)==375, 'Сравнение CLG400')
    for net, balls in [('GND','K9 K10 L9 L10 M9 M10 F11 U13 J10'), (CFG,'N6 R6 T6 M6 K6')]:
        check(all(pins['U1.'+ball] == net for ball in balls.split()), 'Особые выводы '+net)
    nc = pins['U1.F10']
    check(nc.startswith('unconnected-') and nets[nc] == {'U1.F10'}, 'RSVDGND F10')
    sources(nets,pins,comps)
    pdn(pins,comps)
    if output:
        with output.open('w') as stream:
            csv.writer(stream,lineterminator='\n').writerows(
                [['ball','XC7Z020','XC7Z010','net','group'], *report])
    print('PASS 04 — все 400 шаров, 124 общих вывода питания и земли, банки, XADC, PLL, VCCBATT и резервные выводы.')
    print('PASS 04 — цепи от PD_VSNK через U23 и семь DC/DC до U1, фильтры, PG_CORE и варианты BOM.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--netlist', required=True, type=Path)
    parser.add_argument('--csv', type=Path)
    args = parser.parse_args()
    validate(args.netlist, args.csv)
