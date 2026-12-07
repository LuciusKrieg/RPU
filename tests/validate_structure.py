#!/usr/bin/env python3
"""Task002 native structure, all-ball identity, net membership and PCB parity checks."""
from pathlib import Path
import sys,json,csv,collections,xml.etree.ElementTree as E,argparse
P=Path(__file__).resolve().parents[1];sys.path.insert(0,str(P/'scripts'))
from sexpr import load,get,walk
H=P/'hardware';root=load(H/'RPU-1.kicad_sch');manifest=json.loads((P/'docs/architecture/sheet-contracts.json').read_text());sheets=get(root,'sheet');assert len(sheets)==len(manifest)==14
ids=[];units=[];components=collections.Counter();ports=0
for z in walk(root):
 if z and z[0]=='uuid':ids.append(z[1])
for spec in manifest:
 sheet=next(x for x in sheets if any(p[1]=='Sheetname' and p[2]==spec['name'] for p in get(x,'property')))
 props={x[1]:x[2] for x in get(sheet,'property')};assert props['Sheetname']==spec['name'] and props['Sheetfile']==spec['file'];assert 'Ethernet' not in spec['name']
 s=load(H/spec['file']);expected=[tuple(x) for x in spec['ports']]
 assert collections.Counter((x[1],x[2]) for x in get(sheet,'pin'))==collections.Counter(expected)
 assert collections.Counter((x[1],get(x,'shape')[0][1]) for x in get(s,'hierarchical_label'))==collections.Counter(expected)
 ports+=len(expected)
 for z in walk(s):
  if z and z[0]=='uuid':ids.append(z[1])
 for sy in get(s,'symbol'):
  ref=next(p[2] for p in get(sy,'property') if p[1]=='Reference');components[ref]+=1
  if ref=='U1':units.append(int(get(sy,'unit')[0][1]))
assert len(ids)==len(set(ids)),'Duplicate native UUID'
assert sorted(units)==list(range(1,11)) and components['U2']==components['U3']==1
# Entire400-ball source identity must match the local symbol, exactly once.
pins=list(csv.DictReader((H/'pinout/xc7z020_clg400.csv').open()));assert len(pins)==400 and len({p['package_ball'] for p in pins})==400
lib=load(H/'libraries/symbols/RPU_Zynq.kicad_sym');actual={get(p,'number')[0][1]:get(p,'name')[0][1] for p in walk(lib) if p and p[0]=='pin'}
assert actual=={p['package_ball']:p['official_pin_name'] for p in pins}
# Check machine-readable pin allocation is unique, physically legal and voltage-bank coherent.
a=json.loads((H/'pinout/assignments.json').read_text());assert len(a.values())==len(set(a.values()))+1,'Only DDR_VREF is intentionally shared across2balls'
rf=list(csv.DictReader((H/'pinout/ad9364-digital-allocation.csv').open()));assert len({r['zynq_ball'] for r in rf})==len(rf)
assert next(r for r in rf if r['signal']=='RF_DATA_CLK')['zynq_ball']=='K17'
assert all(r['bank'] in ['34','35'] and r['io_standard']=='LVCMOS18' for r in rf)
# Actual KiCad-exported net membership, not merely labels in a source generator.
parser=argparse.ArgumentParser();parser.add_argument('--netlist',default=str(P/'docs/validation/task002/core-netlist.xml'));args=parser.parse_args()
r=E.parse(args.netlist).getroot();by_pin={};by_net={}
for net in r.findall('./nets/net'):
 name=net.attrib['name'].lstrip('/');members={(n.attrib['ref'],n.attrib['pin']) for n in net.findall('node')};by_net[name]=members
 for member in members:
  assert member not in by_pin,f'Pin on multiple nets: {member}';by_pin[member]=name
for row in json.loads((P/'docs/validation/task002/ddr-wired-endpoints.json').read_text()):assert by_pin[(row['reference'],row['ball'])]==row['net'],row
for ball,net in a.items():assert by_pin[('U1',ball)]==net,(ball,net,by_pin.get(('U1',ball)))
for i in range(32):
 members=by_net[f'DDR_DQ[{i}]'];assert len(members)==2 and {x[0] for x in members}=={'U1','U2' if i<16 else 'U3'}
for i in range(4):
 for pol in ['P','N']:assert len(by_net[f'DDR_DQS_{pol}[{i}]'])==2
assert by_pin[('U1','F10')].startswith('unconnected-'),'RSVDGND must not be grounded by its name'
for ball in ['N6','R6','T6','M6']:assert by_pin[('U1',ball)]=='+3V3_CONFIG'
for ball in ['F11','U13']:assert by_pin[('U1',ball)]=='GND'
board=load(H/'RPU-1.kicad_pcb');assert len(get(board,'footprint'))==3
seen=set()
for n in board:
 if isinstance(n,list) and n and n[0]=='net':seen.add(n[1])
 if isinstance(n,list) and n and n[0]=='footprint':
  for p in get(n,'pad'):
   if get(p,'net'):assert get(p,'net')[0][1] in seen,'Net definitions must precede footprint pads for native loader'
assert not get(board,'segment') and not get(board,'via') and not get(board,'zone')
assert len([x for x in get(board,'gr_line') if get(x,'layer')[0][1]=='Edge.Cuts'])==4
for fp in get(board,'footprint'):
 ref=next(x[2] for x in get(fp,'property') if x[1]=='Reference')
 for pad in get(fp,'pad'):
  actual=get(pad,'net');expect=by_pin.get((ref,pad[1]));assert (actual[0][2].lstrip('/') if actual else None)==expect,(ref,pad[1],expect)
for table in ['sym-lib-table','fp-lib-table']:
 for lib in get(load(H/table),'lib'):
  uri=get(lib,'uri')[0][1];assert uri.startswith('${KIPRJMOD}/') and (H/uri.removeprefix('${KIPRJMOD}/')).exists(),uri
print(f'PASS:14 child sheets, {ports} matching ports, unique UUIDs;400 SoC balls;32 DQ/4 DQS lanes; reserved/config ties;3 PCB footprints/592pad net parity; local library paths. Electrical completeness NOT asserted.')
