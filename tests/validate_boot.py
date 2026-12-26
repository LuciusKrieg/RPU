"""Cross-check sheet 12, PS straps and storage footprints in KiCad XML."""
import argparse
import csv
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/'scripts'))
from sexpr import load, get

parser = argparse.ArgumentParser()
parser.add_argument('--netlist', required=True)
xml = ET.parse(parser.parse_args().netlist)
nets = {n.get('name'):{x.get('ref')+'.'+x.get('pin') for x in n}
        for n in xml.findall('./nets/net')}
pins = {x:n for n,nn in nets.items() for x in nn}
parts = {c.get('ref'):c for c in xml.findall('./components/comp')
         if c.find('sheetpath').get('names') == '/12_Boot_Storage/'}
with (root/'hardware/bom/boot12.csv').open() as f:
    bom = {r['reference']:r for r in csv.DictReader(f)}
assert len(parts) == 14 and parts.keys() == bom.keys()
pads = {}
for ref,c in parts.items():
    for key in ('value','footprint'):
        assert c.findtext(key) == bom[ref][key], (ref,key)
    lib,foot = c.findtext('footprint').split(':')
    mod = load(root/'hardware/libraries/footprints'/(lib+'.pretty')/(foot+'.kicad_mod'))
    pads[ref] = get(mod,'pad')
    symbol = c.find('libsource').get('part')
    part = xml.find(f"./libparts/libpart[@lib='{lib}'][@part='{symbol}']")
    assert {p[1] for p in pads[ref] if p[1]} == {p.get('num') for p in part.findall('./pins/pin')}, ref

for name, members in {
    'QSPI_CS_B':'U1.A7 U40.7 R540.2', 'QSPI_SCK':'U1.A5 U40.16 R9.1',
    'QSPI_DQ[0]':'U1.B8 U40.15 R5.1', 'QSPI_DQ[1]':'U1.D6 U40.8 R6.1',
    'QSPI_DQ[2]':'U1.B7 U40.9 R7.1', 'QSPI_DQ[3]':'U1.A6 U40.1 R8.1',
    'PS_POR_B':'U1.C7 U36.1 TP40.1 R442.2 U40.3',
    'SD0_CLK':'U1.D14 R541.1', '/12_Boot_Storage/SD_CLK_CARD':'R541.2 J4.5 U41.14',
    'SD0_CMD':'U1.C17 J4.3 R542.2 U41.13',
    'SD0_D[0]':'U1.E12 J4.7 R543.2 U41.12',
    'SD0_D[1]':'U1.A9 J4.8 R544.2 U41.11',
    'SD0_D[2]':'U1.F13 J4.1 R545.2 U41.9',
    'SD0_D[3]':'U1.B15 J4.2 R546.2 U41.8',
}.items():
    assert nets[name] == set(members.split()), name
assert set('U40.2 J4.4 R540.1'.split()) <= nets['+3V3_MIO']
assert set('U40.10 J4.6 J4.9 U41.5 U41.10'.split()) <= nets['GND']
for i in range(830,834):
    assert pins[f'C{i}.1'] == '+3V3_MIO' and pins[f'C{i}.2'] == 'GND'
for i in range(542,547):
    assert pins[f'R{i}.1'] == '+3V3_MIO' and bom[f'R{i}']['value']=='47k'
assert bom['R540']['value']=='10k' and bom['R541']['value']=='0R'
assert bom['U40']['value']=='W25Q256JVFAQ'
for ref,numbers in [('U40',[4,5,6,11,12,13,14]), ('U41',[1,2,3,4,6,7])]:
    for i in numbers:
        name = pins.get(f'{ref}.{i}')
        assert name is None or (name.startswith('unconnected-') and len(nets[name]) == 1)
def coords(p,field):
    return tuple(map(float,get(p,field)[0][1:3]))
for p in pads['U41']:
    i = int(p[1])
    assert coords(p,'size') == (.5,.2)
    assert coords(p,'at') == ((-.625,(i-4)*.5) if i<=7 else (.625,(11-i)*.5))
assert len([p for p in pads['J4'] if p[1]=='9']) == 4
for p in pads['J4']:
    if p[1] in list('12345678'):
        x,y = coords(p,'at')
        assert abs(x+3.2-1.1*(int(p[1])-1)) < .001 and y == -1.55
for p in pads['U40']:
    i = int(p[1])
    x,y = coords(p,'at')
    assert x == (-4.65 if i<=8 else 4.65)
    assert abs(y - 1.27*((i-4.5) if i<=8 else (12.5-i))) < .001
print('PASS: storage BOM, flash, boot nets, SD0, six ESD channels, supplies and pad geometry.')
