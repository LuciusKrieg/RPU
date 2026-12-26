"""Cross-check AD9364 power, the active symbol and local lands on native KiCad XML."""
import argparse
import csv
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/'scripts'))
from sexpr import get, load

parser = argparse.ArgumentParser()
parser.add_argument('--netlist', required=True)
xml = ET.parse(parser.parse_args().netlist)
nets = {n.get('name').removeprefix('/08_AD9364_Power/'):
        {x.get('ref')+'.'+x.get('pin') for x in n} for n in xml.findall('./nets/net')}
pins = {x:n for n,nn in nets.items() for x in nn}
parts = {c.get('ref'):c for c in xml.findall('./components/comp')}
with (root/'hardware/bom/rf08.csv').open() as f:
    bom = {r['reference']:r for r in csv.DictReader(f)}
assert len(bom) == 46
with (root/'hardware/pinout/ad9364_bbcz.csv').open() as f:
    pinmap = {p['ball']:p['name'] for p in csv.DictReader(f)}
assert len(pinmap) == 144
for ref,row in bom.items():
    c = parts[ref]
    for k in ('value','footprint'):
        assert c.findtext(k) == row[k], (ref,k)
    lib,foot = row['footprint'].split(':')
    mod = load(root/'hardware/libraries/footprints'/(lib+'.pretty')/(foot+'.kicad_mod'))
    pads = get(mod,'pad')
    src = c.find('libsource')
    part = xml.find("./libparts/libpart[@lib='%s'][@part='%s']" % (src.get('lib'),src.get('part')))
    functions = {p.get('num'):p.get('name') for p in part.findall('./pins/pin')}
    assert {p[1] for p in pads if p[1]} == set(functions), ref
    if ref == 'U43':
        assert functions == pinmap and len(pads) == 144
        for pad in pads:
            name = pad[1]
            x,y = map(float,get(pad,'at')[0][1:3])
            assert abs(x - .8*(int(name[1:])-6.5)) < 1e-6
            assert abs(y - .8*('ABCDEFGHJKLM'.index(name[0])-5.5)) < 1e-6
            assert pad[3]=='circle' and get(pad,'size')[0][1:] == ['0.3556','0.3556']
    if ref in ('U42','U44'):
        for pad in pads:
            assert get(pad,'size')[0][1:]==['1.1','0.6']
            assert abs(float(get(pad,'at')[0][1]))==1.3

a,d,v = '+1V3_RF_A','+1V3_RF_D','+1V8_PL_IO'
for name,balls in [(a,'B9 B10 E2 F2 J3 K3'),(d,'A7 A8 A9 A10 D2 D3 E3 F12 K4 B8'),(v,'H12')]:
    assert {p[4:] for p in nets[name] if p.startswith('U43.')} == set(balls.split()), name
grounds = {k for k,n in pinmap.items() if n in ('VSSA','VSSD')}
assert len(grounds)==43 and all(pins['U43.'+k]=='GND' for k in grounds|{'C4'})
for name,expected in {
    'AD_TX_VCO':'U43.B11 U43.A11 R560.1 C879.1',
    'AD_TX_VCO_RC':'R560.2 C880.1',
    'AD_RX_VCO':'U43.G2 U43.G3 R561.1 C881.1',
    'AD_RX_VCO_RC':'R561.2 C882.1',
    'AD_RBIAS':'U43.L4 R562.1',
    'AD_RST_N':'U43.K5 U44.4 R563.2',
    'RF_RESET_B':'U1.V12 U44.1 R564.1',
    'AD_POR_N':'R567.2 U42.1 U44.2',
    'AD_SENSE':'R565.2 R566.1 U42.5',
    'PG_RF':'R449.2 U38.5 U42.3',
    '/13_Power_Management/PG_MAIN':'R453.2 U39.5 U38.7',
}.items():
    assert nets[name] == set(expected.split()), name
for name,members in {
    d:'R453.1 R565.1 U39.1 U39.2', a:'U38.1 U38.2',
    v:'R563.1 R567.1 U44.5 C884.1', '+3V3_AON':'U42.6 C883.1 R449.1',
    'GND':'R562.2 R564.2 R566.2 U42.2 U44.3',
}.items():
    assert set(members.split()) <= nets[name], name
assert pins['U42.4'].startswith('unconnected-')
for i,value in enumerate(['1R 1%','1R 1%','14.3k 1%','10k','1k','20k 0.1%','10k 0.1%','2.2k'],560):
    assert bom[f'R{i}']['value']==value
caps = (['100nF']*6 + ['10uF 10V']*2 + ['1uF']*2 + ['10nF']*2 +
        ['100nF']*10 + ['1uF']*3 + ['100nF','1uF','10nF','10uF 10V'] +
        ['1nF','1uF']*2 + ['100nF']*2)
for i,value in enumerate(caps,850):
    c = f'C{i}'
    assert bom[c]['value']==value and pins[c+'.2']=='GND', c
    if i < 879:
        assert pins[c+'.1'] == (a if i<862 else d if i<875 else v), c
print('PASS: AD9364 144 ball names and lands, 67 power-unit pins, VCO RC, bias, reset and sequencing.')
