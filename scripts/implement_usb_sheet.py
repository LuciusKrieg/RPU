#!/usr/bin/env python3
"""One-shot USB sheet construction; preserves existing IC/connector UUIDs.

MCP added R101. Its move/resize operations have no child-sheet selector, so
native editing is used for the inspected child, followed by native CLI checks.
Never rerun after subsequent manual edits: a baseline topology guard applies.
"""
from pathlib import Path
import sys, copy, uuid, json, csv, shutil, re
from sexpr import *
P=Path(__file__).resolve().parents[1]; H=P/'hardware'; F=H/'schematics/10_USB.kicad_sch'
s=load(F); root=load(H/'RPU-1.kicad_sch'); uid=lambda:str(uuid.uuid4())
nd=parse; q=Q
def props(x): return {p[1]:p[2] for p in get(x,'property')}
existing={props(x)['Reference']:x for x in get(s,'symbol')}
assert set(existing)=={'U4','U5','J3','R101'} and not get(s,'wire'), 'Stop: sheet has changed'
rootid=get(root,'uuid')[0][1]
sheetid=get(next(x for x in get(root,'sheet') if props(x)['Sheetname']=='10_USB'),'uuid')[0][1]
get(s,'paper')[0][1]=q('A1')
# Preserve all original symbol identities; replace only inspected cached definitions.
original_libs={str(x[1]):copy.deepcopy(x) for x in get(get(s,'lib_symbols')[0],'symbol')}
libroot=['kicad_symbol_lib',['version','20241209'],['generator',q('RPU-D1')]]
libcache=get(s,'lib_symbols')[0]; libcache[:]=['lib_symbols']
defs={}; loc={}; pins={}; placed={}; assigned={}; bom=[]
def resolve(path,name):
    lib=load(path); sy=copy.deepcopy(next(x for x in get(lib,'symbol') if x[1]==name))
    if get(sy,'extends'):
        parent=resolve(path,get(sy,'extends')[0][1]); sy=[x for x in sy if not(isinstance(x,list) and x[0]=='extends')]
        sy += [copy.deepcopy(x) for x in parent[2:] if isinstance(x,list) and x[0] not in ['property','extends']]
    return sy
def register(name,sy):
    sy=copy.deepcopy(sy); old=sy[1];sy[1]=q(name)
    for sub in get(sy,'symbol'):
        # Child names have no functional meaning but must match their owner.
        st=str(sub[1]); suffix=re.search(r'(_\d+_\d+)$',st).group(1);sub[1]=q(name+suffix)
    defs[name]=sy;libroot.append(copy.deepcopy(sy))
    cached=copy.deepcopy(sy);cached[1]=q('RPU_USB:'+name);libcache.append(cached)
    return sy
def fix_type(sy,num,typ):
    p=next(p for p in walk(sy) if p and p[0]=='pin' and get(p,'number') and get(p,'number')[0][1]==str(num));p[1]=typ
hub=original_libs['USB5744_2G:USB5744_2G']
for p in [32,34,35,36]:fix_type(hub,p,'bidirectional')
fix_type(hub,53,'output');fix_type(hub,54,'input');fix_type(hub,56,'passive')
for p in [5,12,15,21,28,33,43,49,16,31,44,55,57]:fix_type(hub,p,'power_in')
register('USB5744_2G',hub)
ft=original_libs['Interface_USB:FT2232HL'];fix_type(ft,6,'passive');fix_type(ft,9,'power_in');register('FT2232HL',ft)
register('USB_C_Receptacle',original_libs['Connector:USB_C_Receptacle'])
for n in ['R','C']:register(n,resolve('/usr/share/kicad/symbols/Device.kicad_sym',n))
register('USBLC6_2SC6',resolve('/usr/share/kicad/symbols/Power_Protection.kicad_sym','USBLC6-2SC6'))
register('SiT8008_2520',resolve('/usr/share/kicad/symbols/Oscillator.kicad_sym','SiT8008xx-1x-xxE'))
register('SolderJumper_2_Bridged',resolve('/usr/share/kicad/symbols/Jumper.kicad_sym','SolderJumper_2_Bridged'))
# USB3320 functional symbol, pin numbers independently transcribed from DS00001792F Table2-1.
phy_names={1:'CLKOUT',2:'NXT',3:'DATA0',4:'DATA1',5:'DATA2',6:'DATA3',7:'DATA4',8:'REFSEL0',9:'DATA5',10:'DATA6',11:'REFSEL1',12:'NC',13:'DATA7',14:'REFSEL2',15:'SPK_L',16:'SPK_R',17:'CPEN',18:'DP',19:'DM',20:'VDD33',21:'VBAT',22:'VBUS',23:'ID',24:'RBIAS',25:'XO',26:'REFCLK',27:'RESETB',28:'VDD18',29:'STP',30:'VDD18',31:'DIR',32:'VDDIO',33:'EPAD'}
phy=nd('(symbol "USB3320C_EZK" (pin_names (offset 1.016)) (in_bom yes) (on_board yes) (property "Reference" "U" (at 0 48.26 0) (effects (font (size 1.27 1.27)))) (property "Value" "USB3320C-EZK" (at 0 45.72 0) (effects (font (size 1.27 1.27)))) (symbol "USB3320C_EZK_0_1" (rectangle (start -22.86 43.18) (end 22.86 -43.18) (stroke (width .254) (type default)) (fill (type background)))) (symbol "USB3320C_EZK_1_1"))')
sub=get(phy,'symbol')[-1]
left=[18,19,22,23,24,26,25,27,8,11,14,15,16,17,12]
right=[1,31,2,29,3,4,5,6,7,9,10,13]
for side,nums in [('L',left),('R',right)]:
    for i,n in enumerate(nums):
        typ='bidirectional' if n in [3,4,5,6,7,9,10,13,15,16,18,19] else 'output' if n in [1,2,17,25,31] else 'no_connect' if n==12 else 'passive' if n==24 else 'input'
        xx=-27.94 if side=='L' else 27.94;ang=0 if side=='L' else 180;yy=38.1-i*5.08
        sub.append(nd(f'(pin {typ} line (at {xx} {yy:.4f} {ang}) (length 5.08) (name "{phy_names[n]}" (effects (font (size 1 1)))) (number "{n}" (effects (font (size 1 1)))))'))
for n,x,y,ang in [(21,-15.24,48.26,270),(20,-5.08,48.26,270),(32,5.08,48.26,270),(28,15.24,48.26,270),(30,20.32,48.26,270),(33,0,-48.26,90)]:
    typ='power_out' if n==20 else 'power_in'
    sub.append(nd(f'(pin {typ} line (at {x} {y} {ang}) (length 5.08) (name "{phy_names[n]}" (effects (font (size 1 1)))) (number "{n}" (effects (font (size 1 1)))))'))
register('USB3320C_EZK',phy)

FP=H/'libraries/footprints/RPU_USB.pretty';FP.mkdir(exist_ok=True)
def cpfoot(path,name=None):
    src=Path('/usr/share/kicad/footprints')/path; dst=FP/(name or src.name);shutil.copy2(src,dst)
    return 'RPU_USB:'+dst.stem
hubfp=cpfoot('USB5744_2G.pretty/QFN40P700X700X100-57N.kicad_mod')
ftfp=cpfoot('Package_QFP.pretty/LQFP-64_10x10mm_P0.5mm.kicad_mod')
connfp=cpfoot('Connector_USB.pretty/USB_C_Receptacle_Amphenol_12401548E4-2A.kicad_mod')
phyfp=cpfoot('Package_DFN_QFN.pretty/QFN-32-1EP_5x5mm_P0.5mm_EP3.3x3.3mm.kicad_mod')
oscfp=cpfoot('Oscillator.pretty/Oscillator_SMD_SiT_PQFN-4Pin_2.5x2.0mm.kicad_mod')
esdfp=cpfoot('Package_TO_SOT_SMD.pretty/SOT-23-6.kicad_mod')
rfp=cpfoot('Resistor_SMD.pretty/R_0402_1005Metric.kicad_mod');cfp=cpfoot('Capacitor_SMD.pretty/C_0402_1005Metric.kicad_mod')
c6fp=cpfoot('Capacitor_SMD.pretty/C_0603_1608Metric.kicad_mod')
jfp=cpfoot('Jumper.pretty/SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm.kicad_mod')
def setprop(a,k,v,x=None,y=None,hide=False):
    pp=next((p for p in get(a,'property') if p[1]==k),None)
    if pp is None:
        pp=nd(f'(property {json.dumps(k)} {json.dumps(v)} (at 0 0 0) (effects (font (size 1 1)) hide))');a.append(pp)
    pp[2]=q(v)
    if x is not None:get(pp,'at')[0][1:]=[str(x),str(y),'0']
def add(name,ref,val,x,y,foot,rotation=0):
    a=existing.get(ref)
    if a is None:
        a=nd(f'(symbol (lib_id "RPU_USB:{name}") (at {x} {y} {rotation}) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid "{uid()}") (instances (project "RPU-1" (path "/{rootid}/{sheetid}" (reference "{ref}") (unit 1)))))');s.append(a)
    else:
        get(a,'lib_id')[0][1]=q('RPU_USB:'+name);get(a,'at')[0][1:]=list(map(str,[x,y,rotation]))
    setprop(a,'Reference',ref,x+5.08,y-5.08);setprop(a,'Value',val,x+5.08,y-2.54);setprop(a,'Footprint',foot)
    # Rectangular IC references above body, not inside signal rows.
    if ref.startswith('U') and ref!='U7':
        top=55.88 if ref=='U4' else 43.18 if ref=='U5' else 50.8
        setprop(a,'Reference',ref,x,y-top-5.08);setprop(a,'Value',val,x,y-top-2.54)
    loc[ref]=(x,y);placed[ref]=a;pins[ref]={}
    import math
    c=round(math.cos(math.radians(rotation)));sn=round(math.sin(math.radians(rotation)))
    for b in get(defs[name],'symbol'):
        for pin in get(b,'pin'):
            at=get(pin,'at')[0];px,py=map(float,at[1:3]);n=str(get(pin,'number')[0][1])
            pins[ref][n]=(round(x+px*c-py*sn,5),round(y-px*sn-py*c,5),(int(at[3])+rotation)%360)
            if not any(z[1]==n for z in get(a,'pin')):a.append(nd(f'(pin "{n}" (uuid "{uid()}"))'))
    bom.append([ref,val,foot]);return a
def line(p1,p2):
    if p1==p2:return
    assert p1[0]==p2[0] or p1[1]==p2[1],(p1,p2)
    s.append(nd(f'(wire (pts (xy {p1[0]} {p1[1]}) (xy {p2[0]} {p2[1]})) (stroke (width 0) (type default)) (uuid "{uid()}"))'))
def label(net,point,kind='label',angle=0):
    shape=' (shape bidirectional)' if kind=='global_label' else ''
    s.append(nd(f'({kind} {json.dumps(net)}{shape} (at {point[0]} {point[1]} {angle}) (effects (font (size 1 1)) (justify left bottom)) (uuid "{uid()}"))'))
def nc(ref,num):
    xx,yy,_=pins[ref][str(num)];s.append(nd(f'(no_connect (at {xx} {yy}) (uuid "{uid()}"))'));assigned[(ref,str(num))]='NC'
def terminal(ref,num,net,globalnet=False,length=7.62):
    num=str(num);xx,yy,ang=pins[ref][num];dx,dy={0:(-length,0),180:(length,0),90:(0,length),270:(0,-length)}[ang]
    end=(round(xx+dx,5),round(yy+dy,5));key=(ref,num)
    if key in assigned:assert assigned[key]==net;return end
    # Coincident stacked pins need exactly one wire/label.
    same=[k for k in assigned if k[0]==ref and pins[ref][k[1]][:2]==(xx,yy)]
    if same:assert assigned[same[0]]==net
    else:line((xx,yy),end);label(net,end,'global_label' if globalnet else 'label',90 if ang in [90,270] else 0)
    assigned[key]=net;return end
def note(text,x,y,size=1.3):
    s.append(nd(f'(text {json.dumps(text)} (at {x} {y} 0) (effects (font (size {size} {size})) (justify left top)) (uuid "{uid()}"))'))
rn=102;cn=300
def resistor(value,net1,net2,x,y,ref=None):
    global rn
    ref=ref or f'R{rn}';rn+=1 if ref!='R101' else 0
    add('R',ref,value,x,y,rfp);terminal(ref,1,net1,net1 in global_names);terminal(ref,2,net2,net2 in global_names);return ref
def cap(value,rail,x,y,package=None):
    global cn
    ref=f'C{cn}';cn+=1;add('C',ref,value,x,y,package or cfp);terminal(ref,1,rail,rail in global_names);terminal(ref,2,'GND',True);return ref
global_names={'GND','VBUS_USB_IN','+5V_USB_PROTECTED','+3V3_USB','+1V2_USB_HUB','+3V3_CONFIG','+3V3_MIO','+1V8_AUX','USB_PHY_RESET_B','UART_RX','UART_TX','JTAG_TCK','JTAG_TDI','JTAG_TDO','JTAG_TMS'}|{f'USB_ULPI_D[{i}]' for i in range(8)}|{'USB_ULPI_CLK','USB_ULPI_DIR','USB_ULPI_NXT','USB_ULPI_STP'}

add('USB_C_Receptacle','J3','USB Type-C / USB2 UFP',50.8,91.44,connfp)
add('USB5744_2G','U5','USB5744/2G',355.6,132.08,hubfp)
add('FT2232HL','U4','FT2232HL',647.7,142.24,ftfp)
add('USB3320C_EZK','U6','USB3320C-EZK',355.6,370.84,phyfp)
add('USBLC6_2SC6','U7','USBLC6-2SC6',160.02,83.82,esdfp)
note('RPU-D1 USB2 SUBSYSTEM — USB-C > HUB > ZYNQ + DEBUG',25.4,20.32,2.0)
note('PROPOSED implementation / no hardware validation. USB3 lanes intentionally unused.\nPower-management rails and USB current qualification remain OPEN; see USB-IMPLEMENTATION.md.',25.4,30.48)
note('USB-C: 5 V sink, USB2 only; two independent Rd.\nNo PD negotiation; do not infer 1.5 A / 3 A from Rd.\nMain load must remain disabled until permitted current is established.',25.4,152.4)

# USB-C USB2 reversible pairs joined before the ESD protector.
for n,net in [('A6','USB_UP_DP'),('B6','USB_UP_DP'),('A7','USB_UP_DM'),('B7','USB_UP_DM')]:
    num=str(n);xx,yy,_=pins['J3'][num]
    xx2=88.9 if net.endswith('DP') else 99.06
    line((xx,yy),(xx2,yy));assigned[('J3',num)]=net
for nums,x,net in [(['A6','B6'],88.9,'USB_UP_DP'),(['A7','B7'],99.06,'USB_UP_DM')]:
    ys=[pins['J3'][n][1] for n in nums];line((x,min(ys)),(x,max(ys)));label(net,(x,min(ys)))
for n in ['A4','A9','B4','B9']:terminal('J3',n,'VBUS_USB_IN',True)
for n in ['A1','A12','B1','B12']:terminal('J3',n,'GND',True)
terminal('J3','S1','USB_SHIELD')
resistor('0R','USB_SHIELD','GND',30.48,139.7)
terminal('J3','A5','USB_CC1');terminal('J3','B5','USB_CC2')
resistor('5.1k 1%','USB_CC1','GND',116.84,111.76)
resistor('5.1k 1%','USB_CC2','GND',142.24,111.76)
for n in ['A2','A3','A10','A11','B2','B3','B10','B11','A8','B8']:nc('J3',n)
cap('2.2uF 25V X7R','VBUS_USB_IN',172.72,124.46,c6fp)
for n,net in [(1,'USB_UP_DP'),(3,'USB_UP_DM'),(6,'HUB_UP_DP'),(4,'HUB_UP_DM'),(5,'VBUS_USB_IN'),(2,'GND')]:terminal('U7',n,net,net in global_names)

# Hub fixed embedded topology. P1/P2 non-removable; P3/P4 disabled at boot.
hubnets={37:'HUB_VBUS_DET',52:'GND',56:'HUB_RBIAS',42:'HUB_RESET_N',41:'HUB_CFG_NON_REM',40:'HUB_CFG_BC_EN',1:'USB_ZYNQ_DP',2:'USB_ZYNQ_DM',8:'USB_FTDI_DP',9:'USB_FTDI_DM',45:'HUB_UP_DP',46:'HUB_UP_DM',54:'HUB_REF_25M',57:'GND'}
for n,net in hubnets.items():terminal('U5',n,net,net in global_names)
for n in [5,12,15,21,28,33,43,49]:terminal('U5',n,'+1V2_USB_HUB',True)
for n in [16,31,44,55]:terminal('U5',n,'+3V3_USB',True)
for n in [17,18,24,25]:terminal('U5',n,'+3V3_USB',True)
for n in [36,35]:terminal('U5',n,f'HUB_PORT{1 if n==36 else 2}_CTL')
for n in [32,34,38,39,53,3,4,6,7,10,11,13,14,19,20,22,23,26,27,29,30,47,48,50,51]:nc('U5',n)
resistor('12k 1%','HUB_RBIAS','GND',254,162.56,'R101')
resistor('10k 1%','HUB_CFG_NON_REM','GND',254,187.96)
resistor('200k 1%','HUB_CFG_BC_EN','GND',284.48,187.96)
resistor('43k 1%','VBUS_USB_IN','HUB_VBUS_DET',228.6,88.9)
resistor('49.9k 1%','HUB_VBUS_DET','GND',254,88.9)
resistor('10k','+3V3_USB','HUB_RESET_N',457.2,88.9)
cap('10uF 10V X7R','HUB_RESET_N',487.68,88.9,c6fp)
note('Reset: 10k / 10uF (vendor checklist); verify rail ramp and effective C.\nNo SPI ROM; straps select P1/P2 non-removable, no BC.\nNo SMBus pull-ups: ROM default enumeration. P3/P4 tied high to disable.\nPRT_CTL1/2 exported for future power-switch/fault integration; no pull-ups.',228.6,228.6)
note('Hub decoupling: one 100nF per physical supply pin, plus local bulk.\n+1V2_USB_HUB requires a dedicated regulator on 13_Power_Management.',228.6,269.24)
for i in range(8):cap('100nF 10V X7R','+1V2_USB_HUB',228.6+i*25.4,292.1)
for i in range(4):cap('100nF 10V X7R','+3V3_USB',228.6+i*25.4,254)
cap('4.7uF 10V X7R','+1V2_USB_HUB',457.2,292.1,c6fp)
cap('4.7uF 10V X7R','+3V3_USB',457.2,254,c6fp)

# PHY peripheral-only, 12 MHz external oscillator / REFSEL[2:0]=010.
phynets={18:'USB_ZYNQ_DP',19:'USB_ZYNQ_DM',22:'PHY_VBUS_SENSE',23:'PHY_3V3_LDO',24:'PHY_RBIAS',26:'PHY_REF_12M',27:'USB_PHY_RESET_B',8:'GND',11:'+3V3_MIO',14:'GND',21:'+5V_USB_PROTECTED',20:'PHY_3V3_LDO',32:'+3V3_MIO',28:'+1V8_AUX',30:'+1V8_AUX',33:'GND',1:'USB_ULPI_CLK',31:'USB_ULPI_DIR',2:'USB_ULPI_NXT',29:'USB_ULPI_STP'}
for i,n in enumerate([3,4,5,6,7,9,10,13]):phynets[n]=f'USB_ULPI_D[{i}]'
for n,net in phynets.items():terminal('U6',n,net,net in global_names)
for n in [12,15,16,17,25]:nc('U6',n)
resistor('8.06k 1%','PHY_RBIAS','GND',254,388.62)
resistor('10k 5%','VBUS_USB_IN','PHY_VBUS_SENSE',254,350.52)
resistor('10k','+3V3_MIO','USB_PHY_RESET_B',457.2,368.3)
cap('2.2uF 10V X7R','PHY_3V3_LDO',254,429.26,c6fp)
cap('100nF 10V X7R','+5V_USB_PROTECTED',228.6,474.98)
cap('100nF 10V X7R','+1V8_AUX',254,474.98)
cap('100nF 10V X7R','+1V8_AUX',279.4,474.98)
cap('100nF 10V X7R','+3V3_MIO',304.8,474.98)
note('ULPI: MIO bank 501 at 3.3 V; 60 MHz sourced by PHY CLKOUT.\nRESETB driven by PS MIO52 (USB_PHY_RESET_B).\nVBAT needs protected 5 V; VDD33 LDO output only feeds this PHY.\nVDD18 uses +1V8_AUX; do not connect to FTDI internal 1.8 V.\nREFSEL2/1/0=0/1/0. ID tied high for peripheral-only mode.',228.6,508)

# FTDI internal LDO and independent target I/O power. Host enables MPSSE A;
# B is asynchronous UART. Disconnect bridges before an external debugger.
ftnets={50:'+3V3_USB',49:'FTDI_1V8_CORE',4:'+3V3_USB',9:'+3V3_USB',6:'FTDI_REF',14:'FTDI_RESET_N',2:'FTDI_REF_12M',13:'GND',16:'FTDI_TCK',17:'FTDI_TDI',18:'FTDI_TDO',19:'FTDI_TMS',38:'FTDI_TXD',39:'FTDI_RXD',61:'FTDI_EEDATA'}
for n in [12,37,64]:ftnets[n]='FTDI_1V8_CORE'
for n in [20,31,42,56]:ftnets[n]='+3V3_CONFIG'
for n in [1,5,10,11,15,25,35,47,51]:ftnets[n]='GND'
for n,net in ftnets.items():terminal('U4',n,net,net in global_names)
for n in pins['U4']:
    if ('U4',n) not in assigned:nc('U4',n)
resistor('12k 1%','FTDI_REF','GND',546.1,157.48)
resistor('1k','+3V3_USB','FTDI_RESET_N',546.1,182.88)
resistor('10k','+3V3_USB','FTDI_EEDATA',546.1,228.6)
note('No EEPROM: default dual UART / 0403:6010, no unique serial.\nHost selects MPSSE on channel A; channel B is UART.\nReserve EEPROM if persistent descriptors / serial / power settings are needed.\nPRT_CTL2 integration and suspend-current policy remain OPEN.',530.86,274.32)
for i,n in enumerate([12,37,64]):cap('100nF 10V X7R','FTDI_1V8_CORE',546.1+i*25.4,325.12)
cap('4.7uF 10V X7R','FTDI_1V8_CORE',622.3,325.12,c6fp)
for i in range(4):cap('100nF 10V X7R','+3V3_CONFIG',546.1+i*25.4,363.22)
for i in range(3):cap('100nF 10V X7R','+3V3_USB',546.1+i*25.4,401.32)
cap('4.7uF 10V X7R','+3V3_USB',622.3,401.32,c6fp)
note('FTDI capacitors: 3 x VCORE, 4 x VCCIO, VPHY, VPLL, VREGIN.\nPlace each 100nF at its supply pin. No external USB pull-up/series resistors.\nVREGOUT is local 1.8 V; never tie it to an independently driven rail.',530.86,434.34)
for i,(source,dest) in enumerate([('FTDI_TCK','JTAG_TCK'),('FTDI_TDI','JTAG_TDI'),('FTDI_TMS','JTAG_TMS'),('FTDI_TDO','JTAG_TDO'),('FTDI_TXD','UART_RX'),('FTDI_RXD','UART_TX')]):
    ref=f'JP{i+2}';add('SolderJumper_2_Bridged',ref,'DEBUG DISCONNECT',749.3,76.2+i*25.4,jfp)
    terminal(ref,1,source);terminal(ref,2,dest,True)
note('JP2..JP7 closed = USB debug enabled.\nOpen JTAG bridges before external JTAG drive;\nopen UART_TX-to-target bridge before external UART drive.\nUnpowered-target protection requires power-sequence review.',701.04,251.46)

# Separate factory-programmed oscillators avoid unverified two-load fanout.
for ref,freq,net,x,y in [('Y1','25.000000','HUB_REF_25M',152.4,228.6),('Y2','12.000000','PHY_REF_12M',152.4,388.62),('Y3','12.000000','FTDI_REF_12M',723.9,330.2)]:
    part=f'SiT8008BI-12-33E-{freq}'
    add('SiT8008_2520',ref,part,x,y,oscfp)
    for n,sig in [(1,'+3V3_USB'),(4,'+3V3_USB'),(2,'GND'),(3,net)]:terminal(ref,n,sig,sig in global_names)
    cap('100nF 10V X7R','+3V3_USB',x-30.48,y)
note('Y1: 25 MHz, 3.3 V, +/-25 ppm. Y2/Y3: 12 MHz, 3.3 V, +/-25 ppm.\nNo crystal load capacitors required. Verify jitter at selected frequencies.\nPHY and FTDI clocks are deliberately independent; ULPI clock is 60 MHz.',25.4,457.2)

# Retain the existing sheet contract, but place its scalar ports on the real PHY nets.
for i,h in enumerate(get(s,'hierarchical_label')):
    name=str(h[1]);x=457.2;y=411.48+i*7.62
    get(h,'at')[0][1:]=list(map(str,[x,y,0]))
    if '[' not in name:
        line((x,y),(x-7.62,y));label(name,(x-7.62,y),'global_label')
    else:
        # The existing root contract is a documentation bus; actual 8 scalar
        # global nets carry connectivity until root buses are implemented.
        note('ULPI data bus: eight scalar global nets USB_ULPI_D[0]..[7]',419.1,y+3.81,.9)
note('OPEN BEFORE RELEASE: CC current detection / load gating, protected input power,\nhub 1.2 V regulator, hub port-power policy, debug isolation, descriptors,\nfootprint mechanical sign-off, signal integrity / suspend / power sequencing.\nNo claim of complete USB compliance or manufacturing readiness.',530.86,508,1.2)
assert set(pins)==set(placed)
for ref,pp in pins.items():
    assert all((ref,n) in assigned for n in pp),(ref,set(pp)-{n for r,n in assigned if r==ref})
save(F,s);save(H/'libraries/symbols/RPU_USB.kicad_sym',libroot)
for fn,kind,uri in [('sym-lib-table','KiCad','libraries/symbols/RPU_USB.kicad_sym'),('fp-lib-table','KiCad','libraries/footprints/RPU_USB.pretty')]:
    table=load(H/fn);assert not any(get(x,'name')[0][1]=='RPU_USB' for x in get(table,'lib'))
    table.append(nd(f'(lib (name "RPU_USB") (type "{kind}") (uri "${{KIPRJMOD}}/{uri}") (options "") (descr "USB sheet local libraries; see USB-IMPLEMENTATION audit"))'));save(H/fn,table)
out=P/'docs/validation/usb-sheet'
with (out/'intended-pin-nets.csv').open('w') as f:
    w=csv.writer(f);w.writerow(['reference','pin','intended_net']);w.writerows((r,n,net) for (r,n),net in sorted(assigned.items()))
with (H/'bom/usb-sheet.csv').open('w') as f:
    w=csv.writer(f);w.writerow(['reference','value','footprint']);w.writerows(bom)
print(f'Updated USB sheet: {len(placed)} components; {len(get(s,"wire"))} wires; {len(assigned)} classified pins')
