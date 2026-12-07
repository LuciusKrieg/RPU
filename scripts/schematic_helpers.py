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
