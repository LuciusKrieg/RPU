"""Проверка цепей варианта USB Gen 1 через нативный XML KiCad 9."""
import csv
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

here = Path(__file__).resolve().parent
repo = here.parents[1]
with tempfile.TemporaryDirectory() as tmp:
    xml = Path(tmp) / 'usb.xml'
    subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '--format', 'kicadxml',
                    '-o', xml, here / 'hardware/RPU-1.kicad_sch'], check=True)
    root = ET.parse(xml)
    for check in ('validate_common_io.py', 'validate_structure.py'):
        subprocess.run(['python3', repo / 'tests' / check, '--netlist', xml], check=True)

nets = {}
for group in root.findall('./nets/net'):
    for node in group.findall('node'):
        key = node.get('ref') + '.' + node.get('pin')
        assert key not in nets, key
        nets[key] = group.attrib['name']

def same(*pins):
    assert len({nets[p] for p in pins}) == 1, pins

def isolated_pair(a, b):
    same(a, b)
    assert {p for p, net in nets.items() if net == nets[a]} == {a, b}, (a, b)

# Изменения относительно сохранённой карты USB2. Остальные цепи сохраняются.
changed = {'U5.' + str(i) for i in (1,2,3,4,6,7,8,9,17,18,34,47,48,50,51)}
changed |= {'J3.' + p for p in 'A2 A3 B2 B3 A10 A11 B10 B11'.split()} | {'R105.2'}
with (repo / 'docs/validation/usb-sheet/intended-pin-nets.csv').open() as f:
    for row in csv.DictReader(f):
        p = row['reference'] + '.' + row['pin']
        if p in changed:
            continue
        name = row['intended_net']
        assert (nets[p].startswith('unconnected-') if name == 'NC'
                else nets[p].split('/')[-1] == name), (p, name, nets[p])

for pin, mux in zip('A2 A3 B11 B10 B2 B3 A11 A10'.split(), range(19,11,-1)):
    isolated_pair('J3.' + pin, f'U9.{mux}')
for a,b in [('U9.7','U5.50'),('U9.8','U5.51'),('U5.1','U8.23'),('U5.2','U8.25'),
            ('U5.8','U6.18'),('U5.9','U6.19'),('U5.17','U4.8'),('U5.18','U4.7')]:
    isolated_pair(a,b)
values = {c.get('ref'): c.findtext('value') for c in root.findall('./components/comp')}
for cap,a,b in [(400,'U5.4','U8.34'),(401,'U5.3','U8.35'),(402,'U5.7','U8.31'),
                (403,'U5.6','U8.32'),(420,'U9.3','U5.47'),(421,'U9.4','U5.48')]:
    isolated_pair(a, f'C{cap}.1')
    isolated_pair(b, f'C{cap}.2')
    assert values[f'C{cap}'] == '100nF'
same('U5.41','R105.1')
same('R105.2','U5.16','U5.24','U5.25','U9.6','U8.20','U8.24','U8.38','U8.28')
assert values['R105'] == '10k 1%'
same('U8.39','U8.2','U8.3','U8.30','U8.33','U8.48','C419.1')
same('U8.37','R200.2','R201.1')
same('U8.77','U9.21','U9.5','U9.11','U9.20','U5.57','R201.2','C419.2')
for i in [14,49,59,68]:
    assert nets[f'U8.{i}'] == '+1V8_PL_IO'
for i, pin in enumerate([*range(40,48),*range(50,58),*range(60,68),*range(69,77)]):
    assert nets[f'U8.{pin}'] == f'FIFO_DATA_{i}'
for i in range(4):
    assert nets[f'U8.{4+i}'] == f'FIFO_BE_{i}'
print('PASS: USB2, обе ориентации SS, P1–P4, питание U8/U9 и метки DATA/BE.')
