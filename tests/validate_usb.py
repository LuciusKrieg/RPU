#!/usr/bin/env python3
"""Check native exported topology against USB/ULPI/debug interface requirements."""
from pathlib import Path
import csv,sys,xml.etree.ElementTree as E,collections,json
P=Path(__file__).resolve().parents[1];sys.path.insert(0,str(P/'scripts'))
from sexpr import load,get,walk
import subprocess, tempfile
D=P/'docs/validation/usb-sheet'
with tempfile.TemporaryDirectory() as work:
    xml = Path(work)/'usb.xml'
    subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',xml,P/'hardware/RPU-1.kicad_sch'],check=True)
    r=E.parse(xml).getroot()
pn={};nn={}
for net in r.findall('./nets/net'):
    name=net.attrib['name'];nn[name]={(x.attrib['ref'],x.attrib['pin']) for x in net.findall('node')}
    for member in nn[name]:assert member not in pn;pn[member]=name
def same(*pp):
    found={pn[(r,str(n))] for r,n in pp};assert len(found)==1,(pp,found)
def separate(*pp):assert len({pn[(r,str(n))] for r,n in pp})==len(pp),pp
# Host USB2 pairs through both ESD channels to hub, polarity preserved.
same(('J3','A6'),('J3','B6'),('U7',3));same(('U7',4),('U5',45))
same(('J3','A7'),('J3','B7'),('U7',1));same(('U7',6),('U5',46))
same(('U5',1),('U8',23));same(('U5',2),('U8',25))
same(('U5',8),('U6',18));same(('U5',9),('U6',19))
same(('U5',17),('U4',8));same(('U5',18),('U4',7))
separate(*[('U5',pin) for pin in (45,46,1,2,8,9,17,18)])
# Exact PS USB0 ULPI MIO allocation from the reviewed project master table.
for phy,soc in [(1,'A11'),(31,'C13'),(2,'E16'),(29,'C15'),(3,'A14'),(4,'D15'),(5,'A12'),(6,'F12'),(7,'C16'),(9,'A10'),(10,'E13'),(13,'C18'),(27,'C10')]:same(('U6',phy),('U1',soc))
same(('U6',32),('U6',11));same(('U6',8),('U6',14),('U6',33),('U5',52),('U5',57),('U4',13),('U4',10))
same(('U6',20),('U6',23));same(('U6',28),('U6',30))
separate(('U6',20),('U6',28),('U6',32),('U6',21),('U4',49),('U5',5),('U5',16),('U6',33))
# 14. Контакты после JP2–7 больше не выходят напрямую на Zynq.
debug = {'U4.24': 'DBG_EN_N'}
for ftdi, jumper, ball, signal, via, endpoint in [
    (16,2,'F9','DBG_TCK',('U51',3),('R624',2)),
    (17,3,'G6','DBG_TDI',('U51',4),('R625',2)),
    (19,4,'J6','DBG_TMS',('U51',5),('R626',2)),
    (18,5,'F6','DBG_TDO',('R627',1),('U51',11)),
    (38,6,'C12','DBG_TXD',('U52',3),('R628',2)),
    (39,7,'B12','DBG_RXD',('R629',1),('U52',13)),
]:
    same(('U4',ftdi),(f'JP{jumper}',1))
    same((f'JP{jumper}',2),via)
    same(endpoint,('U1',ball))
    separate(('U4',ftdi),(f'JP{jumper}',2),('U1',ball))
    debug[f'JP{jumper}.2'] = signal
for contact in 'U4.20 U4.31 U4.42 U4.56 C325.1 C326.1 C327.1 C328.1'.split():
    debug[contact] = '+3V3_P3'
for contact, net in debug.items():
    assert pn[tuple(contact.split('.'))] == net, contact
for y,ic,pin in [('Y1','U5',54),('Y2','U6',26)]:
    same((y,3),(ic,pin));same((y,1),(y,4),('U5',16))
# Preserve original USB2 endpoints except explicit SS, port and PD changes.
changed = {'U5.'+str(i) for i in [1,2,3,4,6,7,8,9,17,18,34,47,48,50,51]}
changed |= {'J3.'+k for k in 'A2 A3 B11 B10 B2 B3 A11 A10'.split()}
changed |= {'R105.2','U7.5','R107.1','R111.1'}

for row in csv.DictReader((D/'intended-pin-nets.csv').open()):
    if row['reference'] in ('R103','R104') or row['reference']+'.'+row['pin'] in changed:
        continue
    a=pn[row['reference'],row['pin']]
    e=debug.get(row['reference']+'.'+row['pin'], row['intended_net'])
    pin = row["reference"]+"."+row["pin"]
    if pin == "R112.1": e="GND"
    if pin in "C317.1 U6.21".split(): e="+5V_P2"
    if pin in "C329.1 C330.1 C331.1 C332.1 C335.1 R114.1 R115.1 U4.4 U4.9 U4.50".split(): e="+3V3_P3"
    e = {'Y3.1':'FTDI_REF_12M','Y3.3':'FTDI_XO','Y3.4':'GND','U4.3':'FTDI_XO',
         'U4.62':'FTDI_EECLK','U4.63':'FTDI_EECS','R115.2':'FTDI_EEDO'}.get(pin,e)
    assert a.startswith('unconnected-') if e=='NC' else a==e or a.endswith('/'+e),(row,a)
# Preserve the three user-placed components, including native UUIDs.
before=load(D/'10_USB.before.kicad_sch');after=load(P/'hardware/schematics/10_USB.kicad_sch')
def refmap(s):return {next(p[2] for p in get(x,'property') if p[1]=='Reference'):get(x,'uuid')[0][1] for x in get(s,'symbol')}
assert all(refmap(after)[k]==v for k,v in refmap(before).items())
assert not any(get(x,'name')[0][1] in ['VDD12','VDD33'] and (get(x,'hide') or 'hide' in x) for x in walk(get(after,'lib_symbols')[0]) if x and x[0]=='pin')
def exact(*pins):
    members = {tuple(p.split('.')) for p in pins}
    first = next(iter(members))
    assert nn[pn[first]] == members, (pins, nn[pn[first]])

def rail(name, *pins):
    for pin in pins:
        assert pn[tuple(pin.split('.'))] == name, pin

exact('U4.2','Y3.1','C344.1')
exact('U4.3','Y3.3','C345.1')
exact('U4.63','U59.1')
exact('U4.62','U59.2')
exact('U4.61','U59.3','R125.1')
exact('R115.2','U59.4','R125.2')
rail('GND','Y3.2','Y3.4','U59.5','C335.2','C344.2','C345.2')
rail('+3V3_P3','U59.8','R115.1','C335.1')
for pin in ('6','7'):
    assert pn['U59',pin] == f'unconnected-(U59-NC-Pad{pin})'
# ST DS12499 table 7 + TI SLASE74F table 1. CC1 -> SEL high -> C.
for pin, mux in zip('A2 A3 B11 B10 B2 B3 A11 A10'.split(), [15,14,13,12,19,18,17,16]):
    exact('J3.'+pin, f'U9.{mux}')
exact('U9.7','U5.50')
exact('U9.8','U5.51')
values = {c.get('ref'): c.findtext('value') for c in r.findall('./components/comp')}
for cap,a,b in [(400,'U5.4','U8.34'),(401,'U5.3','U8.35'),(402,'U5.7','U8.31'),
                (403,'U5.6','U8.32'),(420,'U9.3','U5.47'),(421,'U9.4','U5.48')]:
    exact(a, f'C{cap}.1')
    exact(b, f'C{cap}.2')
    assert values[f'C{cap}'] == '100nF'
rail('+3V3_USB','R105.2','U5.24','U5.25','U9.6','R307.1','R308.1')
assert values['R105']=='10k 1%'
same(('U8',39),('U8',2),('U8',3),('U8',30),('U8',33),('U8',48),('C419',1))
for i, pin in enumerate([*range(40,48),*range(50,58),*range(60,68),*range(69,77)]):
    rail(f'FIFO_DATA_{i}', f'U8.{pin}')
for i in range(4):
    rail(f'FIFO_BE_{i}', f'U8.{4+i}')
rail('+1V8_PL_IO','U8.14','U8.49','U8.59','U8.68')
exact('J3.A5','U10.1','U10.2','D1.1')
exact('J3.B5','U10.4','U10.5','D1.2')
exact('U10.17','U9.9','R307.2')
exact('U10.11','U9.2','R308.2')
exact('J3.A4','J3.B4','J3.A9','J3.B9','C300.1','C501.1','U10.24','Q1.5','D2.1','R300.1')
exact('Q2.5','D3.1','R306.1','C504.2','TP37.1',
      'C600.1','C609.1','C610.1','C617.1','C618.1','R401.1','R403.1','U20.5','U20.8','U23.2','U24.2')
rail('PD_VSNK','Q2.5')
rail('+5V_USB_PROTECTED','R107.1','U7.5')
rail('+5V_P2','R111.1','U6.21','C317.1')
rail('+3V3_P1','R200.1')
rail('GND','U10.10','U10.25','U10.22','U10.12','U10.13','D1.3','D2.2','D3.2',
     'U9.21','U8.77','TP34.1','C502.2','C503.2')
exact('U10.21','C502.1')
exact('U10.23','C503.1')
exact('Q1.1','Q1.2','Q1.3','Q2.1','Q2.2','Q2.3','R303.1')
exact('Q1.4','Q2.4','R303.2','R304.1','R305.1')
exact('R305.2','C504.1')
exact('U10.16','R304.2')
exact('R300.2','R301.1','C500.1')
exact('U10.18','R301.2')
exact('U10.9','R306.2')
for i,n in enumerate('CC1DB CC1 NC CC2 CC2DB RESET SCL SDA DISCH GND ATTACH ADDR0 ADDR1 POWER_OK3 GPIO VBUS_EN_SNK A_B_SIDE VBUS_VS_DISCH ALERT POWER_OK2 VREG_1V2 VSYS VREG_2V7 VDD GND'.split(),1):
    assert r.find(f"./nets/net/node[@ref='U10'][@pin='{i}']").get('pinfunction')==n
for ref in ['U8','U9','U10','Q1','Q2','D1','D2','D3']:
    fp = r.find(f"./components/comp[@ref='{ref}']").findtext('footprint').split(':')[1]
    pads = get(load(P/'hardware/libraries/footprints/RPU_USB.pretty'/(fp+'.kicad_mod')),'pad')
    assert {p[1] for p in pads if p[1]} == {pin for part,pin in pn if part==ref},ref
print('PASS: USB2, ULPI, debug, SuperSpeed, FIFO, both orientations, PD power domains and pin/pad sets.')
