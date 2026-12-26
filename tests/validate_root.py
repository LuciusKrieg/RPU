#!/usr/bin/env python3
"""Проверка проводов корня, вложенных портов USB и состава цепей по экспорту KiCad."""
import argparse
import csv
import gzip
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

from validate_common_io import check

PROJECT = Path(__file__).resolve().parents[1]
HW = PROJECT / 'hardware'
sys.path.insert(0, str(PROJECT / 'scripts'))
from sexpr import get, load


def read_netlist(path):
    with (gzip.open if path.suffix == '.gz' else open)(path, 'rb') as stream:
        xml = ET.parse(stream)
    components, nets, contacts = {}, {}, set()
    for c in xml.findall('./components/comp'):
        ref = c.get('ref')
        check(ref not in components, f'Повтор позиции {ref}')
        components[ref] = (
            c.findtext('value'), c.findtext('footprint'),
            c.find('libsource').get('lib'), c.find('libsource').get('part'),
            tuple(sorted(c.findtext('tstamps').split())),
            tuple(sorted(p.get('name') for p in c.findall('property')
                         if p.get('name') in {'dnp', 'exclude_from_bom', 'exclude_from_board'}))
        )
    for n in xml.findall('./nets/net'):
        name = n.get('name')
        check(name not in nets, f'Повтор цепи {name}')
        pins = {}
        for terminal in n.findall('node'):
            pin = f"{terminal.get('ref')}.{terminal.get('pin')}"
            check(pin not in contacts, f'Повтор контакта {pin}')
            contacts.add(pin)
            pins[pin] = (terminal.get('pinfunction'), terminal.get('pintype'))
        nets[name] = (n.get('class'), pins)
    return components, nets


def position(node):
    return tuple(map(Decimal, node[1:3]))


def at(node):
    return position(get(node, 'at')[0])


def sheet_name(sheet):
    return next(p[2] for p in get(sheet, 'property') if p[1] == 'Sheetname')


def check_usb(usb, external):
    """На 10A и 10B сравниваем все порты, для сквозных проверяем и провод на 10."""
    ports = {u[1]: u for u in get(usb, 'hierarchical_label')}
    wires = Counter(frozenset(map(position, get(get(w, 'pts')[0], 'xy')))
                    for w in get(usb, 'wire'))
    sub = {sheet_name(s): s for s in get(usb, 'sheet')}
    check(set(sub) == {'10A_FIFO', '10B_PD'}, 'Вложенные листы USB')
    thru = {n for n in external if n.startswith('FIFO_')} | {'PD_VSNK', 'PDO2_N', '+3V3_AON'}
    check(len(thru) == 45, '42 линии FIFO и 3 цепи PD')
    seen = set()
    for name, sheet in sub.items():
        child = load(HW / 'schematics' / f'{name}.kicad_sch')
        actual = Counter((u[1], get(u, 'shape')[0][1]) for u in get(child, 'hierarchical_label'))
        check(Counter((p[1], p[2]) for p in get(sheet, 'pin')) == actual, name)
        for pin in get(sheet, 'pin'):
            net = pin[1]
            if net in thru:
                check(net not in seen and net in ports, net)
                check((name == '10A_FIFO') == net.startswith('FIFO_'), net)
                check(pin[2] == get(ports[net], 'shape')[0][1] == external[net], net)
                check(wires[frozenset((at(pin), at(ports[net])))] == 1, f'{name} → 10: {net}')
                seen.add(net)
    check(seen == thru, f'Нет сквозных связей {thru - seen}')


def routes(root, nets):
    # Проверяем каждую непрерывную линию до объединения одноимённых меток KiCad.
    graph, tags, pins, interface = defaultdict(set), {}, {}, defaultdict(list)
    for wire in get(root, 'wire'):
        a, b = map(position, get(get(wire, 'pts')[0], 'xy'))
        check((a[0] == b[0]) != (a[1] == b[1]), f'Геометрия {a} → {b}')
        check(b not in graph[a], f'Повтор провода {a} → {b}')
        graph[a].add(b)
        graph[b].add(a)
    for tag in get(root, 'global_label'):
        p = at(tag)
        check(p in graph and p not in tags, f'Метка {tag[1]}')
        tags[p] = tag[1]
    for sheet in get(root, 'sheet'):
        name = sheet_name(sheet)
        if name == '10_USB':
            check_usb(load(HW / 'schematics/10_USB.kicad_sch'),
                      {p[1]: p[2] for p in get(sheet, 'pin')})
        for pin in get(sheet, 'pin'):
            n, ty = pin[1:3]
            p = at(pin)
            check(p in graph and p not in pins, f'Вывод {name}.{n}')
            pins[p] = n
            interface[n].append((name, ty))
    check(not pins.keys() & tags.keys(), 'Метка перекрывает вывод листа')
    remaining = set(graph)
    direct = 0
    while remaining:
        todo, group = [next(iter(remaining))], set()
        while todo:
            p = todo.pop()
            if p not in group:
                group.add(p)
                todo.extend(graph[p] - group)
        remaining -= group
        labels = [tags[p] for p in group if p in tags]
        ends = [pins[p] for p in group if p in pins]
        check(len(labels) == 1 and len(ends) in (1, 2) and set(ends) == set(labels),
              f'Цепь корня {labels} / {ends}')
        check(all(len(graph[p]) == (1 if p in pins else 2) for p in group - tags.keys()),
              f'Обрыв или ветвление {labels}')
        check(len(graph[next(p for p in group if p in tags)]) == len(ends), labels)
        direct += len(ends) == 2
    for name, endpoints in interface.items():
        check(name in nets and len(nets[name][1]) >= 2, f'Нет контактов {name}')
        check(sum(ty == 'output' for _, ty in endpoints) <= 1, f'Конфликт выходов {name}')
    print(f'PASS — {len(pins)} выводов, {len(interface)} имён, {direct} прямых связей, '
          '45 сквозных цепей USB.')
    return interface


def run(args):
    components, nets = read_netlist(args.netlist)
    interface = routes(load(HW / 'RPU-1.kicad_sch'), nets)
    if args.before:
        original, previous = read_netlist(args.before)
        for title, old, new in [('Компоненты', original, components), ('Цепи', previous, nets)]:
            delta = [k for k in old.keys() | new.keys() if old.get(k) != new.get(k)]
            check(not delta, f'{title} изменились ({len(delta)}) — {sorted(delta)[:12]}')
        count = sum(len(pins) for _, pins in nets.values())
        print(f'PASS — совпали {len(components)} позиций, {len(nets)} цепей и {count} контактов.')
    if args.csv:
        with args.csv.open('w', encoding='utf-8', newline='') as stream:
            out = csv.writer(stream, lineterminator='\n')
            out.writerow(['net', 'sheet_ports', 'contact_count', 'contacts'])
            for n, endpoints in sorted(interface.items()):
                contacts = sorted(nets[n][1])
                ports = ' '.join(f'{s}({ty})' for s, ty in sorted(endpoints))
                out.writerow([n, ports, len(contacts), ' '.join(contacts)])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--netlist', required=True, type=Path)
    parser.add_argument('--before', type=Path, help='Исходный KiCad XML или XML.gz')
    parser.add_argument('--csv', type=Path, help='Сохранить карту межлистовых соединений')
    run(parser.parse_args())

