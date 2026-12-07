#!/usr/bin/env python3
from schematic_helpers import *
libfile=H/'libraries/symbols/RPU_Passive.kicad_sym';lib=load(libfile);dev=load('/usr/share/kicad/symbols/Device.kicad_sym');fb=copy.deepcopy(next(x for x in get(dev,'symbol') if x[1]=='FerriteBead'));lib.append(fb);save(libfile,lib)
s=load(H/'schematics/04_Zynq_Power.kicad_sch');addlib(s,fb,'RPU_Passive:FerriteBead')
for (ball,px,py,angle),net in zip(add(s,fb,'RPU_Passive:FerriteBead','FB1','120R @100MHz',96.52,386.08,'RPU_Passive:L_0603_1608Metric',sh='04_Zynq_Power'),['+1V8_AUX','+1V8_PLL_FILTERED']):wire(s,net,px,py,angle)
cl=next(x for x in get(lib,'symbol') if x[1]=='C')
for ref,value,x,foot in [('C200','10uF',198.12,'C_0603_1608Metric'),('C201','470nF',299.72,'C_0603_1608Metric')]:
 for (ball,px,py,angle),net in zip(add(s,cl,'RPU_Passive:C',ref,value,x,386.08,'RPU_Passive:'+foot,sh='04_Zynq_Power'),['+1V8_PLL_FILTERED','GND']):wire(s,net,px,py,angle)
for t in get(s,'text'):
 if 'AMD conservative PDN' in str(t[1]):t[1]=Q('AMD conservative PDN baseline + UG865 PLL filter. Regulator outputs, XADC treatment and per-memory local decoupling remain OPEN.')
save(H/'schematics/04_Zynq_Power.kicad_sch',s)
print('Added UG865 Table1-5 PLL filter:120R@100MHz bead,10uF and470nF local bypass; bead MPN and impedance/current qualification OPEN.')
