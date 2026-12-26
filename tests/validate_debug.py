#!/usr/bin/env python3
"""Лист 14. Независимая сверка цепей U4, буферов и J1/J2 по XML KiCad и двум картам AMD."""
import argparse
import csv
import xml.etree.ElementTree as ET
from pathlib import Path

from validate_common_io import check
from validate_rf_digital import HW, VIO, check_lands, package, rows
from sexpr import get, load

USB, CFG, MIO = '+3V3_P3', '+3V3_CONFIG', '+3V3_MIO'
BRIDGE = 'RPU_USB:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm'
# Сигнал, шар, функция, разъём, направление U1, контакт U4, JP, выводы A/B и цепь U4.
PORTS = [
    ('JTAG_TCK', 'F9', 'TCK_0', 'J1.3', 'input', 16, 2, 'U51.3', 'U51.14', 'TCK'),
    ('JTAG_TDI', 'G6', 'TDI_0', 'J1.5', 'input', 17, 3, 'U51.4', 'U51.13', 'TDI'),
    ('JTAG_TMS', 'J6', 'TMS_0', 'J1.4', 'input', 19, 4, 'U51.5', 'U51.12', 'TMS'),
    ('JTAG_TDO', 'F6', 'TDO_0', 'J1.6', 'output', 18, 5, 'U51.6', 'U51.11', 'TDO'),
    ('UART_RX', 'C12', 'PS_MIO49_501', 'J2.3', 'input', 38, 6, 'U52.3', 'U52.14', 'TXD'),
    ('UART_TX', 'B12', 'PS_MIO48_501', 'J2.2', 'output', 39, 7, 'U52.4', 'U52.13', 'RXD'),
]
OTHER = [
    ('FPGA_PROGRAM_B', 'L6', 'PROGRAM_B_0', 'input', 'R640.2 TP60.1'),
    ('FPGA_INIT_B', 'R10', 'INIT_B_0', 'bidirectional', 'R641.2 TP61.1'),
    ('FPGA_DONE', 'R11', 'DONE_0', 'bidirectional', 'R642.2 TP62.1'),
    ('LED_STATUS', 'V15', 'IO_L10P_T1_34', 'output', 'R643.1 U53.2'),
]


def pads(land):
    lib, name = land.split(':')
    return load(HW/'libraries/footprints'/(lib+'.pretty')/(name+'.kicad_mod'))


def geometry(land, pattern):
    actual = {}
    for p in get(pads(land), 'pad'):
        check(p[1] not in actual, 'Повтор площадки '+land)
        at = get(p, 'at')[0]
        check(len(at) == 3 or float(at[3]) == 0, 'Поворот '+land)
        actual[int(p[1])] = tuple(map(float, at[1:3]+get(p, 'size')[0][1:]))
        if 'Samtec' in land:
            check(p[2] == 'thru_hole' and float(get(p, 'drill')[0][1]) == .66, 'Отверстие '+land)
        else:
            layers = {'F.Cu', 'F.Mask'} if 'TestPoint' in land else {'F.Cu', 'F.Mask', 'F.Paste'}
            check(p[2] == 'smd' and set(get(p, 'layers')[0][1:]) == layers, 'Слои '+land)
    check(actual == pattern, 'Геометрия '+land)


def parts(comps):
    devices = {
        'U51': ('SN74AXC4T774PWR', 'RPU_Debug:TI_PW0016A'),
        'U52': ('SN74AXC4T774PWR', 'RPU_Debug:TI_PW0016A'),
        'U53': ('SN74LVC1G06DBVR', 'RPU_Power:TI_DBV0005A'),
        'D4': ('APHHS1005CGCK', 'RPU_Debug:Kingbright_APHHS1005CGCK'),
        'J1': ('TMS-106-01-L-S', 'RPU_Debug:Samtec_TMS-106-01-L-S'),
        'J2': ('TMS-104-01-L-S', 'RPU_Debug:Samtec_TMS-104-01-L-S'),
    }
    expected = {r: (v, f, v) for r, (v, f) in devices.items()}
    for n in range(620, 645):
        v, code = (('33R', '33R0') if n in [620, 622, *range(624, 630)] else
                   ('1k', '1001') if n >= 643 else ('3k9', '3901'))
        expected[f'R{n}'] = (v+' 1%', 'RPU_Passive:Panasonic_ERJ2R_1005', 'ERJ2RKF'+code+'X')
    for n in range(920, 925):
        expected[f'C{n}'] = ('100nF', 'RPU_Passive:TDK_C1005_Reflow', 'C1005X7R1C104M050BC')
    for n, net in enumerate(['FPGA_PROGRAM_B','FPGA_INIT_B','FPGA_DONE','GND'], 60):
        expected[f'TP{n}'] = (net, 'RPU_USB:TestPoint_Pad_D1.0mm', 'PCB_PAD')
    data = rows(HW/'bom/debug14.csv')
    check(len(data) == 40 and {r['reference'] for r in data} == expected.keys(), 'Состав BOM 14')
    for row in data:
        ref = row['reference']
        part = comps[ref]
        check(part.find('sheetpath').get('names') == '/14_Debug/' and
              row['XC7Z010'] == row['XC7Z020'] == 'FIT' and
              part.find('property[@name="dnp"]') is None, ref+' / 14')
        check((row['value'], row['footprint'], row['candidate']) == expected[ref] ==
              (part.findtext('value'), part.findtext('footprint'),
               part.findtext('fields/field[@name="MPN_candidate"]')), 'BOM '+ref)
    usb = {r['reference']:r for r in rows(HW/'bom/usb-sheet.csv')}
    for n in range(2, 8):
        r = f'JP{n}'
        check(comps[r].findtext('footprint') == usb[r]['footprint'] == BRIDGE and
              comps[r].findtext('value') == usb[r]['value'] == 'FT LINK', 'Мост '+r)
    bridge = pads(BRIDGE)
    check(get(bridge, 'net_tie_pad_groups')[0][1].replace(' ','') == '1,2' and
          any(get(p,'layer')[0][1] == 'F.Cu' for p in get(bridge,'fp_poly')), 'Медные мосты')
    pw = {}
    for i in range(8):
        y = round((i-3.5)*.65, 3)
        pw[1+i], pw[16-i] = (-2.9,y,1.5,.45), (2.9,y,1.5,.45)
    geometry(devices['U51'][1], pw)
    geometry(devices['U53'][1], {1:(-1.3,-.95,1.1,.6), 2:(-1.3,0,1.1,.6), 3:(-1.3,.95,1.1,.6),
                                4:(1.3,.95,1.1,.6), 5:(1.3,-.95,1.1,.6)})
    geometry(devices['D4'][1], {1:(-.45,0,.7,.5), 2:(.45,0,.7,.5)})
    for r, count in [('J1',6), ('J2',4)]:
        geometry(devices[r][1], {i+1:(0,round(i*1.27,2),1,1) for i in range(count)})
    geometry(expected['TP60'][1], {1:(0,0,1,1)})
    geometry(expected['C920'][1], {1:(-.4,0,.4,.5), 2:(.4,0,.4,.5)})
    geometry(expected['R620'][1], {1:(-.5125,0,.475,.5), 2:(.5125,0,.475,.5)})
    lqfp = {}
    for i in range(16):
        t = i*.5-3.75
        lqfp[1+i], lqfp[17+i] = (-5.675,t,1.55,.3), (t,5.675,.3,1.55)
        lqfp[33+i], lqfp[49+i] = (5.675,-t,1.55,.3), (-t,-5.675,.3,1.55)
    check(comps['U4'].findtext('value') == 'FT2232HL', 'U4')
    geometry(comps['U4'].findtext('footprint'), lqfp)


def validate(xml, output=None):
    project = ET.parse(xml)
    comps = {c.get('ref'): c for c in project.findall('components/comp')}
    pins, nets, functions = {}, {}, {}
    for n in project.findall('nets/net'):
        name = n.get('name')
        for node in n:
            key = node.get('ref')+'.'+node.get('pin')
            check(key not in pins, 'Повтор '+key)
            pins[key] = name
            nets.setdefault(name,set()).add(key)
            functions[key] = node.get('pinfunction')

    def circuit(members, net=None):
        keys = members.split()
        name = net or pins[keys[0]]
        check(nets.get(name) == set(keys), f'{name} / {members}')

    def pinmap(ref, names):
        check({k:v for k,v in functions.items() if k.startswith(ref+'.')} ==
              {f'{ref}.{i}':s for i,s in enumerate(names.split(),1)}, 'Выводы '+ref)

    pinmap('U4', 'GND OSCI OSCO VPHY GND REF DM DP VPLL AGND GND VCORE TEST ~{RESET} GND '
           'ADBUS0 ADBUS1 ADBUS2 ADBUS3 VCCIO ADBUS4 ADBUS5 ADBUS6 ADBUS7 GND '
           'ACBUS0 ACBUS1 ACBUS2 ACBUS3 ACBUS4 VCCIO ACBUS5 ACBUS6 ACBUS7 GND ~{SUSPEND} VCORE '
           'BDBUS0 BDBUS1 BDBUS2 BDBUS3 VCCIO BDBUS4 BDBUS5 BDBUS6 BDBUS7 GND '
           'BCBUS0 VREGOUT VREGIN GND BCBUS1 BCBUS2 BCBUS3 BCBUS4 VCCIO BCBUS5 BCBUS6 '
           'BCBUS7 ~{PWREN} EEDATA EECLK EECS VCORE')
    for ref in ('U51','U52'):
        pinmap(ref, 'DIR1 DIR2 A1 A2 A3 A4 DIR3 DIR4 ~{OE} GND B4 B3 B2 B1 VCCB VCCA')
    pinmap('U53', 'NC A GND Y VCC')
    pinmap('D4', 'K A')
    for name, contacts in [
        (USB, 'U4.20 U4.31 U4.42 U4.56 U4.4 U4.9 U4.50 R114.1 R115.1 C325.1 C326.1 C327.1 C328.1 '
              'U51.16 U51.1 U51.2 U51.7 U52.16 U52.1 C920.1 C922.1 '
              'R621.2 R623.2 R636.1 R637.1 R638.1 R639.1'),
        (CFG, 'U1.K6 U1.M6 U1.N6 U1.R6 U1.T6 U51.15 J1.1 R630.1 R631.1 R632.1 R633.1 '
              'R640.1 R641.1 R642.1 R644.2 C921.1'),
        (MIO, 'U1.A13 U1.B16 U1.E15 U52.15 J2.4 C923.1 R634.1 R635.1'),
        (VIO, 'C924.1 U53.5'),
        ('GND', 'J1.2 J2.1 U1.U13 U1.F11 U1.K9 U1.K10 U1.L9 U1.L10 U1.M9 U1.M10 U4.13 '
                'U51.8 U51.10 U52.2 U52.7 U52.8 U52.10 U52.12 U52.11 U53.3 TP63.1 R622.1 R643.2 '
                'C920.2 C921.2 C922.2 C923.2 C924.2'),
    ]:
        check(set(contacts.split()) <= nets[name], 'Питание / DIR / '+name)
    for pin in ('U1.F10', 'U52.6', 'U52.5', 'U53.1'):
        check(pins[pin].startswith('unconnected-') and nets[pins[pin]] == {pin}, pin)
    circuit('U4.24 R620.1','DBG_EN_N')
    circuit('R620.2 R621.1 U51.9')
    circuit('R622.2 R623.1 U52.9')
    circuit('D4.1 U53.4')
    circuit('D4.2 R644.1')
    report = []
    maps = [package(z) for z in ('010','020')]
    check_lands(comps['U1'], set(maps[0]))

    def record(net, ball, function, direction, header, source='', a='', b=''):
        bank = '501' if net.startswith('UART') else '34' if net == 'LED_STATUS' else '0'
        check(all(m[ball][1] == function and m[ball][3] == bank for m in maps) and
              functions['U1.'+ball] == function, 'AMD '+ball)
        report.append([net,ball,*[m[ball][1] for m in maps],bank,direction,header,source,a,b])

    for i,(net,ball,function,header,direction,ft,jp,a,b,short) in enumerate(PORTS):
        src = f'U4.{ft}'
        circuit(f'{src} JP{jp}.1', '/10_USB/FTDI_'+short)
        # SCES898C, табл. 7-1. При OE=0 DIR=1 означает передачу A → B.
        # Номер канала определяем по функции выводов, независимо от порядка цепей.
        ref = a.split('.')[0]
        channel = functions[a][1:]
        check(functions[a] == 'A'+channel and functions[b] == 'B'+channel and
              b.startswith(ref+'.'), net+' / пара A и B')
        ctrl = next(k for k, v in functions.items() if k.startswith(ref+'.') and v == 'DIR'+channel)
        check(pins[ctrl] == (USB if direction == 'input' else 'GND'), net+' / '+ctrl)
        driver = f'R{624+i}'
        if direction == 'input':
            bias = [637,638,639,None,636][i]
            circuit(f'JP{jp}.2 {a} R{bias}.2', 'DBG_'+short)
            circuit(f'{b} {driver}.1')
            target = driver+'.2'
        else:
            circuit(f'JP{jp}.2 {driver}.1', 'DBG_'+short)
            circuit(f'{driver}.2 {a}')
            target = b
        circuit(f'U1.{ball} {header} {target} R{630+i}.2', net)
        record(net,ball,function,direction,header,src,a,b)
    for net,ball,function,direction,contacts in OTHER:
        circuit('U1.'+ball+' '+contacts,net)
        record(net,ball,function,direction,contacts)
    parts(comps)
    if output:
        with output.open('w', newline='') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            writer.writerow(['net','ball','XC7Z010','XC7Z020','bank','direction_U1','service','FT2232HL','side_A','side_B'])
            writer.writerows(report)
    print('PASS 14 — JTAG, UART1, DIR/OE, J1/J2, PROGRAM_B, INIT_B, DONE и LED на обеих CLG400.')
    print('PASS 14 — 40 позиций, 6 медных мостов, питание U4 и U51–53, номера и геометрия площадок.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--netlist', required=True, type=Path)
    parser.add_argument('--csv', type=Path)
    args = parser.parse_args()
    validate(args.netlist, args.csv)
