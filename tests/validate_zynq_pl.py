#!/usr/bin/env python3
"""Проверка 03 и 10A по XML KiCad, картам AMD, FT_001118 v1.06 и плану XDC."""
import argparse
import csv
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from validate_common_io import check
from validate_rf_digital import HW, VIO, allocation, check_lands, package, rows
from sexpr import get, load

PREFIX = '/10_USB/10A_FIFO/'
XDC = HW.parent / 'gateware/constraints/rpu-d1-preliminary.xdc'
# На одной плате не используем ни одного из 25 I/O, отсутствующих у XC7Z010.
SPARE = set('R17 U19 G14 G15 G19 G20 H17 H18 H20 J20 K18 L17'.split())
AUX = {'Y14': ('REF_SELECT', 'output'), 'V15': ('LED_STATUS', 'output'),
       'R14': ('PPS_IN', 'input'), 'W14': ('PPS_OUT', 'output'),
       'Y16': ('TRIGGER_IN', 'input'), 'Y17': ('TRIGGER_OUT', 'output'),
       'U13': ('GND', 'strap')}


def fifo():
    # Номера FT601Q, QFN76, табл. 3.1. Назначения U1 выбраны для RPU.
    for offset, start, balls in [
        (0, 40, 'H15 J14 J15 J16 K14 K16 L14 L15'),
        (8, 50, 'N17 N18 N20 P20 P19 P18 P16 P15'),
        (16, 60, 'R16 R18 R19 T17 T19 T20 U20 V20'),
        (24, 69, 'V17 V18 W20 W19 W18 W16 Y18 Y19'),
    ]:
        for i, ball in enumerate(balls.split()):
            yield ball, f'FIFO_DATA_{offset+i}', 'bidirectional', start+i
    for i, ball in enumerate('M14 M15 N15 N16'.split()):
        yield ball, f'FIFO_BE_{i}', 'bidirectional', 4+i
    for ball, name, pin in [('U18','CLK',58), ('U14','TXE_N',8), ('U15','RXF_N',9),
                            ('V13','WR_N',11), ('W15','RD_N',12), ('V16','OE_N',13)]:
        yield ball, 'FIFO_'+name, 'input' if pin in (58,8,9) else 'output', pin


def check_bridge(components, pins, nets, functions, types):
    # Таблица 3.1 задаёт VD10 на 30 и 33. EP по §8.3 имеет местный номер 77.
    names = ('GND AVDD VD10 BE_0 BE_1 BE_2 BE_3 ~{TXE} ~{RXF} ~{SIWU} ~{WR} ~{RD} '
             '~{OE} VCCIO ~{RESET} ~{WAKEUP} GPIO0 GPIO1 Reserved VCC33 XI XO DP VCC33 '
             'DM GND RREF VDDA GND VD10 TODN TODP VD10 RIDN RIDP GND VBUS VCC33 DV10').split()
    names += [f'DATA_{i}' for i in range(8)] + ['VD10', 'VCCIO']
    names += [f'DATA_{i}' for i in range(8,16)] + ['CLK', 'VCCIO']
    names += [f'DATA_{i}' for i in range(16,24)] + ['VCCIO']
    names += [f'DATA_{i}' for i in range(24,32)] + ['GND']
    check({k:v for k,v in functions.items() if k.startswith('U8.')} ==
          {f'U8.{i}':n for i,n in enumerate(names,1)}, 'Выводы FT601Q-B')
    for i, name in enumerate(names,1):
        rail = {'VCCIO':VIO, 'VCC33':'+3V3_P1', 'VDDA':'+3V3_P1', 'GND':'GND'}.get(name)
        if rail:
            check(pins[f'U8.{i}'] == rail, f'U8.{i} / {rail}')
    for ball, name, direction, pin in fifo():
        contact = f'U8.{pin}'
        expected = {'U1.'+ball, contact}
        if pin in (11,12,13):
            expected.add(f'R{196+pin}.2')
        check(nets.get(name) == expected, name+' / U1–U8')
        check(types[contact] == {'input':'output','output':'input',
                                  'bidirectional':'bidirectional'}[direction], contact)
    for name, contacts in [('FIFO_RESET_N', 'U8.15 R204.2 C425.1 U58.1'),
                           ('FT_GPIO0', 'U8.17 R205.1'), ('FT_GPIO1', 'U8.18 R206.1'),
                           ('FT_SIWU_N', 'U8.10 R202.2')]:
        check(nets.get(PREFIX+name) == set(contacts.split()), name)
    check({'R202.1','R204.1','R207.1','R208.1','R209.1'} <= nets[VIO], 'Подтяжки 1,8 В')
    check({'C425.2','R205.2','R206.2'} <= nets['GND'], 'Возврат RC и GPIO')
    for p in ['U8.16', 'U8.19']:
        check(pins[p].startswith('unconnected-') and nets[pins[p]] == {p}, p)
    bom = {r['reference']:r for r in rows(HW/'bom/usb-sheet.csv')}
    for ref, val in [('R204','10k 1%'),('C425','100nF'),('U8','FT601Q-B'),
                     *((f'R{i}','4.7k 1%') for i in (202,205,206,207,208,209))]:
        c = components[ref]
        check(val == c.findtext('value') == bom[ref]['value'] and
              c.findtext('footprint') == bom[ref]['footprint'] and
              c.find('./property[@name="dnp"]') is None, ref+' / BOM')
        if ref != 'U8':
            part = {'C425':'C1005X7R1C104M050BC', 'R204':'ERJ2RKF1002X'}.get(ref, 'ERJ2RKF4701X')
            land = 'TDK_C1005_Reflow' if ref=='C425' else 'Panasonic_ERJ2R_1005'
            check(c.findtext('./fields/field[@name="MPN_candidate"]') == part and
                  c.findtext('footprint') == 'RPU_Passive:'+land, ref+' / 0402')
    for land, x, width in [('TDK_C1005_Reflow',0.4,0.4), ('Panasonic_ERJ2R_1005',0.5125,0.475)]:
        mod = load(HW/'libraries/footprints/RPU_Passive.pretty'/(land+'.kicad_mod'))
        pads = get(mod,'pad')
        check([p[1] for p in pads] == ['1','2'], land)
        for pad, pos in zip(pads,(-x,x)):
            check(list(map(float,get(pad,'at')[0][1:])) == [pos,0] and
                  list(map(float,get(pad,'size')[0][1:])) == [width,0.5] and
                  set(get(pad,'layers')[0][1:]) == {'F.Cu','F.Mask','F.Paste'}, land)
    # Рис. 3.2, 8.3. Сверяем ориентацию, оси, шаг, ширину площадок и EP.
    fp = 'QFN-76-1EP_9x9mm_P0.4mm_EP5.81x6.31mm'
    check(bom['U8']['footprint'] == 'RPU_USB:'+fp, 'Корпус U8')
    pads = get(load(HW/'libraries/footprints/RPU_USB.pretty'/(fp+'.kicad_mod')),'pad')
    numbered = [p for p in pads if p[1]]
    check(sorted(int(p[1]) for p in numbered) == list(range(1,78)), 'Номера QFN76 + EP')
    for p in numbered:
        pin = int(p[1])
        x, y = map(float, get(p,'at')[0][1:3])
        w, h = map(float, get(p,'size')[0][1:3])
        if pin == 77:
            check((x,y,w,h) == (0,0,5.81,6.31), 'EP U8')
            continue
        face, index = divmod(pin-1,19)
        along, normal, width, length = [(y,-x,h,w),(x,y,w,h),(-y,x,h,w),(-x,-y,w,h)][face]
        check(abs(along-(index-9)*0.4) < 1e-6 and width == 0.2 and
              normal-length/2 <= 4.1 and normal+length/2 >= 4.5, f'Площадка U8.{pin}')


def validate(xml, output=None):
    root = ET.parse(xml)
    comps = {c.get('ref'):c for c in root.findall('./components/comp')}
    pins, nets, funcs, types = {}, {}, {}, {}
    for net in root.findall('./nets/net'):
        name = net.get('name')
        for node in net:
            key = node.get('ref')+'.'+node.get('pin')
            check(key not in pins, 'Повтор '+key)
            pins[key] = name
            nets.setdefault(name,set()).add(key)
            funcs[key], types[key] = node.get('pinfunction'), node.get('pintype')
    a, b = package('020'), package('010')
    check_lands(comps['U1'], set(a))
    check_bridge(comps, pins, nets, funcs, types)
    active = {z:(n,direction) for n,z,_,_,_,direction in allocation()}
    active.update(AUX)
    active.update({z:(n,direction) for z,n,direction,_ in fifo()})
    check(len(active) == 88 and len(set(n for n,_ in active.values())) == 88, 'Повтор в PL')
    check(nets['REF_SELECT'] == {'U1.Y14','U46.2','R580.1'}, 'Выбор опоры')
    check(nets['RF_RESET_B'] == {'U1.V12','U44.1','R564.1'}, 'Обход блокировки RF')
    assignments = json.loads((HW/'pinout/assignments.json').read_text())
    sheet = load(HW/'schematics/03_Zynq_PL.kicad_sch')
    ports = get(sheet, 'hierarchical_label')
    rails = get(sheet, 'global_label')
    check(len(ports) == 87 and [u[1] for u in rails] == ['GND'], '87 портов PL и земля U13')
    labels = ports + rails
    check(len(labels)==88 and {l[1]:get(l,'shape')[0][1] for l in labels} ==
          {n:('bidirectional' if z=='U13' else direction) for z,(n,direction) in active.items()},
          'Метки и направления 03')
    plan = {r['package_ball']:r for r in rows(HW/'pinout/xc7z020_clg400.csv')}
    xdc = XDC.read_text()
    loc = re.findall(r'^set_property -dict \{PACKAGE_PIN (\w+) IOSTANDARD LVCMOS18\} '
                     r'\[get_ports \{([^}]+)\}\]$', xdc, re.M)
    check(len(loc)==87 and dict(loc)=={z:n for z,(n,_) in active.items() if z!='U13'}, 'План XDC')
    check('create_clock -name fifo_clk -period 15.000 [get_ports FIFO_CLK]' in xdc, 'Такт FIFO')
    for z in ('K17','U18'):
        check(re.fullmatch(r'IO_L12P_T1_MRCC_3[45]',a[z][1]) is not None, z+' / MRCC P')
    report = []
    counts = Counter()
    for z, row in a.items():
        name, bank = row[1], row[3]
        if name in ('VCCO_13','VCCO_34','VCCO_35'):
            check(b[z][1] == name and pins['U1.'+z] == VIO, 'VCCO '+z)
        if not name.startswith('IO_'):
            continue
        key = 'U1.'+z
        check(funcs[key] == name and row[6] == 'HR', key)
        net, direction = active.get(z, ('',''))
        if bank == '13':
            check(b[z][1]=='NC' and not net, key)
            state = 'NC_010'
        else:
            check(b[z][1] == name and b[z][3] == bank and b[z][6]=='HR', key)
            state = 'spare' if z in SPARE else 'assigned'
            check(bool(net) == (state=='assigned'), key)
        counts[bank,state] += 1
        check(assignments.get(z,'')==plan[z]['assigned_rpu_signal']==net, 'Карта '+key)
        if net:
            check(pins[key]==net, key+' / '+net)
        else:
            check(pins[key].startswith('unconnected-') and nets[pins[key]]=={key}
                  and types[key].endswith('+no_connect'), 'Свободный '+key)
        endpoints = sorted(nets[pins[key]]-{key}) if net and net!='GND' else []
        if net and not endpoints and z!='U13':
            state = 'reserved_endpoint'
        domain = ('FIFO_CLK' if net.startswith('FIFO_') else
                  'RF_DATA_CLK' if net.startswith('RF_') and bank=='35' else
                  'control' if net and z!='U13' else '')
        report.append([z,bank,name,b[z][1],net,direction,'LVCMOS18' if net and z!='U13' else '',
                       '1.8',domain,state,' '.join(endpoints)])
    check(counts == Counter({('13','NC_010'):25, ('34','assigned'):48, ('35','assigned'):40,
                             ('34','spare'):2, ('35','spare'):10}), str(counts))
    if output:
        with output.open('w',newline='') as stream:
            writer = csv.writer(stream,lineterminator='\n')
            writer.writerow(['ball','bank','XC7Z020','XC7Z010','net','direction_U1','IOSTANDARD_proposed',
                             'VCCO_V','domain','status','connected_pins'])
            writer.writerows(report)
    print('PASS 03 — 100 общих HR I/O, 88 назначений, 12 свободных, 25 исключений банка 13.')
    print('PASS 03 — U8, 42 линии FIFO, подтяжки, RC, питание, 87 портов XDC и MRCC P на U18 и K17.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--netlist',type=Path,required=True)
    parser.add_argument('--csv',type=Path)
    args = parser.parse_args()
    validate(args.netlist,args.csv)
