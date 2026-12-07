#!/usr/bin/env python3
"""Populate source-backed boot straps, internal debug and AMD PDN baseline."""
from schematic_helpers import *
# Pull generic official KiCad primitives into local libraries; critical parts remain separately audited.
passfile=H/'libraries/symbols/RPU_Passive.kicad_sym';pl=load(passfile)
dev=load('/usr/share/kicad/symbols/Device.kicad_sym');con=load('/usr/share/kicad/symbols/Connector_Generic.kicad_sym');jum=load('/usr/share/kicad/symbols/Jumper.kicad_sym')
for lib,name in [(dev,'C_Polarized'),(dev,'FerriteBead'),(con,'Conn_01x06'),(con,'Conn_01x04'),(jum,'SolderJumper_3_Bridged12')]:
 sy=copy.deepcopy(next(x for x in get(lib,'symbol') if x[1]==name));pl.append(sy)
save(passfile,pl);lookup={str(x[1]):x for x in get(pl,'symbol')}
# Native memory caps/resistors now use documented generic footprints; exact passive MPNs still OPEN.
fpdir=H/'libraries/footprints/RPU_Passive.pretty';fpdir.mkdir(parents=True,exist_ok=True)
import shutil
fps={'R0603':('Resistor_SMD','R_0603_1608Metric'),'C0402':('Capacitor_SMD','C_0402_1005Metric'),'C0603':('Capacitor_SMD','C_0603_1608Metric'),'C0805':('Capacitor_SMD','C_0805_2012Metric'),'C1210':('Capacitor_SMD','C_1210_3225Metric'),'L0603':('Inductor_SMD','L_0603_1608Metric'),'J6':('Connector_PinHeader_1.27mm','PinHeader_1x06_P1.27mm_Vertical'),'J4':('Connector_PinHeader_1.27mm','PinHeader_1x04_P1.27mm_Vertical'),'JP':('Jumper','SolderJumper-3_P1.3mm_Open_Pad1.0x1.5mm_NumberLabels')}
for key,(folder,name) in fps.items():
 src=Path('/usr/share/kicad/footprints')/(folder+'.pretty')/(name+'.kicad_mod');assert src.exists(),src
 ff=load(src);ff[:]=[x for x in ff if not(isinstance(x,list) and x and x[0]=='model')];save(fpdir/(name+'.kicad_mod'),ff)
 fps[key]='RPU_Passive:'+name
ft=load(H/'fp-lib-table');ft.append(['lib',['name',q('RPU_Passive')],['type',q('KiCad')],['uri',q('${KIPRJMOD}/libraries/footprints/RPU_Passive.pretty')],['options',q('')],['descr',q('Standard geometries; passive/header MPN qualification pending')]]);save(H/'fp-lib-table',ft)
s=load(H/'schematics/05_DDR3.kicad_sch')
for sy in get(s,'symbol'):
 ref=next(p[2] for p in get(sy,'property') if p[1]=='Reference');f=fps['R0603'] if ref.startswith('R') else fps['C0402']
 next(p for p in get(sy,'property') if p[1]=='Footprint')[2]=q(f)
save(H/'schematics/05_DDR3.kicad_sch',s)
# Official UG585 v1.15 (2026-02-06) Boot Mode Pin Settings Table1; UG933 p58 20k straps.
s=load(H/'schematics/02_Zynq_PS.kicad_sch');rl=lookup['R'];jl=lookup['SolderJumper_3_Bridged12'];addlib(s,rl,'RPU_Passive:R');addlib(s,jl,'RPU_Passive:SolderJumper_3_Bridged12')
# MIO7/8 were unassigned in the baseline. Add named physical wire endpoints from U1 pin map.
assign=json.loads((H/'pinout/assignments.json').read_text());newnets={'D8':'BOOT_VMODE0','D5':'BOOT_VMODE1','C10':'USB_PHY_RESET_B'}
for sy in get(s,'symbol'):
 if get(sy,'lib_id')[0][1]!='RPU_Zynq:XC7Z020_CLG400':continue
 unit=int(get(sy,'unit')[0][1]);x,y=map(float,get(sy,'at')[0][1:3]);libz=next(l for l in get(get(s,'lib_symbols')[0],'symbol') if l[1]=='RPU_Zynq:XC7Z020_CLG400')
 sub=next(x for x in get(libz,'symbol') if x[1]==f'XC7Z020_CLG400_{unit}_1')
 for pn in get(sub,'pin'):
  ball=get(pn,'number')[0][1]
  if ball in newnets:
   po=get(pn,'at')[0];wire(s,newnets[ball],x+float(po[1]),y-float(po[2]));assign[ball]=newnets[ball]
strap=[]
for i,mio in enumerate(range(2,9)):
 x=76.2+i*60.96;sig={2:'QSPI_DQ[0]',3:'QSPI_DQ[1]',4:'QSPI_DQ[2]',5:'QSPI_DQ[3]',6:'QSPI_SCK',7:'BOOT_VMODE0',8:'BOOT_VMODE1'}[mio];bias='BOOT5_BIAS' if mio==5 else 'GND';ref=f'R{5+i}'
 for (ball,px,py,ang),net in zip(add(s,rl,'RPU_Passive:R',ref,'20k',x,363.22,fps['R0603'],sh='02_Zynq_PS'),[sig,bias]):wire(s,net,px,py,ang)
 strap.append(dict(mio=mio,resistor=ref,value_ohms=20000,default_level=1 if mio==5 else 0,net=sig))
for ball,px,py,ang in add(s,jl,'RPU_Passive:SolderJumper_3_Bridged12','JP1','QSPI / JTAG boot',259.08,388.62,fps['JP'],sh='02_Zynq_PS'):
 wire(s,{'1':'+3V3_MIO','2':'BOOT5_BIAS','3':'GND'}[ball],px,py,ang)
s.append(nd(f'(text "JP1: bridge 1-2 = QSPI (default); 2-3 = JTAG recovery. Never bridge all three. Change only with power off. MIO7/8 low = 3.3V." (at 55.88 406.4 0) (effects (font (size 1 1)) (justify left top)) (uuid "{uid()}"))'))
save(H/'schematics/02_Zynq_PS.kicad_sch',s)
(H/'pinout/assignments.json').write_text(json.dumps(assign,indent=2)+'\n')
# Connect internal JTAG and 3.3V UART. No USB recovery assumption.
s=load(H/'schematics/14_Debug.kicad_sch');get(s,'paper')[0][1]=q('A2')
for name,ref,x,netmap in [('Conn_01x06','J1',101.6,{'1':'+3V3_CONFIG','2':'GND','3':'JTAG_TCK','4':'JTAG_TMS','5':'JTAG_TDI','6':'JTAG_TDO'}),('Conn_01x04','J2',101.6,{'1':'GND','2':'UART_TX','3':'UART_RX','4':'+3V3_MIO'})]:
 lib=lookup[name];addlib(s,lib,'RPU_Passive:'+name)
 for b,px,py,ang in add(s,lib,'RPU_Passive:'+name,ref,'INTERNAL DEBUG / VTREF sense only',x,203.2 if ref=='J1' else 279.4,fps['J6' if ref=='J1' else 'J4'],sh='14_Debug'):wire(s,netmap[b],px,py,ang)
s.append(nd(f'(text "J1 VTREF and J2 pin4 are target-voltage sense, not board power inputs. JTAG input pulls, configuration pulls and reset supervisor remain OPEN." (at 55.88 330.2 0) (effects (font (size 1 1)) (justify left top)) (uuid "{uid()}"))'))
save(H/'schematics/14_Debug.kicad_sch',s)
# PDN baseline quantities are source-backed; assembly MPN and bias/ESR approval remains open.
s=load(H/'schematics/04_Zynq_Power.kicad_sch');cl=lookup['C'];addlib(s,cl,'RPU_Passive:C')
rails=[('+1V0_PL',['330uF']+['4.7uF']*2+['470nF']*4),('+1V0_BRAM',['47uF','4.7uF','470nF']),('+1V8_AUX',['47uF','4.7uF','470nF']),('+1V0_PS',['100uF','4.7uF']+['470nF']*3),('+1V8_AUX',['100uF','4.7uF','470nF']),('+1V35_DDR',['100uF','4.7uF']+['470nF']*4),('+3V3_MIO',['100uF','4.7uF','470nF']*2),('+1V8_PL_IO',['47uF']+(['4.7uF']*2+['470nF']*4)*3),('+3V3_CONFIG',['47uF'])]
# One HRIO bulk cap for three banks is allowed by UG933 Table3-1 note3; local mids/highs retained per bank.
caplist=[(rail,v) for rail,vs in rails for v in vs];pdn=[]
for i,(rail,val) in enumerate(caplist):
 col=i%12;row=i//12;x=66.04+col*40.64;y=276.86+row*25.4;ref=f'C{100+i}'
 # 330uF needs a qualified polarized 2917/D component; footprint intentionally not guessed.
 foot='' if val=='330uF' else fps['C1210'] if val in ['100uF','47uF'] else fps['C0805'] if val=='4.7uF' else fps['C0603']
 ll=cl;lid='RPU_Passive:C'
 if val=='330uF':
  ll=lookup['C_Polarized'];lid='RPU_Passive:C_Polarized';addlib(s,ll,lid)
 for (ball,px,py,ang),net in zip(add(s,ll,lid,ref,val,x,y,foot,sh='04_Zynq_Power'),[rail,'GND']):wire(s,net,px,py,ang)
 pdn.append(dict(reference=ref,net=rail,value=val,source='UG933 v1.13.1 Tables3-1/3-2/3-3; XC7Z020 CLG400 row',status='SOURCE_BACKED_BASELINE; MPN_BIAS_ESR_OPEN'))
s.append(nd(f'(text "AMD conservative PDN baseline, not optimized for dongle. PLL filter, XADC treatment, regulator outputs and per-memory local decoupling remain OPEN." (at 55.88 403.86 0) (effects (font (size 1 1)) (justify left top)) (uuid "{uid()}"))'))
save(H/'schematics/04_Zynq_Power.kicad_sch',s)
(P/'docs/validation/task002/boot-straps.json').write_text(json.dumps(strap,indent=2)+'\n');(P/'docs/validation/task002/pdn-baseline.json').write_text(json.dumps(pdn,indent=2)+'\n')
print('Added 7 documented 20k boot straps, recovery selector, internal JTAG/UART and',len(pdn),'AMD baseline decoupling capacitors. Reset/PLL/configuration completion still OPEN.')
