"""Audit PS clock, reset, boot selection and all 54 MIO against fresh KiCad XML."""
import argparse
import csv
from pathlib import Path
import xml.etree.ElementTree as ET
from validate_common_io import pinout

parser = argparse.ArgumentParser()
parser.add_argument('--netlist', required=True)
xml = ET.parse(parser.parse_args().netlist)
root = Path(__file__).resolve().parents[1]
nets = {n.get('name'):{x.get('ref')+'.'+x.get('pin') for x in n}
        for n in xml.findall('./nets/net')}
pins = {x:n for n,nn in nets.items() for x in nn}
parts = {c.get('ref'):c for c in xml.findall('./components/comp')}
with (root/'hardware/bom/ps02.csv').open() as f:
    bom = {r['reference']:r for r in csv.DictReader(f)}
assert len(bom) == 14
for ref, item in bom.items():
    for k in ('value','footprint'):
        assert parts[ref].findtext(k) == item[k], (ref,k)

main, alt = pinout('020'), pinout('010')
with (root/'hardware/pinout/mio-assignment.csv').open() as f:
    mio = {int(row['mio']):row for row in csv.DictReader(f)}
assert set(mio) == set(range(54))
reserved = {0,*range(9,28),46,47,50,51,53}
for i,r in mio.items():
    ball = r['ball']
    assert main[ball] == alt[ball] == f'PS_MIO{i}_{500 if i<16 else 501}'
    name = pins['U1.'+ball]
    if i in reserved:
        assert not r['assigned_signal'] and name.startswith('unconnected-') and len(nets[name]) == 1
    else:
        assert name == r['assigned_signal'], (i,name)
assert pins['U1.E11'].startswith('unconnected-')
for b,func in [('E7','CLK_500'),('C7','POR_B_500'),('B10','SRST_B_501'),('E11','MIO_VREF_501')]:
    assert main[b] == alt[b] == 'PS_'+func, b
for name, members in {
    'PS_CLK':'U1.E7 Y5.3', 'PS_POR_B':'TP40.1 R442.2 U1.C7 U36.1 U40.3',
    'PS_SRST_B':'TP41.1 R443.2 U1.B10', 'BOOT5_BIAS':'R8.2 JP1.2',
    'BOOT_VMODE0':'U1.D8 R10.1', 'BOOT_VMODE1':'U1.D5 R11.1',
}.items():
    assert nets[name] == set(members.split()), name
for net, members in {
    '+3V3_MIO':'Y5.4 R530.1 C820.1 R442.1 R443.1 JP1.1',
    'GND':'Y5.2 C820.2 TP42.1 JP1.3',
}.items():
    assert set(members.split()) <= nets[net], net
assert nets[pins['Y5.1']] == {'R530.2','Y5.1'}
assert bom['Y5']['value'] == 'SiT8008BI-12-33E-33.333333'
assert bom['C820']['value'] == '100nF' and bom['R530']['value'] == '10k'
for i in range(2,9):
    ref = f'R{i+3}'
    assert bom[ref]['value'] == '20k'
    assert pins[ref+'.1'] == mio[i]['assigned_signal']
    assert pins[ref+'.2'] == ('BOOT5_BIAS' if i == 5 else 'GND')
print('PASS: MIO0..53, 010/020 maps, PS clock, POR, SRST, boot straps and JP1.')
