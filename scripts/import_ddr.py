#!/usr/bin/env python3
"""Audit official KiCad memory pins against manufacturer-authored Rev R Fig7."""
from pathlib import Path
import sys,csv,json,re,copy,shutil
from sexpr import *
P=Path(__file__).resolve().parents[1];H=P/'hardware';D=H/'libraries'
r=load('/usr/share/kicad/symbols/Memory_RAM.kicad_sym')
base=copy.deepcopy(next(s for s in get(r,'symbol') if s[1]=='MT41K256M16LY'))
alias=next(s for s in get(r,'symbol') if s[1]=='MT41K256M16TW')
old='MT41K256M16LY';name='MT41K256M16TW'
base[1]=Q(name)
for s in get(base,'symbol'):s[1]=Q(str(s[1]).replace(old,name))
for prop in get(base,'property'):
 match=next((p for p in get(alias,'property') if p[1]==prop[1]),None)
 if match:prop[:]=copy.deepcopy(match)
 if prop[1]=='Footprint':prop[2]=Q('RPU_BGA:Micron_FBGA-96_8x14mm_Layout9x16_P0.8mm')
actual={get(x,'number')[0][1]:get(x,'name')[0][1] for x in walk(base) if x and x[0]=='pin'}
norm=lambda n:re.sub(r'[~{}_#]','',n)
official={d['package_ball']:d['official_pin_name'] for d in csv.DictReader((H/'pinout/mt41k256m16tw.csv').open())}
assert {b:norm(n) for b,n in actual.items()}=={b:norm(n) for b,n in official.items()}
lib=['kicad_symbol_lib',['version','20241209'],['generator',Q('rpu-audited-import')],base];save(D/'symbols/RPU_Memory.kicad_sym',lib)
fname='Micron_FBGA-96_8x14mm_Layout9x16_P0.8mm.kicad_mod'
fp=load('/usr/share/kicad/footprints/Package_BGA.pretty/'+fname)
# No undocumented external 3D dependency; enclosure model remains OPEN.
fp[:]=[x for x in fp if not(isinstance(x,list) and x and x[0]=='model')]
rows='ABCDEFGHJKLMNPRT';checks=[]
for p in get(fp,'pad'):
 b=p[1];a=get(p,'at')[0];sz=get(p,'size')[0];x=-3.2+(int(b[1:])-1)*.8;y=-6+rows.index(b[0])*.8
 assert abs(float(a[1])-x)<1e-6 and abs(float(a[2])-y)<1e-6 and sz[1:]==['0.52','0.52']
 checks.append(dict(ball=b,official_name=official[b],symbol_name=actual[b],match=True,x_mm=x,y_mm=y,land_mm=.52,mask_opening_mm=.42))
assert len(checks)==96 and get(fp,'solder_mask_margin')[0][1]=='-0.05'
save(D/'footprints/RPU_BGA.pretty'/fname,fp)
(P/'docs/validation/task002/ddr-library-comparison.json').write_text(json.dumps({'status':'PASS_PIN_MAP_PACKAGE_GEOMETRY','source':'Micron 4Gb_DDR3L Rev R 09/18 Fig7 p18; Fig13 p28; Table4 pp21-22. Manufacturer-authored PDF served by DatasheetArchive mirror; original binary checksum not available. Official catalog cross-checked.','pads':checks,'assembly':'0.52 mm copper with -0.05 mm mask margin yields manufacturer drawing 0.42 mm SMD opening; paste policy requires assembler approval'},indent=2)+'\n')
t=load(H/'sym-lib-table');t.append(['lib',['name',Q('RPU_Memory')],['type',Q('KiCad')],['uri',Q('${KIPRJMOD}/libraries/symbols/RPU_Memory.kicad_sym')],['options',Q('')],['descr',Q('96 balls audited against Micron Rev R')]]);save(H/'sym-lib-table',t)
# License notice for copied official library assets.
shutil.copy2('/usr/share/doc/kicad-footprints/copyright',D/'KICAD-FOOTPRINTS-COPYRIGHT.txt')
shutil.copy2('/usr/share/doc/kicad-symbols/copyright',D/'KICAD-SYMBOLS-COPYRIGHT.txt')
print('PASS: all 96 memory balls and pad coordinates; local inheritance resolved')
