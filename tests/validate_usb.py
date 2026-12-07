#!/usr/bin/env python3
"""Check native exported topology against USB/ULPI/debug interface requirements."""
from pathlib import Path
import csv,sys,xml.etree.ElementTree as E,collections,json
P=Path(__file__).resolve().parents[1];sys.path.insert(0,str(P/'scripts'))
from sexpr import load,get,walk
D=P/'docs/validation/usb-sheet';r=E.parse(D/'netlist.xml').getroot()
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
same(('U5',1),('U6',18));same(('U5',2),('U6',19))
same(('U5',8),('U4',8));same(('U5',9),('U4',7))
separate(('U5',45),('U5',46),('U5',1),('U5',2),('U5',8),('U5',9))
# Exact PS USB0 ULPI MIO allocation from the reviewed project master table.
for phy,soc in [(1,'A11'),(31,'C13'),(2,'E16'),(29,'C15'),(3,'A14'),(4,'D15'),(5,'A12'),(6,'F12'),(7,'C16'),(9,'A10'),(10,'E13'),(13,'C18'),(27,'C10')]:same(('U6',phy),('U1',soc))
same(('U6',32),('U6',11));same(('U6',8),('U6',14),('U6',33),('U5',52),('U5',57),('U4',13),('U4',10))
same(('U6',20),('U6',23));same(('U6',28),('U6',30))
separate(('U6',20),('U6',28),('U6',32),('U6',21),('U4',49),('U5',5),('U5',16),('U6',33))
# JTAG directions and crossed UART are connected through deliberate bridges.
for ftdi,jumper,ball in [(16,2,'F9'),(17,3,'G6'),(19,4,'J6'),(18,5,'F6'),(38,6,'C12'),(39,7,'B12')]:
    same(('U4',ftdi),(f'JP{jumper}',1));same((f'JP{jumper}',2),('U1',ball))
for y,ic,pin in [('Y1','U5',54),('Y2','U6',26),('Y3','U4',2)]:
    same((y,3),(ic,pin));same((y,1),(y,4),('U5',16))
# Every intended endpoint must survive native parsing, including NCs.
for row in csv.DictReader((D/'intended-pin-nets.csv').open()):
    a=pn[row['reference'],row['pin']];e=row['intended_net']
    assert a.startswith('unconnected-') if e=='NC' else a==e or a.endswith('/'+e),(row,a)
# Preserve the three user-placed components, including native UUIDs.
before=load(D/'10_USB.before.kicad_sch');after=load(P/'hardware/schematics/10_USB.kicad_sch')
def refmap(s):return {next(p[2] for p in get(x,'property') if p[1]=='Reference'):get(x,'uuid')[0][1] for x in get(s,'symbol')}
assert all(refmap(after)[k]==v for k,v in refmap(before).items())
assert not any(get(x,'name')[0][1] in ['VDD12','VDD33'] and (get(x,'hide') or 'hide' in x) for x in walk(get(after,'lib_symbols')[0]) if x and x[0]=='pin')
print('PASS: USB2 polarity/topology; 13 PS ULPI/reset endpoints; distinct supply domains; JTAG/UART directions and disconnects; clocks/OE; 311 pin dispositions; preserved user UUIDs.')
