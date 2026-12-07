#!/usr/bin/env python3
"""Native S-expression fallback after installed pcbnew footprint loader returned unwrapped SWIG objects."""
from pathlib import Path
import uuid,xml.etree.ElementTree as E,copy,json
from sexpr import *
P=Path(__file__).resolve().parents[1];H=P/'hardware';fn=H/'RPU-1.kicad_pcb';b=load(fn);q=Q;uid=lambda:q(str(uuid.uuid4()))
assert not get(b,'footprint'),'Inspect existing placement before rerun'
b[:]=[x for x in b if not(isinstance(x,list) and x and x[0] in ['gr_rect','gr_line','gr_text','net'])]
def line(x1,y1,x2,y2,layer):b.append(['gr_line',['start',str(x1),str(y1)],['end',str(x2),str(y2)],['stroke',['width','0.1'],['type','default']],['layer',q(layer)],['uuid',uid()]])
def rect(x,y,w,h,layer='Dwgs.User'):
 for a in [(x,y,x+w,y),(x+w,y,x+w,y+h),(x+w,y+h,x,y+h),(x,y+h,x,y)]:line(*a,layer)
def text(t,x,y,size=.8):b.append(['gr_text',q(t),['at',str(x),str(y)],['layer',q('Dwgs.User')],['uuid',uid()],['effects',['font',['size',str(size),str(size)],['thickness','0.12']]]])
rect(100,100,80,35,'Edge.Cuts');text('RPU-D1 / 80 x 35 mm feasibility / NOT FOR FABRICATION',140,96,1.1)
r=E.parse(P/'docs/validation/task002/core-netlist.xml').getroot();padnets={};b.append(['net','0',q('')])
for index,n in enumerate(r.findall('./nets/net'),1):
 name=n.attrib['name'];b.append(['net',str(index),q(name)])
 for z in n.findall('node'):padnets[(z.attrib['ref'],z.attrib['pin'])]=(str(index),q(name))
for ref,name,x,y,angle in [('U1','Xilinx_CLG400',140,117.5,270),('U2','Micron_FBGA-96_8x14mm_Layout9x16_P0.8mm',155.5,109.5,0),('U3','Micron_FBGA-96_8x14mm_Layout9x16_P0.8mm',155.5,125.5,0)]:
 fp=load(H/f'libraries/footprints/RPU_BGA.pretty/{name}.kicad_mod');fp[1]=q('RPU_BGA:'+name)
 fp[:]=[z for z in fp if not(isinstance(z,list) and z and z[0] in ['model','at','uuid','path'])]
 fp.extend([['at',str(x),str(y),str(angle)],['uuid',uid()]])
 c=next(c for c in r.findall('./components/comp') if c.attrib['ref']==ref);path=c.find('sheetpath').attrib['tstamps'];stamps=c.find('tstamps').text.split();fp.append(['path',q('/'+path.strip('/')+'/'+stamps[0].strip('/'))])
 for pr in get(fp,'property'):
  if pr[1]=='Reference':pr[2]=q(ref)
  if pr[1]=='Value':pr[2]=q('XC7Z020-1CLG400C' if ref=='U1' else 'MT41K256M16TW-107:P')
 for pad in get(fp,'pad'):
  pad.append(['uuid',uid()]);net=padnets.get((ref,pad[1]))
  if net:pad.append(['net',*net])
 b.append(fp)
for t,x,y,w,h in [('RX SMA / matching',101,102,10,10),('TX SMA / matching',101,123,10,10),('AD9364 / RF OPEN',113,111,12,13),('REF OPEN',114,103,10,5),('USB PHY / USB-C OPEN',168,111,11,13),('POWER / PD OPEN',164,101,15,8),('POWER / DEBUG OPEN',164,126,15,8)]:
 rect(x,y,w,h);text(t,x+w/2,y+h/2,.55)
text('8 layers; stack pending. Only U1/U2/U3 footprints are real.',140,138,.8)
text('No tracks / vias / zones. Unrouted nets expected. Connector and thermal fit unproven.',140,140,.8)
save(fn,b);print('Saved 80x35 native preliminary board; 3 audited BGA footprints / 592 pads; no copper routing.')
