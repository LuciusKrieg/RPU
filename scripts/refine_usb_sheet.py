#!/usr/bin/env python3
"""One-shot readability refinement after initial native USB export."""
from pathlib import Path
import copy,csv,uuid,json,math
from sexpr import *
P=Path(__file__).resolve().parents[1];H=P/'hardware';F=H/'schematics/10_USB.kicad_sch';s=load(F);q=Q;uid=lambda:str(uuid.uuid4());nd=parse
assert len(get(s,'symbol'))==65
syms={next(p[2] for p in get(z,'property') if p[1]=='Reference'):z for z in get(s,'symbol')}
lib=load(H/'libraries/symbols/RPU_USB.kicad_sym')
# SnapEDA hidden power pins cause implicit global net aliases. Make physical
# power pins explicit, one pin per top-side endpoint (audited numbers unchanged).
for container in [get(s,'lib_symbols')[0],lib]:
    hub=next(z for z in get(container,'symbol') if str(z[1]).split(':')[-1]=='USB5744_2G')
    for i,n in enumerate([5,12,15,21,28,33,43,49,16,31,44,55]):
        p=next(p for p in walk(hub) if p and p[0]=='pin' and get(p,'number') and get(p,'number')[0][1]==str(n))
        p[:]=[x for x in p if not(isinstance(x,list) and x[0]=='hide') and x!='hide']
        get(p,'at')[0][1:]=[str(-27.94+i*5.08),'45.72','270'];get(p,'length')[0][1]='7.62'
        for k in ['name','number']:
            font=get(get(get(p,k)[0],'effects')[0],'font')[0];get(font,'size')[0][1:]=['.9','.9']
# Show new references/values (the first writer hid properties created from scratch).
for ref,a in syms.items():
    for p in get(a,'property'):
        if p[1] in ['Reference','Value']:
            ef=get(p,'effects')[0];ef[:]=[v for v in ef if v!='hide' and not(isinstance(v,list) and v[0]=='hide')]
    if ref=='U5':
        for p in get(a,'property'):
            if p[1] in ['Reference','Value']:get(p,'at')[0][2]=str(132.08-(55.88 if p[1]=='Reference' else 53.34))
# Remove obsolete skeleton notes (their originals remain in the snapshot).
oldnotes={'10_USB','See docs/architecture/INTERFACES.md and PIN-ALLOCATION.md before implementation.','Task 002: verified Zynq endpoints only; incomplete circuits remain OPEN.','USB 2.0 ULPI PHY and Type-C UFP'}
s[:]=[v for v in s if not(isinstance(v,list) and v[0]=='text' and v[1] in oldnotes)]
for t in get(s,'text'):
    t[1]=q(str(t[1]).replace('\u2014','-'))
    if str(t[1]).startswith('Reset:'):get(t,'at')[0][2]='213.36'
    if str(t[1]).startswith('Hub decoupling:'):get(t,'at')[0][2]='312.42'
    if str(t[1]).startswith('FTDI capacitors:'):get(t,'at')[0][2]='459.74'
    if str(t[1]).startswith('JP2..JP7'):get(t,'at')[0][1:3]=['701.04','205.74']
    if str(t[1]).startswith('Y1:'):get(t,'at')[0][1:3]=['25.4','495.3']
def move(ref,x,y):
    a=syms[ref];at=get(a,'at')[0];dx=x-float(at[1]);dy=y-float(at[2]);at[1:3]=[str(x),str(y)]
    for p in get(a,'property'):
        ppos=get(p,'at')[0];ppos[1:3]=[str(round(float(ppos[1])+dx,5)),str(round(float(ppos[2])+dy,5))]
rows=list(csv.DictReader((P/'docs/validation/usb-sheet/intended-pin-nets.csv').open()))
nets={(r['reference'],r['pin']):r['intended_net'] for r in rows}
# Actual FTDI USB pins were omitted in first construction, caught by independent topology review.
nets['U4','7']='USB_FTDI_DM';nets['U4','8']='USB_FTDI_DP'
# ESD channels are equivalent: assign upper channel to D-, avoiding a crossing.
for n in ['1','6']:nets['U7',n]='USB_UP_DM' if n=='1' else 'HUB_UP_DM'
for n in ['3','4']:nets['U7',n]='USB_UP_DP' if n=='3' else 'HUB_UP_DP'
def find_r(value,net):
    return next(ref for ref,a in syms.items() if ref.startswith('R') and next(p[2] for p in get(a,'property') if p[1]=='Value')==value and nets.get((ref,'1'))==net)
rb=find_r('12k 1%','HUB_RBIAS');move(rb,292.1,123.19)
rf=find_r('12k 1%','FTDI_REF');move(rf,584.2,115.57)
rr=find_r('1k','+3V3_USB');move(rr,571.5,128.27)
rt=find_r('43k 1%','VBUS_USB_IN');rl=find_r('49.9k 1%','HUB_VBUS_DET');move(rt,254,73.66);move(rl,254,99.06)
rh=find_r('10k','+3V3_USB');move(rh,457.2,132.08)
ch=next(r for (r,n),net in nets.items() if r.startswith('C') and n=='1' and net=='HUB_RESET_N');move(ch,482.6,139.7)
# Reduce bridge pitch; the sixth bridge otherwise overlapped the instruction block.
for i in range(6):move(f'JP{i+2}',749.3,76.2+i*20.32)
pinpos={}
for ref,a in syms.items():
    name=get(a,'lib_id')[0][1];d=next(x for x in get(get(s,'lib_symbols')[0],'symbol') if x[1]==name);at=get(a,'at')[0];x,y,angle=map(float,at[1:]);c=round(math.cos(math.radians(angle)));sn=round(math.sin(math.radians(angle)))
    for b in get(d,'symbol'):
        for p in get(b,'pin'):
            z=get(p,'at')[0];px,py=map(float,z[1:3]);n=str(get(p,'number')[0][1]);pinpos[ref,n]=(round(x+px*c-py*sn,5),round(y-px*sn-py*c,5),(int(z[3])+int(angle))%360)
s[:]=[v for v in s if not(isinstance(v,list) and v[0] in ['wire','label','global_label','no_connect','junction'])]
def wire(a,b):
    a=tuple(round(v,5) for v in a);b=tuple(round(v,5) for v in b)
    if a==b:return
    assert a[0]==b[0] or a[1]==b[1],(a,b)
    s.append(nd(f'(wire (pts (xy {a[0]} {a[1]}) (xy {b[0]} {b[1]})) (stroke (width 0) (type default)) (uuid "{uid()}"))'))
def path(*pp):
    for a,b in zip(pp,pp[1:]):wire(a,b)
def pos(r,n):return pinpos[r,str(n)][:2]
globals={'GND','VBUS_USB_IN','+5V_USB_PROTECTED','+3V3_USB','+1V2_USB_HUB','+3V3_CONFIG','+3V3_MIO','+1V8_AUX','USB_PHY_RESET_B','UART_RX','UART_TX','JTAG_TCK','JTAG_TDI','JTAG_TDO','JTAG_TMS'}
def lab(net,p,angle=0):
    kind='global_label' if net in globals or net.startswith('USB_ULPI_') else 'label';shape=' (shape bidirectional)' if kind=='global_label' else ''
    s.append(nd(f'({kind} {json.dumps(net)}{shape} (at {p[0]} {p[1]} {angle}) (effects (font (size 1 1)) (justify left bottom)) (uuid "{uid()}"))'))
handled=set()
def mark(*keys):handled.update((r,str(n)) for r,n in keys)
def stub(r,n,net=None,length=7.62):
    key=(r,str(n));net=net or nets[key];xx,yy,ang=pinpos[key];dx,dy={0:(-length,0),180:(length,0),90:(0,length),270:(0,-length)}[ang];end=(round(xx+dx,5),round(yy+dy,5));wire((xx,yy),end);lab(net,end,90 if ang in [90,270] else 0);handled.add(key);return end
def ground_from(r,n):stub(r,n,'GND',5.08)
# Functional connector/ESD block with real continuous differential wiring.
for n in ['A7','B7']:
    p=pos('J3',n);wire(p,(99.06,p[1]));mark(('J3',n))
path((99.06,78.74),(99.06,81.28),(99.06,83.82),pos('U7',1));lab('USB_UP_DM',(116.84,83.82));mark(('U7',1))
for n in ['A6','B6']:
    p=pos('J3',n);wire(p,(88.9,p[1]));mark(('J3',n))
path((88.9,83.82),(88.9,86.36),pos('U7',3));lab('USB_UP_DP',(116.84,86.36));mark(('U7',3))
for p in [(99.06,81.28),(88.9,86.36)]:
    s.append(nd(f'(junction (at {p[0]} {p[1]}) (diameter 0) (color 0 0 0 0) (uuid "{uid()}"))'))
# Hub VBUS divider with an explicit middle node to VBUS_DET.
stub(rt,1);path(pos(rt,2),(254,86.36),pos(rl,1));ground_from(rl,2)
path((254,86.36),(279.4,86.36),(279.4,104.14),pos('U5',37));lab('HUB_VBUS_DET',(279.4,91.44));mark((rt,2),(rl,1),('U5',37))
s.append(nd(f'(junction (at 254 86.36) (diameter 0) (color 0 0 0 0) (uuid "{uid()}"))'))
# Bias resistor wired directly beside hub.
wire(pos('U5',56),pos(rb,1));ground_from(rb,2);mark(('U5',56),(rb,1))
# Hub reset RC is a single connected functional block.
stub(rh,1);wire(pos(rh,2),pos(ch,1));lab('HUB_RESET_N',pos(ch,1));ground_from(ch,2);mark((rh,2),(ch,1))
# FTDI REF network and reset pull-up, routed without crossing resistor bodies.
path(pos('U4',6),(596.9,127),(596.9,111.76),pos(rf,1));ground_from(rf,2);mark(('U4',6),(rf,1))
wire(pos('U4',14),pos(rr,2));stub(rr,1);mark(('U4',14),(rr,2))
# Capacitor banks share drawn supply and return buses. Split each wire at the
# capacitor connection and add visible junctions; no reliance on crossing wires.
groups={}
for ref in syms:
    if ref.startswith('C') and ref!=ch:
        key=(nets[ref,'1'],round(float(get(syms[ref],'at')[0][2]),4))
        groups.setdefault(key,[]).append(ref)
for (rail,y),refs in groups.items():
    if len(refs)<2:continue
    refs.sort(key=lambda r:pos(r,1)[0]);top=y-10.16;bot=y+10.16
    xs=[pos(r,1)[0] for r in refs]
    for ref in refs:
        xx=pos(ref,1)[0];wire(pos(ref,1),(xx,top));wire(pos(ref,2),(xx,bot));mark((ref,1),(ref,2))
    for a,b in zip(xs,xs[1:]):wire((a,top),(b,top));wire((a,bot),(b,bot))
    lab(rail,(xs[0],top));lab('GND',(xs[0],bot))
    for xx in xs[1:-1]:
        for yy in [top,bot]:s.append(nd(f'(junction (at {xx} {yy}) (diameter 0) (color 0 0 0 0) (uuid "{uid()}"))'))
# Each local clock has an explicitly wired local bypass and OE-to-VDD tie.
for r in ['Y1','Y2','Y3']:
    xx,yy=map(float,get(syms[r],'at')[0][1:3]);c=next(ref for ref in syms if ref.startswith('C') and tuple(map(float,get(syms[ref],'at')[0][1:3]))==(xx-30.48,yy))
    p=pos(r,4);top=yy-15.24
    path(p,(xx,top),(xx-30.48,top),pos(c,1));lab('+3V3_USB',(xx,top));path(pos(r,1),(xx-15.24,yy),(xx-15.24,top));mark((r,1),(r,4),(c,1));ground_from(c,2);ground_from(r,2)
# Other endpoints use local labels between functional blocks, globals only for
# real inter-sheet nets. Stacked connector power pins share one wire.
donecoords={}
for key,net in nets.items():
    if key in handled:continue
    p=pinpos[key];coord=p[:2]
    if net=='NC':s.append(nd(f'(no_connect (at {coord[0]} {coord[1]}) (uuid "{uid()}"))'));continue
    old=donecoords.get((key[0],coord))
    if old is not None:assert old==net;continue
    donecoords[key[0],coord]=net;stub(*key)
for h in get(s,'hierarchical_label'):
    name=str(h[1]);at=get(h,'at')[0];p=(float(at[1]),float(at[2]))
    if '[' not in name:wire(p,(p[0]-7.62,p[1]));lab(name,(p[0]-7.62,p[1]))
# Clear title describing the sheet as a pure skeleton; retain project/revision.
tb=get(s,'title_block')
if tb:
    t=get(tb[0],'title')
    if t:t[0][1]=q('RPU-D1 - USB2 hub, ULPI and USB debug (power integration open)')
save(F,s);save(H/'libraries/symbols/RPU_USB.kicad_sym',lib)
with (P/'docs/validation/usb-sheet/intended-pin-nets.csv').open('w') as f:
    w=csv.writer(f);w.writerow(['reference','pin','intended_net']);w.writerows((r,n,v) for (r,n),v in sorted(nets.items()))
print('Refined functional blocks, explicit hub supply pins, visible component values and FTDI USB nets')
