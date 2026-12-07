#!/usr/bin/env python3
"""Native fallback for MCP symbol writer's invalid nested pin syntax; official facts only."""
from pathlib import Path
import csv,json,shutil,hashlib
from sexpr import *
P=Path(__file__).resolve().parents[1]; d=P/'hardware/libraries'
pins=json.loads((P/'hardware/pinout/symbol-pins.json').read_text())
q=lambda s:json.dumps(s)
eff='(effects (font (size 1.0 1.0)))'
name='XC7Z020_CLG400'
parts=[f'(kicad_symbol_lib (version 20241209) (generator "rpu-audited-generator") (symbol "{name}" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)']
for k,v,y in [('Reference','U',4),('Value','XC7Z020-1CLG400C',1.5),('Footprint','RPU_BGA:Xilinx_CLG400',0),('Datasheet','https://docs.amd.com/v/u/en-US/ug865-Zynq-7000-Pkg-Pinout',0)]:
 parts.append(f'(property {q(k)} {q(v)} (at 0 {y} 0) {eff})')
for unit in range(1,11):
 ps=[p for p in pins if p['unit']==unit];half=(len(ps)+1)*1.27
 parts.append(f'(symbol "{name}_{unit}_1" (rectangle (start -30.48 {half}) (end 30.48 {-half}) (stroke (width 0.254) (type default)) (fill (type background)))')
 for i,p in enumerate(ps):
  t=p['pin_type']
  if p['name'].startswith('RSVDVCC'):t='power_in'
  y=(len(ps)-1)*1.27-i*2.54
  parts.append(f'(pin {t} line (at -33.02 {y:.4f} 0) (length 2.54) (name {q(p["name"])} {eff}) (number {q(p["number"])} {eff}))')
 parts.append(')')
parts.append('))')
(d/'symbols').mkdir(parents=True,exist_ok=True)
sp=d/'symbols/RPU_Zynq.kicad_sym';sp.write_text('\n'.join(parts)+'\n')
fp=d/'footprints/RPU_BGA.pretty';fp.mkdir(parents=True,exist_ok=True)
shutil.copy2('/usr/share/kicad/footprints/Package_BGA.pretty/Xilinx_CLG400.kicad_mod',fp/'Xilinx_CLG400.kicad_mod')
sym=load(sp);actual={get(p,'number')[0][1]:get(p,'name')[0][1] for p in walk(sym) if p and p[0]=='pin'}
official={r['package_ball']:r['official_pin_name'] for r in csv.DictReader((P/'hardware/pinout/xc7z020_clg400.csv').open())}
assert actual==official and len(actual)==400
foot=load(fp/'Xilinx_CLG400.kicad_mod');pads=get(foot,'pad');rows='ABCDEFGHJKLMNPRTUVWY';checks=[]
for pad in pads:
 b=pad[1];a=get(pad,'at')[0];s=get(pad,'size')[0]
 x=-7.6+(int(b[1:])-1)*.8;y=-7.6+rows.index(b[0])*.8
 assert abs(float(a[1])-x)<1e-5 and abs(float(a[2])-y)<1e-5
 assert s[1:]==['0.4','0.4']
 checks.append({'ball':b,'symbol_name':actual[b],'official_name':official[b],'x_mm':x,'y_mm':y,'pad_mm':.4,'match':True})
assert len(pads)==400 and {x[1] for x in pads}==set(official)
assert get(foot,'solder_mask_margin')[0][1]=='0.05'
(P/'docs/validation/task002/zynq-library-comparison.json').write_text(json.dumps({'status':'PASS_PIN_MAP_AND_PAD_GEOMETRY','source':'UG865 v1.9 Fig4-2 p78, Table A-1 p116; AMD package text 2012-09-18','pins':checks,'assembly_review':'Courtyard clearance is KiCad policy; stencil, fab capabilities and assembly review still required'},indent=2)+'\n')
(P/'hardware/sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "RPU_Zynq") (type "KiCad") (uri "${KIPRJMOD}/libraries/symbols/RPU_Zynq.kicad_sym") (options "") (descr "AMD official pin map audited locally")))\n')
(P/'hardware/fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "RPU_BGA") (type "KiCad") (uri "${KIPRJMOD}/libraries/footprints/RPU_BGA.pretty") (options "") (descr "KiCad CLG400 audited against UG865")))\n')
print('PASS: 400 symbol names/numbers, 400 pad coordinates, 0.4 mm NSMD lands, 0.50 mm mask openings')
