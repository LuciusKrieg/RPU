"""Лист 06. Проверка XML из KiCad по двум картам AMD и таблице 13 AD9364 Rev C."""
import argparse
import csv
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from validate_common_io import REF, check, pinout, validate as check_clg400

HW = REF.parents[1] / 'hardware'
sys.path.insert(0, str(HW.parent / 'scripts'))
from sexpr import get, load

VIO = '+1V8_PL_IO'


def rows(path):
    with path.open(encoding='utf-8') as stream:
        return list(csv.DictReader(stream))


def allocation():
    # От младшего бита к старшему, независимо от порядка строк в CSV и расположения символов.
    for bus, port, direction, fpga, radio in [
        ('RX', 1, 'input', 'C20 B20 B19 A20 E17 D18 D19 D20 E18 E19 F16 F17',
         'K11 J12 K10 J11 K9 J10 K8 J9 K7 J8 J7 H8'),
        ('TX', 0, 'output', 'M19 M20 M17 M18 L19 L20 K19 J19 F19 F20 G17 G18',
         'E12 D11 E11 D10 E10 D9 E9 D8 E8 D7 F8 E7'),
    ]:
        for i, (z, ad) in enumerate(zip(fpga.split(), radio.split(), strict=True)):
            yield f'RF_{bus}_DATA[{i}]', z, ad, f'P{port}_D{i}', '35', direction
    for name, z, ad, function, bank, direction in [
        ('DATA_CLK', 'K17', 'G11', 'DATA_CLK_P', '35', 'input'),
        ('FB_CLK', 'H16', 'F10', 'FB_CLK_P', '35', 'output'),
        ('RX_FRAME', 'L16', 'G8', 'RX_FRAME_P', '35', 'input'),
        ('TX_FRAME', 'J18', 'G9', 'TX_FRAME_P', '35', 'output'),
        ('SPI_CS_B', 'U12', 'K6', 'SPI_ENB', '34', 'output'),
        ('SPI_SCK', 'T11', 'J5', 'SPI_CLK', '34', 'output'),
        ('SPI_MOSI', 'T10', 'J4', 'SPI_DI', '34', 'output'),
        ('SPI_MISO', 'T12', 'L6', 'SPI_DO', '34', 'input'),
        ('RESET_B', 'V12', 'K5', 'RESETB', '34', 'output'),
        ('ENABLE', 'W13', 'G6', 'ENABLE', '34', 'output'),
        ('TXNRX', 'T14', 'H4', 'TXNRX', '34', 'output'),
        ('EN_AGC', 'T15', 'G5', 'EN_AGC', '34', 'output'),
        ('SYNC_IN', 'P14', 'H5', 'SYNC_IN', '34', 'output'),
        ('STATUS0', 'T16', 'D4', 'CTRL_OUT0', '34', 'input'),
        ('STATUS1', 'U17', 'E4', 'CTRL_OUT1', '34', 'input'),
    ]:
        yield 'RF_' + name, z, ad, function, bank, direction


def package(part):
    names = pinout(part)
    lines = (REF / f'xc7z{part}clg400pkg.web.txt').read_text().splitlines()
    check(f'xc7z{part}clg400' in lines[0].lower(), lines[0])
    return {f[0]: f for f in map(str.split, lines) if f and f[0] in names}


def check_lands(part, balls):
    # UG865, рис. 4-2 и табл. A-1. Координаты в системе локального посадочного места.
    fp = 'RPU_BGA:Xilinx_CLG400'
    check(part.findtext('footprint') == fp, 'Корпус U1')
    library = load(HW / 'libraries/footprints/RPU_BGA.pretty/Xilinx_CLG400.kicad_mod')
    board = load(HW / 'RPU-1.kicad_pcb')
    instances = [f for f in get(board, 'footprint') if f[1] == fp]
    check(len(instances) == 1, 'CLG400 на PCB')
    for item in [library, *instances]:
        pads = get(item, 'pad')
        check(len(pads) == 400 and {p[1] for p in pads} == balls, 'Контакты CLG400')
        check(float(get(item, 'solder_mask_margin')[0][1]) == 0.05, 'Маска CLG400')
        for pad in pads:
            ball = pad[1]
            x, y = map(float, get(pad, 'at')[0][1:3])
            check(abs(x - 0.8 * (int(ball[1:]) - 10.5)) < 1e-6 and
                  abs(y - 0.8 * ('ABCDEFGHJKLMNPRTUVWY'.index(ball[0]) - 9.5)) < 1e-6, ball)
            check(pad[3] == 'circle' and list(map(float, get(pad, 'size')[0][1:])) == [0.4, 0.4]
                  and not get(pad, 'solder_mask_margin') and 'F.Mask' in get(pad, 'layers')[0], ball)
    print('PASS 06 — 400 площадок CLG400 в библиотеке и на PCB, шаг 0,8 мм, медь 0,4 мм, маска 0,5 мм.')


def digital_pins():
    # CSV сохраняет исходную разбивку staging. В рабочей библиотеке K5, C4 и L4 перенесены в D, XTALP/N в E.
    original = {r['ball']: r for r in rows(HW / 'pinout/ad9364_bbcz.csv')}
    symbol = get(load(HW / 'libraries/symbols/RPU_AD9364.kicad_sym'), 'symbol')[0]
    active = {}
    for unit in get(symbol, 'symbol'):
        index = unit[1].split('_')[-2]
        for pin in get(unit, 'pin'):
            ball = get(pin, 'number')[0][1]
            check(ball not in active, ball)
            active[ball] = index
    expected = {b: r['unit'] for b, r in original.items()}
    expected.update(K5='4', C4='4', L4='4', M11='5', M12='5')
    check(active == expected and len(active) == 144, 'Секции AD9364BBCZ')
    for sheet in ('06_AD9364_Digital', '07_AD9364_RF', '08_AD9364_Power', '09_Clocking'):
        sch = load(HW / 'schematics' / (sheet + '.kicad_sch'))
        cache = get(get(sch, 'lib_symbols')[0], 'symbol')
        copy = next(s for s in cache if s[1] == 'RPU_AD9364:AD9364BBCZ')
        check(copy[2:] == symbol[2:], f'Кэш U43 на листе {sheet}')
        for u in get(sch, 'symbol'):
            if get(u, 'lib_id')[0][1] == copy[1]:
                number = get(u, 'unit')[0][1]
                check({p[1] for p in get(u, 'pin')} == {b for b, i in active.items() if i == number},
                      f'Выводы секции {number}')
    return {b: original[b] for b, i in active.items() if i in ('1', '2')}


def validate(xml, output):
    check_clg400(xml)
    small, large = package('010'), package('020')
    schematic = ET.parse(xml)
    chips = {c.get('ref'): c for c in schematic.findall('./components/comp')}
    nets, pins, functions, types = {}, {}, {}, {}
    for net in schematic.findall('./nets/net'):
        name = net.get('name')
        check(name not in nets, name)
        nets[name] = set()
        for node in net.findall('node'):
            key = node.get('ref') + '.' + node.get('pin')
            check(key not in pins, key)
            pins[key] = name
            functions[key] = node.get('pinfunction')
            types[key] = node.get('pintype')
            nets[name].add(key)

    def exact(name, members):
        check(nets.get(name) == members, f'{name} — ожидалось {members}, получено {nets.get(name)}')

    def nc(key):
        name = pins[key]
        check(name.startswith('unconnected-') and nets[name] == {key}, f'{key} занят на {name}')

    check_lands(chips['U1'], set(small))
    supplies = {f'U1.{k}' for k, f in large.items() if f[1] in ('VCCO_34', 'VCCO_35')}
    check(len(supplies) == 12 and supplies | {'U43.H12', 'U44.5'} <= nets[VIO], VIO)
    check(functions['U43.H12'] == 'VDD_INTERFACE' and pins['U1.U13'] == 'GND', 'H12 или PUDC_B')
    check(pins['U1.R14'] == 'PPS_IN' and pins['U1.F17'] == 'RF_RX_DATA[11]', 'VREF 34/35')
    for pin in ('U1.G15', 'U1.R17'):
        nc(pin)

    biases = {}
    bom = rows(HW / 'bom/digital06.csv')
    check(len(bom) == 8, 'BOM 06')
    for i, suffix in enumerate('SPI_CS_B SPI_SCK SPI_MOSI SPI_MISO ENABLE TXNRX EN_AGC SYNC_IN'.split()):
        ref, name = f'R{570+i}', 'RF_' + suffix
        up = i in (0, 3)
        value = '10k 1%' if up else '1k 1%'
        fp = 'RPU_Passive:R_0603_1608Metric'
        check(chips[ref].findtext('value') == value and chips[ref].findtext('footprint') == fp, ref)
        check(dict(reference=ref, value=value, footprint=fp) in bom, f'BOM {ref}')
        biases[name] = ref + ('.2' if up else '.1')
        check(pins[ref + ('.1' if up else '.2')] == (VIO if up else 'GND'), ref)

    plan = rows(HW / 'pinout/ad9364-digital-allocation.csv')
    by_net = {r['signal']: r for r in plan}
    check(len(plan) == len(by_net) == 39, 'План RF')
    ad_pins = digital_pins()
    grounded = set('G10 H9 C5 C6 D6 D5'.split())
    unused = set('H11 G7 E5 E6 F6 F5 F4 G4 J6 B7 B6 B5 B4'.split())
    direct = set()
    report = []
    for name, z, ad, function, bank, direction in allocation():
        r = by_net[name]
        check([r[k] for k in ('zynq_ball', 'ad9364_ball', 'ad9364_pin', 'bank',
                              'direction_at_zynq', 'io_standard')] ==
              [z, ad, function, bank, direction, 'LVCMOS18'], name)
        p, q = small[z], large[z]
        check(p == q and p[3] == bank and p[-2:] == ['HR', 'NA'], f'CLG400 {z}: {p} / {q}')
        check(p[1] == functions['U1.' + z] == r['zynq_pin'] and p[1].startswith('IO_'), z)
        if z in ('K17', 'H16', 'L16', 'J18'):
            check(('_MRCC_' if z in ('K17', 'H16') else '_SRCC_') in p[1], z)
        chip_pin = 'U43.' + ad
        check(functions[chip_pin].split('/')[0] == function, chip_pin)
        members = {'U1.' + z}
        if name == 'RF_RESET_B':
            members.update({'R564.1', 'U44.1'})
            check(chips['U44'].findtext('value') == 'SN74AUP1G08DBVR', 'U44')
            exact('/08_AD9364_Power/AD_POR_N', {'U42.1', 'R567.2', 'U44.2'})
            exact('/08_AD9364_Power/AD_RST_N', {'U44.4', 'R563.2', chip_pin})
        else:
            direct.add(ad)
            members.add(chip_pin)
        if name in biases:
            members.add(biases[name])
        exact(name, members)
        report.append([name, z, bank, p[1], q[1], direction, ad, functions[chip_pin],
                       pins[chip_pin], biases.get(name, ''), 'via U44' if ad == 'K5' else 'direct'])
    check(len(report) == 39 and len(direct) == 38, 'Количество сигналов')
    check(len(ad_pins) == 57 and direct | grounded | unused == set(ad_pins), 'Секции U43A/B')
    for ball, row in ad_pins.items():
        key = 'U43.' + ball
        check(functions[key] == row['name'] and types[key].split('+')[0] == row['pin_type'], key)
        if ball in grounded:
            check(pins[key] == 'GND', key)
        if ball in unused:
            nc(key)
            check(types[key] == 'output+no_connect', key)
    if output:
        with output.open('w', newline='', encoding='utf-8') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            writer.writerow(['signal', 'U1_ball', 'bank', 'XC7Z010_CLG400', 'XC7Z020_CLG400',
                             'Zynq_direction', 'U43_ball', 'AD9364_pin', 'U43_net', 'bias_pin', 'path'])
            writer.writerows(report)
    print('PASS 06 — 39 общих назначений CLG400, 38 прямых цепей и сброс через U44.')
    print('PASS 06 — все 57 выводов U43A/B, питание банков 34/35, H12, GND, NC и R570–R577.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--netlist', required=True, type=Path)
    parser.add_argument('--csv', type=Path, help='Записать сопоставление проверенных цепей')
    args = parser.parse_args()
    validate(args.netlist, args.csv)
