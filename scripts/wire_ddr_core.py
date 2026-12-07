#!/usr/bin/env python3
"""Add audited x32 DDR endpoints and documented calibration/PDN components."""
from pathlib import Path
import json,csv,uuid,copy,math,re
from sexpr import *
P=Path(__file__).resolve().parents[1];H=P/'hardware';uid=lambda:str(uuid.uuid4());q=Q
root=load(H/'RPU-1.kicad_sch');rootid=get(root,'uuid')[0][1]
def sid(name):return get(next(s for s in get(root,'sheet') if any(p[1]=='Sheetname' and p[2]==name for p in get(s,'property'))),'uuid')[0][1]
def nd(s):return parse(s)
def addlib(s,lib,id):
 l=copy.deepcopy(lib);l[1]=q(id);get(s,'lib_symbols')[0].append(l)
def add(s,lib,id,ref,val,x,y,foot='',unit=1,sh='05_DDR3'):
 a=nd(f'(symbol (lib_id {json.dumps(id)}) (at {x} {y} 0) (unit {unit}) (in_bom yes) (on_board yes) (dnp no) (uuid "{uid()}") (property "Reference" {json.dumps(ref)} (at {x+6.35} {y-5.08} 0) (effects (font (size 1 1)))) (property "Value" {json.dumps(val)} (at {x+6.35} {y-2.54} 0) (effects (font (size 1 1)))) (property "Footprint" {json.dumps(foot)} (at {x} {y} 0) (effects (font (size 1 1)) hide)) (instances (project "RPU-1" (path "/{rootid}/{sid(sh)}" (reference {json.dumps(ref)}) (unit {unit})))))')
 s.append(a);p=[]
 for sub in get(lib,'symbol'):
  if not str(sub[1]).endswith(('_0_1',f'_{unit}_1')):continue
  for pin in get(sub,'pin'):
   b=get(pin,'number')[0][1];po=get(pin,'at')[0];px=x+float(po[1]);py=y-float(po[2]);ang=int(po[3]);a.append(nd(f'(pin "{b}" (uuid "{uid()}"))'));p.append((b,px,py,ang))
 return p
used={}
def wire(s,net,x,y,angle=0):
 key=(id(s),round(x,5),round(y,5))
 if key in used:assert used[key]==net;return
 used[key]=net
 dx,dy={0:(-7.62,0),180:(7.62,0),90:(0,7.62),270:(0,-7.62)}[angle];ex=x+dx;ey=y+dy
 s.append(nd(f'(wire (pts (xy {x:.5f} {y:.5f}) (xy {ex:.5f} {ey:.5f})) (stroke (width 0) (type default)) (uuid "{uid()}"))'))
 s.append(nd(f'(global_label {json.dumps(net)} (shape bidirectional) (at {ex:.5f} {ey:.5f} {angle}) (effects (font (size .9 .9)) (justify {"right" if angle==180 else "left"})) (uuid "{uid()}"))'))
# Canonicalize U1 DDR net names from the master map, preserving actual wire geometry.
new=json.loads((H/'pinout/assignments.json').read_text());oldrecords=json.loads((P/'docs/validation/task002/zynq-wired-endpoints.json').read_text());replace={r['net']:new[r['ball']] for r in oldrecords if r['ball'] in new and r['net']!=new[r['ball']] and r['net'].startswith('DDR_')}
for fn in ['02_Zynq_PS','03_Zynq_PL','04_Zynq_Power','14_Debug']:
 s=load(H/f'schematics/{fn}.kicad_sch')
 for lab in get(s,'global_label'):
  if lab[1] in replace:lab[1]=q(replace[lab[1]])
 # Correct original reference/value location for the large multiunit symbol.
 for sy in get(s,'symbol'):
  if get(sy,'lib_id')[0][1]!='RPU_Zynq:XC7Z020_CLG400':continue
  un=int(get(sy,'unit')[0][1]);x,y=map(float,get(sy,'at')[0][1:3]);ls=get(s,'lib_symbols')[0][1]
  sub=next(t for t in get(ls,'symbol') if t[1]==f'XC7Z020_CLG400_{un}_1');rec=get(sub,'rectangle')[0];top=y-float(get(rec,'start')[0][2])
  for pp in get(sy,'property'):
   if pp[1] in ['Reference','Value']:get(pp,'at')[0][1:3]=[str(x),str(top-(5.08 if pp[1]=='Reference' else 2.54))]
 save(H/f'schematics/{fn}.kicad_sch',s)
for r in oldrecords:
 if r['net'] in replace:r['net']=replace[r['net']]
(P/'docs/validation/task002/zynq-wired-endpoints.json').write_text(json.dumps(oldrecords,indent=2)+'\n')
# Memory packages: no lane/bit swaps. Both chips use the same rank, CS, CKE and command/address nets.
s=load(H/'schematics/05_DDR3.kicad_sch');get(s,'paper')[0][1]=q('A2')
lib=get(load(H/'libraries/symbols/RPU_Memory.kicad_sym'),'symbol')[0];addlib(s,lib,'RPU_Memory:MT41K256M16TW')
official={d['package_ball']:d['official_pin_name'] for d in csv.DictReader((H/'pinout/mt41k256m16tw.csv').open())};mapping=[]
for ref,offset,x in [('U2',0,152.4),('U3',16,330.2)]:
 for b,px,py,ang in add(s,lib,'RPU_Memory:MT41K256M16TW',ref,'MT41K256M16TW-107:P',x,132.08,'RPU_BGA:Micron_FBGA-96_8x14mm_Layout9x16_P0.8mm'):
  n=official[b];m=re.fullmatch(r'DQ(\d+)',n)
  if n=='NC':s.append(nd(f'(no_connect (at {px} {py}) (uuid "{uid()}"))'));continue
  if m:net=f'DDR_DQ[{offset+int(m[1])}]'
  elif n.startswith('VSS'):net='GND'
  elif n in ['VDD','VDDQ']:net='+1V35_DDR'
  elif n in ['VREFDQ','VREFCA']:net='DDR_VREF'
  elif n in ['LDQS','LDQS#','UDQS','UDQS#']:
   lane=offset//8+(1 if n.startswith('U') else 0);net=f'DDR_DQS_{"N" if n.endswith("#") else "P"}[{lane}]'
  elif n in ['LDM','UDM']:net=f'DDR_DM[{offset//8+(n=="UDM")}]'
  elif n=='ZQ':net=f'{ref}_ZQ'
  elif n.startswith('A'):net=f'DDR_A[{n.split("/")[0][1:]}]'
  elif n.startswith('BA'):net=f'DDR_BA[{n[2:]}]'
  else:net={'CK':'DDR_CK_P','CK#':'DDR_CK_N','RESET#':'DDR_RESET_B','CS#':'DDR_CS_B','RAS#':'DDR_RAS_B','CAS#':'DDR_CAS_B','WE#':'DDR_WE_B','ODT':'DDR_ODT','CKE':'DDR_CKE'}[n]
  wire(s,net,px,py,ang);mapping.append(dict(reference=ref,ball=b,pin=n,net=net))
# Proven passive calibration values; no speculative RF or regulator values.
dev=load('/usr/share/kicad/symbols/Device.kicad_sym');rlib=copy.deepcopy(next(t for t in get(dev,'symbol') if t[1]=='R'));clib=copy.deepcopy(next(t for t in get(dev,'symbol') if t[1]=='C'))
local=['kicad_symbol_lib',['version','20241209'],['generator',q('rpu-local-import')],rlib,clib];save(H/'libraries/symbols/RPU_Passive.kicad_sym',local)
addlib(s,rlib,'RPU_Passive:R');addlib(s,clib,'RPU_Passive:C')
for ref,value,x,nets in [('R1','240R 1%',127,['U2_ZQ','GND']),('R2','240R 1%',177.8,['U3_ZQ','GND']),('R3','80.6R 1%',228.6,['DDR_VRP','GND']),('R4','80.6R 1%',279.4,['+1V35_DDR','DDR_VRN'])]:
 for (b,px,py,ang),net in zip(add(s,rlib,'RPU_Passive:R',ref,value,x,233.68),nets):wire(s,net,px,py,ang)
for i,x in enumerate([127,177.8,228.6]):
 for (b,px,py,ang),net in zip(add(s,clib,'RPU_Passive:C',f'C{i+1}','10nF',x,284.48),['DDR_VREF','GND']):wire(s,net,px,py,ang)
s.append(nd(f'(text "Verified x32 connections, single rank. VTT/VREF regulator, CA/CK termination, local DDR decoupling and reset bias remain OPEN. See MEMORY.md." (at 76.2 320.04 0) (effects (font (size 1.27 1.27)) (justify left top)) (uuid "{uid()}"))'))
save(H/'schematics/05_DDR3.kicad_sch',s)
t=load(H/'sym-lib-table');t.append(['lib',['name',q('RPU_Passive')],['type',q('KiCad')],['uri',q('${KIPRJMOD}/libraries/symbols/RPU_Passive.kicad_sym')],['options',q('')],['descr',q('Official KiCad generic R/C')]]);save(H/'sym-lib-table',t)
(P/'docs/validation/task002/ddr-wired-endpoints.json').write_text(json.dumps(mapping,indent=2)+'\n')
print('Wired both audited DDR3L packages: x32, 1GiB, single rank; 240R ZQ, 80.6R DCI, 10nF VREF bypass. Termination/power/PDN still incomplete.')
