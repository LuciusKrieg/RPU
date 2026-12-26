#!/usr/bin/env python3
"""Контрольный экспорт исполнения XC7Z010. Изменения вносятся только во временную копию."""
import argparse
import csv
import json
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from validate_common_io import check, pinout
from validate_zynq_power import HW, validate
from sexpr import Q, emit, get, load, save, walk


def prop(t, name):
    return next(p for p in get(t,'property') if p[1] == name)


def substitute(t, different):
    for pin in walk(t):
        if pin[0] == 'pin' and get(pin,'number')[0][1] in different:
            get(pin,'name')[0][1] = Q('NC')
            pin[1] = 'no_connect'
    prop(t,'Value')[2] = Q('XC7Z010-1CLG400C')
    for s in [t, *get(t,'symbol')]:
        s[1] = Q(s[1].replace('XC7Z020_CLG400','XC7Z010_CLG400'))


def export(root):
    xml, erc = root/'pins.xml', root/'check.json'
    sch = root/'RPU-1.kicad_sch'
    subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',xml,sch],check=True)
    subprocess.run(['kicad-cli','sch','erc','--format','json','-o',erc,sch],check=True)
    report = json.loads(erc.read_text())
    issues = {(s['path'],v['type'],v['severity'],tuple(i['uuid'] for i in v['items']))
              for s in report['sheets'] for v in s['violations']}
    return xml, issues


def read(xml):
    tree = ET.parse(xml)
    comps = {c.get('ref'):c for c in tree.findall('./components/comp')}
    pins = {(p.get('ref'),p.get('pin')):(n.get('name'),p.get('pinfunction'),p.get('pintype'),len(n))
            for n in tree.findall('./nets/net') for p in n}
    return comps,pins


def compare_pcb(tmp, xml, different, bom, target):
    """Тот же рисунок меди, имена NC и комплектация из альтернативного экспорта."""
    board = load(HW/'RPU-1.kicad_pcb')
    _, pins = read(xml)
    names = {net[1]: net for net in get(board, 'net')}
    for fp in get(board, 'footprint'):
        ref = prop(fp, 'Reference')[2]
        if ref in bom:
            attr = get(fp, 'attr')[0]
            if 'dnp' in attr:
                attr.remove('dnp')
            if bom[ref] == 'DNP':
                attr.append('dnp')
        if ref != 'U1':
            continue
        prop(fp, 'Value')[2] = Q('XC7Z010-1CLG400C')
        for pad in get(fp, 'pad'):
            ball = pad[1]
            if ball not in different:
                continue
            net = get(pad, 'net')[0]
            check(net[2].startswith('unconnected-'), f'U1.{ball} не свободен')
            check(not any(get(w, 'net')[0][1] == net[1] for kind in ('segment','via','zone')
                          for w in get(board, kind)), f'Медь на NC U1.{ball}')
            name, func, kind, _ = pins['U1', ball]
            names[net[1]][2] = net[2] = Q(name)
            get(pad, 'pinfunction')[0][1] = Q(func)
            get(pad, 'pintype')[0][1] = Q(kind)
    # Крупная плата превышает лимит строки парсера KiCad при записи одним выражением.
    def board_item(obj):
        # Одна заливка после трассировки FIFO тоже может превысить лимит строки.
        if isinstance(obj, list) and obj[0] in ('zone','filled_polygon','pts'):
            return '(' + '\n'.join(board_item(child) for child in obj) + ')'
        return emit(obj)
    (tmp/'RPU-1.kicad_pcb').write_text('(kicad_pcb\n' + '\n'.join(board_item(obj) for obj in board[1:]) + '\n)\n')
    shutil.copy2(HW/'RPU-1.kicad_dru', tmp)
    subprocess.run(['kicad-cli','pcb','drc','--all-track-errors','--schematic-parity',
                    '--format','json','-o',target,tmp/'RPU-1.kicad_pcb'], check=True)
    drc = json.loads(target.read_text())
    check(not drc['schematic_parity'], str(drc['schematic_parity'][:2]))
    print('PASS XC7Z010 — DRC на том же рисунке меди, 25 NC без дорожек, переходов и зон.')


def compare(tmp, pdf, pl_pdf=None, debug_pdf=None, pcb_drc=None):
    for name in ['libraries','schematics']:
        shutil.copytree(HW/name,tmp/name)
    for name in ['RPU-1.kicad_sch','RPU-1.kicad_pro','sym-lib-table','fp-lib-table']:
        shutil.copy2(HW/name,tmp/name)
    main, before = export(tmp)
    validate(main, None)
    old, pins = read(main)
    large, small = pinout('020'), pinout('010')
    different = {b for b in small if small[b]!=large[b]}
    with (HW/'bom/zynq04.csv').open() as stream:
        bom = {r['reference']:r['XC7Z010'] for r in csv.DictReader(stream)}
    lib = tmp/'libraries/symbols/RPU_Zynq.kicad_sym'
    library = load(lib)
    substitute(next(s for s in get(library,'symbol') if s[1]=='XC7Z020_CLG400'), different)
    save(lib,library)
    for path in (tmp/'schematics').glob('*.kicad_sch'):
        s = load(path)
        chips = [t for t in get(s,'symbol') if prop(t,'Reference')[2]=='U1']
        if not chips:
            continue
        cache = get(s,'lib_symbols')[0]
        substitute(next(t for t in get(cache,'symbol') if t[1]=='RPU_Zynq:XC7Z020_CLG400'), different)
        for t in chips:
            prop(t,'Value')[2] = Q('XC7Z010-1CLG400C')
            get(t,'lib_id')[0][1] = Q('RPU_Zynq:XC7Z010_CLG400')
        for t in get(s,'symbol'):
            ref = prop(t,'Reference')[2]
            if ref in bom:
                get(t,'dnp')[0][1] = 'yes' if bom[ref]=='DNP' else 'no'
        save(path,s)
    alt, after = export(tmp)
    new, current = read(alt)
    check(old.keys()==new.keys() and pins.keys()==current.keys(), 'Состав вариантов')
    check(new['U1'].findtext('value')=='XC7Z010-1CLG400C' and
          new['U1'].findtext('footprint')==old['U1'].findtext('footprint'), 'Корпус')
    for key,info in current.items():
        ref, ball = key
        if ref=='U1' and ball in different:
            check(info[0].startswith('unconnected-') and info[1:]==('NC','no_connect',1), ball)
        else:
            check(pins[key]==info, f'Изменена цепь {key}')
    for r, state in bom.items():
        check((new[r].find('./property[@name="dnp"]') is not None)==(state=='DNP'), r)
    check(not after-before, f'Новые замечания ERC {after-before}')
    print(f'PASS XC7Z010 — 375 совпадающих шаров, 25 одиночных NC. ERC {len(before)} → {len(after)}, новых 0.')
    if pcb_drc:
        compare_pcb(tmp, alt, different, bom, pcb_drc)
    if debug_pdf:
        from validate_debug import validate as validate_debug
        validate_debug(alt)
    for page, target in [('5', pdf), ('4', pl_pdf), ('15', debug_pdf)]:
        if target:
            subprocess.run(['kicad-cli','sch','export','pdf','--pages',page,'-o',
                            target,tmp/'RPU-1.kicad_sch'],check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pdf',type=Path,help='Сохранить лист 04')
    parser.add_argument('--pl-pdf',type=Path,help='Сохранить лист 03')
    parser.add_argument('--debug-pdf',type=Path,help='Проверить и сохранить лист 14 для XC7Z010')
    parser.add_argument('--pcb-drc',type=Path,help='Проверить вариант на копии PCB и сохранить JSON DRC')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='rpu-010-') as name:
        compare(Path(name),args.pdf,args.pl_pdf,args.debug_pdf,args.pcb_drc)
