#!/usr/bin/env python3
"""Проверка первой полной компоновки RPU-D1, нужен модуль pcbnew KiCad 9."""
import argparse
import csv
import gzip
import json
import math
import re
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

import pcbnew
from validate_root import HW, PROJECT, check, get, load, read_netlist

DATA = PROJECT / 'docs/validation/placement'
BASE = DATA.parent / 'root'
PCB = HW / 'RPU-1.kicad_pcb'


def compare_xml(netlist):
    original, nets = read_netlist(BASE / 'before.xml.gz')
    current, actual = read_netlist(netlist)
    value, footprint, *rest = original['Y4']
    check(footprint is None, 'Неизвестный исходный корпус Y4')
    original['Y4'] = (value, 'RPU_Clock:Abracon_ABM3_5032_2P', *rest)
    for ref in ('R432', 'R433'):
        value, *rest = original[ref]
        check(value == '10k 0.1%', f'Неизвестный исходный номинал {ref}')
        original[ref] = ('499R 0.01%', *rest)
    # Только два новых компонента. Все исходные идентификаторы и выводы сохраняются.
    original.update({
        'U54': ('TPS3808G33DBVR', 'RPU_Power:TI_DBV0006A', 'RPU_Power', 'TPS3808G33DBVR',
                ('d3a8919d-c271-5200-90fb-1184028a798f',), ()),
        'C336': ('100nF 10V X7R', 'RPU_USB:C_0402_1005Metric', 'RPU_USB', 'C',
                 ('4e8056c9-1922-5a32-a821-347ac231bd81',), ()),
    })
    nets['+3V3_USB'][1]['U54.5'] = ('SENSE', 'input')
    nets['+5V_USB_PROTECTED'][1].update({'U54.6': ('VDD', 'power_in'), 'U54.3': ('MR_N', 'input'),
                                        'C336.1': (None, 'passive')})
    nets['GND'][1].update({'U54.2': ('GND', 'power_in'), 'C336.2': (None, 'passive')})
    nets['/10_USB/HUB_VBUS_DET'][1]['U54.1'] = ('RESET_N', 'open_collector')
    nets['unconnected-(U54-CT-Pad4)'] = ('Default', {'U54.4': ('CT', 'passive+no_connect')})
    from validate_port_control import update_contract
    update_contract(original, nets)
    check(original["R112"][0] == "10k", "Исходная подтяжка RESETB")
    original["R112"] = ("1k 1%", *original["R112"][1:])
    nets["GND"][1]["R112.1"] = nets["+3V3_MIO"][1].pop("R112.1")
    from validate_ft2232 import contract
    contract(original, nets)
    check(original == current, 'Изменения позиций вне согласованного перечня')
    check(nets == actual, 'Есть изменения цепей исходной схемы')
    print(f'PASS — {len(nets)} цепей, {sum(len(p) for _, p in nets.values())} контактов. Добавлены U59, R125, C344, C345 и кварц Y3. Изменены корпус Y4 и номиналы R432/R433. Добавлены U54, C336 и цепи PRT_CTL1–3. Изменены R200, R437 и подтяжка RESETB R112.')


def bga(board):
    distances = defaultdict(list)
    ids = {}
    for ref in ('U1', 'U2', 'U3'):
        f = board.FindFootprintByReference(ref)
        ids[ref] = f.m_Uuid.AsString(), f.GetPath().AsString()
        for p in f.Pads():
            net = p.GetNetname()
            ids[ref, p.GetNumber()] = p.m_Uuid.AsString(), net
            if re.fullmatch(r'DDR_(?:DQ|DQS_[PN]|DM)\[\d+\]', net):
                pos = p.GetPosition()
                distances[net].append((pos.x, pos.y))
    check(len(distances) == 44 and all(len(v) == 2 for v in distances.values()), 'Состав DDR')
    lengths = [math.dist(a, b) / 1e6 for a, b in distances.values()]
    return ids, mean(lengths), max(lengths)


def compare_board(board):
    with tempfile.TemporaryDirectory() as tmp:
        before = Path(tmp) / 'before.kicad_pcb'
        before.write_bytes(gzip.decompress((DATA / 'before.kicad_pcb.gz').read_bytes()))
        old, avg0, max0 = bga(pcbnew.LoadBoard(str(before)))
        source = load(before)
    ids, avg1, max1 = bga(board)
    check(old == ids and len(ids) == 595, 'Изменились UUID, пути или цепи трёх BGA')
    check(avg1 < avg0 and max1 < max0, 'Проверьте положение DDR')
    print('PASS — U1/U2/U3, 592 площадки. По прямой между центрами 44 пар DQ/DQS/DM '
          f'среднее {avg0:.2f} → {avg1:.2f} мм, максимум {max0:.2f} → {max1:.2f} мм.')
    pcb = load(PCB)
    for item in ('setup', 'general'):
        check(get(pcb, item) == get(source, item), f'Изменены параметры {item}')
    layers = get(source, 'layers')[0]
    pos = next(i for i, row in enumerate(layers) if isinstance(row, list) and row[1] == 'B.Cu')
    layers[pos:pos] = [['16', 'In7.Cu', 'signal'], ['18', 'In8.Cu', 'signal']]
    check(get(pcb, 'layers') == [layers] and board.GetCopperLayerCount() == 10, 'Стек Fly-by')
    print('INFO — неразведённых соединений по модели связности KiCad',
          board.GetConnectivity().GetUnconnectedCount(False))
    return pcb


def verify_map(board, filename):
    with filename.open(newline='') as f:
        rows = list(csv.DictReader(f))
    by_ref = {r['ref']: r for r in rows}
    check(len(rows) == len(by_ref) == len(board.GetFootprints()) == 634, 'Состав CSV')
    for f in board.GetFootprints():
        r = by_ref[f.GetReference()]
        pos = f.GetPosition()
        check((float(r['x_mm']), float(r['y_mm'])) == (pos.x / 1e6, pos.y / 1e6)
              and float(r['angle_deg']) == f.GetOrientationDegrees()
              and r['side'] == ('B' if f.IsFlipped() else 'F')
              and bool(int(r['dnp'])) == f.IsDNP()
              and r['value'] == f.GetValue() and r['sheet'] == f.GetSheetname()
              and r['footprint'] == f.GetFPIDAsString(), f"CSV {r['ref']}")
    sides = Counter(r['side'] for r in rows)
    print(f"PASS — все координаты, углы, стороны, DNP и корпуса. F.Cu {sides['F']}, B.Cu {sides['B']}.")


def bga_clearances(board):
    """На свободном месте между четырьмя шарами пробуем минимальный сквозной переход.
    По оборотной стороне отдельно считаем проекции на прямоугольники площадок.
    """
    cfg = json.loads(PCB.with_suffix('.kicad_pro').read_text())
    rules = cfg['board']['design_settings']['rules']
    gap = next(c['clearance'] for c in cfg['net_settings']['classes'] if c['name'] == 'Default')
    drill = rules['min_through_hole_diameter']
    via = max(rules['min_via_diameter'], drill + 2 * rules['min_via_annular_width'])
    print(f'INFO — переход {via:g}/{drill:g} мм, класс Default {gap:g} мм, '
          f"минимум по отверстию {rules['min_hole_clearance']:g} мм. Локальные правила см. в .kicad_dru.")
    boxes = []
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if p.IsOnLayer(pcbnew.B_Cu):
                b = p.GetBoundingBox()
                boxes.append((b.GetLeft(), b.GetRight(), b.GetTop(), b.GetBottom()))
    for ref in ('U1', 'U2', 'U3', 'U43'):
        pads = list(board.FindFootprintByReference(ref).Pads())
        check(all(p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE for p in pads), ref)
        diam, = {p.GetSize().x / 1e6 for p in pads}
        xy = {(p.GetPosition().x, p.GetPosition().y) for p in pads}
        step = min(x2-x for x, y in xy for x2, y2 in xy if y == y2 and x2 > x)
        centers = [(x+step//2, y+step//2) for x, y in xy
                   if {(x+step, y), (x, y+step), (x+step, y+step)} <= xy]
        check(centers, f'Не найдены группы из четырёх площадок {ref}')
        distance = step / 1e6 / math.sqrt(2) - diam/2
        covered = sum(any(l <= x <= r and t <= y <= b for l, r, t, b in boxes)
                      for x, y in centers)
        print(f'{ref} — шаг {step/1e6:g}, площадка Ø{diam:g}, зазоры '
              f'{distance-via/2:.4f} и {distance-drill/2:.4f} мм. '
              f'Центров в габаритах площадок B.Cu {covered}/{len(centers)}.')


def check_reports(pcb, drc, erc):
    # Проверяем происхождение замечаний. Наличие известных нарушений не разрешает выпуск.
    report = json.loads(drc.read_text())
    check(not report['schematic_parity'], 'Есть расхождения PCB со схемой')
    owners = {get(p, 'uuid')[0][1]: get(f, 'property')[0][2]
              for f in get(pcb, 'footprint') for p in get(f, 'pad')}
    owners.update({get(z, 'uuid')[0][1]: 'Edge' for z in get(pcb, 'gr_line')
                   if get(z, 'layer')[0][1] == 'Edge.Cuts'})
    findings = Counter((n['type'], tuple(sorted(owners[i['uuid']] for i in n['items'])))
                       for n in report['violations'])
    check(findings == {('clearance', ('J3', 'J3')): 15,
                       ('copper_edge_clearance', ('J3', 'J3')): 3,
                       ('copper_edge_clearance', ('Edge', 'J5')): 5,
                       ('copper_edge_clearance', ('Edge', 'J6')): 5}, f'Изменился DRC {findings}')
    def issues(path):
        return Counter((s['uuid_path'], n['type'], n['severity'], tuple(sorted(i['uuid'] for i in n['items'])))
                       for s in json.loads(path.read_text())['sheets'] for n in s['violations'])
    baseline = issues(BASE / 'ERC.json')
    usb = '/e6b620cb-c97b-4c13-89d1-a3c28506bbb9'
    for pin in ('6156b6a6-ae89-4f68-ac31-79365fae1a48', 'd0997b4f-cf66-43c8-8814-42f28fad044a',
                '6c8f28a1-2eba-4545-84b6-d54d7d7d1637'):
        check(baseline.pop((usb, 'label_dangling', 'error', (pin,)), 0) == 1, pin)
    # KiCad привязывает замечания тех же входных шин к другим потребителям после установки ключей.
    usb_sheet = usb + '/181ec8c3-9a71-40a4-a146-44f1042e6de3'
    power = usb + '/7f7c5192-206d-4308-abff-8092ab6a0cd4'
    for old, sheet, new in [
        ('25a0c995-fcde-4eae-8cbd-11ea302277c4', usb_sheet, 'd5914efe-e07b-4bfb-a9f7-16eb581379d3'),
        ('64543cca-b20b-404b-a7d4-69823c05b5d3', power, '5ec9ec1b-21c6-4396-8ff9-9a170dae2497'),
    ]:
        check(baseline.pop((usb_sheet, 'power_pin_not_driven', 'error', (old,)), 0) == 1, old)
        baseline[sheet, 'power_pin_not_driven', 'error', (new,)] += 1
    check(issues(erc) == baseline, 'Изменения ERC')
    print(f"OPEN — ERC {sum(issues(erc).values())}, DRC {sum(findings.values())} на J3/J5/J6. Расхождений PCB со схемой 0.")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('netlist', 'csv', 'drc', 'erc'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    compare_xml(args.netlist)
    board = pcbnew.LoadBoard(str(PCB))
    pcb = compare_board(board)
    verify_map(board, args.csv)
    bga_clearances(board)
    check_reports(pcb, args.drc, args.erc)
