"""Check sheet 13 in a fresh KiCad XML export. No electrical sign-off."""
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
nets = {n.get('name').removeprefix('/13_Power_Management/'):
        {x.get('ref')+'.'+x.get('pin') for x in n} for n in xml.findall('./nets/net')}
pins = {pin: name for name, members in nets.items() for pin in members}
parts = {c.get('ref'): c for c in xml.findall('./components/comp')
         if c.find('sheetpath').get('names') == '/13_Power_Management/'}
with (root/'hardware/bom/power-sheet.csv').open() as stream:
    bom = {r['reference']:r for r in csv.DictReader(stream)}
assert parts.keys() == bom.keys() and len(parts) == 178
assert not {'U27','L24','C639','C640','C641','C642','C643','R417','R418','R419'} & parts.keys()
assert not {'PG_RAM','+1V0_BRAM'} & nets.keys()
assert {r for r,c in parts.items() if c.find('./property[@name="dnp"]') is not None} == {'C628','C629'}
assert {'U1.G11','U1.H10','L23.2','C626.1','C627.1','C628.1','C629.1'} <= nets['+1V0_PL']
pads = {}
for ref, c in parts.items():
    assert bom[ref]['assembly'] == ('DNP' if ref in ('C628','C629') else 'FIT')
    for key in ('value', 'footprint'):
        assert c.findtext(key) == bom[ref][key], (ref,key)
    fp = c.findtext('footprint')
    if fp not in pads:
        lib, file = fp.split(':')
        mod = load(root/'hardware/libraries/footprints'/(lib+'.pretty')/(file+'.kicad_mod'))
        pads[fp] = {p[1] for p in get(mod,'pad') if p[1]}
    part = c.find('libsource').get('part')
    symbol = xml.find(f"./libparts/libpart[@lib='RPU_Power'][@part='{part}']")
    assert pads[fp] == {p.get('num') for p in symbol.findall('./pins/pin')}, ref

for name, members in {
    'PDO2_N':'R309.2 TP35.1 U10.20 U22.2',
    'RUN_15':'R400.2 U20.3 U21.1 U21.6 U22.4 U23.3 U24.3',
    'PG_5':'R407.2 U23.4 U24.4 U25.13 U26.15',
    'PG_CORE':'R414.2 U25.4 U26.16 U28.13',
    'PG_AUX':'R422.2 U28.4 U29.13 U30.13 U31.13 U32.13',
    'PG_IO':'R427.2 U29.4 U30.4 U31.4 U32.4 U33.7 U34.13 U37.13',
    'PG_HUB':'R436.2 U34.4 U35.13',
    'PG_SYS':'R441.2 U33.9 U35.4 U36.3',
    'PG_RF_PRE':'R446.2 U37.4 U39.7',
    'PG_MAIN':'R453.2 U39.5 U38.7',
    'PG_RF':'R449.2 U38.5 U42.3',
    'PS_POR_B':'R442.2 U1.C7 U36.1 TP40.1 U40.3',
    'PS_SRST_B':'R443.2 U1.B10 TP41.1',
}.items():
    assert nets[name] == set(members.split()), name
for name, members in {
    '+3V3_AON':'R309.1 R400.1 U20.1 U21.5 U22.5 U36.6',
    'DDR_VREF':'U33.6 U1.H6 U1.P6 U2.H1 U2.M8 U3.H1 U3.M8',
    'DDR_VTT':'U33.3 U33.5', '+1V35_DDR':'U33.2',
    '+3V3_CONFIG':'U33.10 R441.1 R427.1', '+3V3_MIO':'R442.1 R443.1',
    'RF_PRE':'U38.9 U38.10 U39.9 U39.10',
    'PL_LDO':'U26.17 R414.1 R415.1',
}.items():
    assert set(members.split()) <= nets[name], name

assert nets[pins['U36.4']] == {'U36.4','R452.1'}
assert pins['R452.2'] == '+3V3_AON' and bom['R452']['value'] == '100k'

def ratio(node, rail):
    resistors = [p.split('.')[0] for p in nets[node] if p.startswith('R')]
    ohms = {}
    for r in resistors:
        ends = {pins[r+'.1'],pins[r+'.2']} - {node}
        value = bom[r]['value'].split()[0]
        ohms[ends.pop()] = float(value[:-1]) * {'k': 1000, 'R': 1}[value[-1]]
    return 1 + ohms[rail]/ohms['GND']

for name, rail, vref, target in [
    ('UV_MON','PD_VSNK',.4,13.36), ('OV_MON','PD_VSNK',.4,16.88),
    ('PS_MON','+1V0_PS',.405,.91935), ('VTT_IN','+1V35_DDR',.675,1.35)]:
    assert abs(ratio(name,rail)*vref-target) < 1e-5, name

rails = ['SYS_5V','+5V_USB_PROTECTED','+1V0_PS','+1V0_PL',
         '+1V8_AUX','+3V3_MIO','+3V3_CONFIG','+1V8_PL_IO','+1V35_DDR',
         '+1V2_USB_HUB','+3V3_USB','RF_PRE','+1V3_RF_A','+1V3_RF_D']
for num, coil, rail, voltage in zip(
        [23,24,25,26,28,29,30,31,32,34,35,37,38,39],
        [20,21,22,23,25,26,27,28,29,30,31,32,None,None], rails,
        [5,5,1,1,1.8,3.3,3.3,1.8,1.35,1.2,3.35,1.8,1.3,1.3], strict=True):
    u = f'U{num}'
    vref = 1 if num < 25 else .6 if num == 26 else .8
    assert abs(vref*ratio(u+'_FB',rail)-voltage) < .02, u
    if num == 35:
        assert (bom['R437']['value'], bom['R438']['value']) == ('102k 0.1%', '32k 0.1%')
        assert abs(vref * ratio('U35_FB', rail) - 3.35) < 1e-6
    if num < 38:
        sw = (8,) if num < 25 else (6,7) if num == 26 else (1,2,3)
        switch = pins[f'L{coil}.1']
        assert nets[switch] == {f'L{coil}.1', *(f'{u}.{p}' for p in sw),
                                *{23:['C612.2'],24:['C620.2'],26:['C636.2']}.get(num,[])}, u
        assert pins[f'L{coil}.2'] == rail, u
    if num in [25,28,29,30,31,32,34,35,37]:
        assert pins[u+'.14'] == rail
        assert all(pins[f'{u}.{p}'] == ('SYS_5V' if num < 34 else '+5V_USB_PROTECTED')
                   for p in (10,11,12))
    if num >= 38:
        assert pins[u+'.1'] == pins[u+'.2'] == rail
print('PASS: power BOM, pin/pad sets, sequencing nets, reset, DDR references and nominal dividers.')
