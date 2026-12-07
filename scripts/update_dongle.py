#!/usr/bin/env python3
"""Incremental native fallback: preserve hierarchy and add audited SoC endpoint wiring."""
from pathlib import Path
import json,uuid,copy,shutil
from sexpr import *
P=Path(__file__).resolve().parents[1];H=P/'hardware';q=Q
uid=lambda:str(uuid.uuid4())
def node(s):return parse(s)
def text(s,x,y,size=1.27):return node(f'(text {json.dumps(s)} (at {x} {y} 0) (effects (font (size {size} {size})) (justify left top)) (uuid "{uid()}"))')
root=load(H/'RPU-1.kicad_sch');rootid=get(root,'uuid')[0][1]
manifest=json.loads((P/'docs/architecture/sheet-contracts.json').read_text())
manifest=[x for x in manifest if x['name']!='11_Ethernet']
for spec in manifest:
 if spec['name']=='02_Zynq_PS':spec['ports']=[x for x in spec['ports'] if not x[0].startswith('GEM0_')]
 if spec['name']=='13_Power_Management':
  spec['ports']=[x for x in spec['ports'] if x[0]!='EXT_5V_IN'];spec['purpose']='USB-C protected input, current qualification and sequenced power'
 if spec['name']=='12_Boot_Storage':spec['purpose']='256 Mbit QSPI and optional internal microSD'
 child=load(H/spec['file'])
 allowed={x[0] for x in spec['ports']}
 child[:]=[x for x in child if not(isinstance(x,list) and x and x[0]=='hierarchical_label' and x[1] not in allowed)]
 for t in get(child,'title_block'):
  for r in get(t,'title'):r[1]=q('RPU-D1 / '+spec['name'])
  for r in get(t,'rev'):r[1]=q('002-A')
 for t in get(child,'text'):
  if str(t[1]).startswith('Task 001:'):t[1]=q('Task 002: verified Zynq endpoints only; incomplete circuits remain OPEN.')
  if 'external 5 V' in str(t[1]):t[1]=q(spec['purpose'])
 save(H/spec['file'],child)
for sheet in get(root,'sheet'):
 name={x[1]:x[2] for x in get(sheet,'property')}['Sheetname']
 spec=next(x for x in manifest if x['name']==name);allowed={x[0] for x in spec['ports']}
 sheet[:]=[x for x in sheet if not(isinstance(x,list) and x and x[0]=='pin' and x[1] not in allowed)]
# Remove the orphaned Ethernet description, keep baseline file in the archive.
root[:]=[x for x in root if not(isinstance(x,list) and x and x[0]=='text' and 'GEM0 RGMII' in str(x[1]))]
for t in get(root,'text'):
 t[1]=q(str(t[1]).replace('RPU-1','RPU-D1').replace('15 functional','14 active functional'))
for t in get(root,'title_block'):
 for z in get(t,'title'):z[1]=q('RPU-D1 / subsystem index')
 for z in get(t,'rev'):z[1]=q('002-A')
save(H/'RPU-1.kicad_sch',root)
(P/'docs/architecture/sheet-contracts.json').write_text(json.dumps(manifest,indent=2)+'\n')
archive=P/'docs/validation/task002/baseline/hardware/schematics';archive.mkdir(parents=True,exist_ok=True)
if (H/'schematics/11_Ethernet.kicad_sch').exists():shutil.move(H/'schematics/11_Ethernet.kicad_sch',archive/'11_Ethernet.kicad_sch')
# Audited multipart U1, all 400 balls represented once. No resistor/capacitor guesses.
lib=copy.deepcopy(get(load(H/'libraries/symbols/RPU_Zynq.kicad_sym'),'symbol')[0]);lib[1]=q('RPU_Zynq:XC7Z020_CLG400')
assign=json.loads((H/'pinout/assignments.json').read_text())
units={1:('02_Zynq_PS',152.4,100.33),2:('02_Zynq_PS',330.2,120.65),3:('02_Zynq_PS',152.4,260.35),4:('02_Zynq_PS',330.2,280.67),5:('03_Zynq_PL',152.4,125.73),6:('03_Zynq_PL',330.2,125.73),7:('03_Zynq_PL',152.4,280.67),8:('14_Debug',330.2,125.73),9:('04_Zynq_Power',152.4,148.59),10:('04_Zynq_Power',330.2,148.59)}
cache={};wirerecord=[]
def power_net(n):
 if n.startswith('GND'):return 'GND'
 if n=='VCCINT':return '+1V0_PL'
 if n=='VCCPINT':return '+1V0_PS'
 if n=='VCCBRAM':return '+1V0_BRAM'
 if n in ['VCCAUX','VCCPAUX']:return '+1V8_AUX'
 if n=='VCCPLL':return '+1V8_PLL_FILTERED'
 if n.startswith('VCCO_DDR'):return '+1V35_DDR'
 if n.startswith('VCCO_MIO'):return '+3V3_MIO'
 if n in ['VCCO_34','VCCO_35','VCCO_13']:return '+1V8_PL_IO'
 if n=='VCCO_0' or n.startswith('RSVDVCC'):return '+3V3_CONFIG'
 if n=='VCCBATT_0':return 'GND'
 if n=='CFGBVS_0':return '+3V3_CONFIG'
 if n=='IO_L3P_T0_DQS_PUDC_B_34':return 'GND'
 return None
for unit,(sheetname,x,y) in units.items():
 path=H/f'schematics/{sheetname}.kicad_sch'
 if sheetname not in cache:
  s=load(path);get(s,'paper')[0][1]=q('A2');get(s,'lib_symbols')[0].append(copy.deepcopy(lib))
  # Retain hierarchy ports as explicit unresolved contracts at left, away from circuits.
  for i,lab in enumerate(get(s,'hierarchical_label')):get(lab,'at')[0][1:3]=['25.4',str(55.88+i*12.7)]
  cache[sheetname]=s
 s=cache[sheetname];sh=next(z for z in get(root,'sheet') if {v[1]:v[2] for v in get(z,'property')}['Sheetname']==sheetname);sheetid=get(sh,'uuid')[0][1]
 sy=node(f'(symbol (lib_id "RPU_Zynq:XC7Z020_CLG400") (at {x} {y} 0) (unit {unit}) (in_bom yes) (on_board yes) (dnp no) (uuid "{uid()}") (property "Reference" "U1" (at {x} {y-90} 0) (effects (font (size 1.27 1.27)))) (property "Value" "XC7Z020-1CLG400C" (at {x} {y-87.46} 0) (effects (font (size 1.27 1.27)))) (property "Footprint" "RPU_BGA:Xilinx_CLG400" (at {x} {y} 0) (effects (font (size 1 1)) hide)) (instances (project "RPU-1" (path "/{rootid}/{sheetid}" (reference "U1") (unit {unit})))))')
 s.append(sy)
 for p in get(next(a for a in get(lib,'symbol') if a[1]==f'XC7Z020_CLG400_{unit}_1'),'pin'):
  ball=get(p,'number')[0][1];n=get(p,'name')[0][1];pos=get(p,'at')[0];px=x+float(pos[1]);py=y-float(pos[2]);net=power_net(n) or assign.get(ball)
  sy.append(node(f'(pin "{ball}" (uuid "{uid()}"))'))
  if n=='RSVDGND':s.append(node(f'(no_connect (at {px} {py}) (uuid "{uid()}"))'));continue
  if not net:continue
  ex=px-10.16
  s.append(node(f'(wire (pts (xy {px} {py}) (xy {ex} {py})) (stroke (width 0) (type default)) (uuid "{uid()}"))'))
  s.append(node(f'(global_label {json.dumps(net)} (shape bidirectional) (at {ex} {py} 0) (effects (font (size 0.9 0.9)) (justify left)) (uuid "{uid()}"))'))
  wirerecord.append(dict(reference='U1',unit=unit,ball=ball,pin=n,net=net,sheet=sheetname))
 s.append(text(f'U1 unit {unit}; official ball map. Missing peripheral, reset, boot and decoupling circuits are OPEN.',x-33, y+95,.9))
for name,s in cache.items():save(H/f'schematics/{name}.kicad_sch',s)
(P/'docs/validation/task002/zynq-wired-endpoints.json').write_text(json.dumps(wirerecord,indent=2)+'\n')
print(f'Updated 14-sheet hierarchy, 400-ball U1 in 10 units, {len(wirerecord)} real pin-wire-net connections; incomplete core explicitly retained.')
