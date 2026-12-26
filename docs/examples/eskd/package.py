"""Audit the assembled print set and collect the per-page exports after album.py."""
from collections import Counter
import csv
import json
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
WORK=HERE/'work'
BASE='ДЕМО.464514.001'
E3=BASE+'Э3'
PE=BASE+'ПЭ3'
ARCHIVE=HERE/'RPU-D1_004-A_ESKD.zip'
SUITES='structure root boot clock common_io ddr debug power ps rf_digital rf_frontend rf_power sync zynq_pl zynq_power usb'.split()

def readcsv(name):
    with (HERE/name).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

def verify():
    xml=ET.parse(WORK/'project.xml')
    contacts={(p.get('ref'),p.get('pin')):n.get('name') for n in xml.findall('nets/net') for p in n.findall('node')}
    trace=readcsv('connections.csv')
    parts=readcsv('positions.csv')
    assert len(contacts)==len(trace)==2571
    assert len(parts)==len({r['E3_ref'] for r in parts})==608
    assert contacts=={(r['KiCad_ref'],r['pin']):r['KiCad_net'] for r in trace}
    assert {r['KiCad_ref']:r['E3_ref'] for r in parts}=={r['KiCad_ref']:r['E3_ref'] for r in trace}
    assert {r['E3_ref'] for r in parts if r['DNP']=='1'}=={'C202','C628','C629'}
    assert {r['E3_ref'] for r in parts if r['KiCad_value']=='TBD'}=={'C404','C405'}
    assert len({r['KiCad_net'] for r in trace})==613
    for code,n in [(E3,39),(PE,13)]:
        path=HERE/(code+'.pdf')
        pages=subprocess.check_output(['mutool','show',path,'pages']).decode().splitlines()
        assert len(pages)==n
        outline=subprocess.check_output(['mutool','show',path,'outline']).decode()
        assert list(map(int,re.findall(r'#page=(\d+)',outline)))==list(range(1,n+1))
        if code==E3:
            refs=[line.split(' = ')[1] for line in pages]
            for i in range(1,n+1):
                dests=subprocess.check_output(['mutool','show',path,f'pages/{i}/Annots/*/Dest']).decode()
                links=re.findall(r'(\d+ 0 R) /Fit',dests)
                assert len(links)==(27 if i==1 else 1),(i,dests[:140])
                assert all(d in refs for d in links)
                if i>1:assert links==[refs[0]]
        subprocess.run(['pdftoppm','-png','-r','135',path,WORK/'proof'],check=True)
        for i in range(1,n+1):
            img=(HERE/'sheets'/f'{code}_{i:02}.png').read_bytes()
            assert (WORK/f'proof-{i:02}.png').read_bytes()==img,(code,i)
        print(code,'verified',n,'bookmarks and full-resolution proofs.')
    erc=json.loads((WORK/'erc.json').read_text())
    drc=json.loads((WORK/'drc.json').read_text())
    assert Counter(e['type'] for s in erc['sheets'] for e in s['violations'])=={'power_pin_not_driven':18,'label_dangling':3}
    assert Counter(e['type'] for e in drc['violations'])=={'clearance':15,'copper_edge_clearance':13}
    assert len(drc['unconnected_items'])==499 and not drc['schematic_parity']
    with (WORK/'checks.txt').open('w',encoding='utf-8') as log:
        for name in SUITES:
            test='tests/validate_'+name+'.py'
            args=[sys.executable,test]
            if name!='usb':args+=['--netlist',WORK/'project.xml']
            proc=subprocess.run(args,cwd=ROOT,capture_output=True,text=True,check=True)
            print(test,proc.stdout,sep='\n',file=log)
    print(len(SUITES),'project validations passed.')

def pack():
    output=WORK/ARCHIVE.name
    with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED,compresslevel=7) as z:
        for name in ['README.md',E3+'.pdf',PE+'.pdf','positions.csv','connections.csv']:
            z.write(HERE/name,name)
        for script in ('album.py','navigation.js','package.py'):
            z.write(HERE/script,'source/eskd/'+script)
        z.write(HERE.parent/'sync15'/'draw.py','source/sync15/draw.py')
        for code,n,folder in [(E3,39,'E3'),(PE,13,'PE3')]:
            for i in range(1,n+1):
                for ext in ('pdf','png','dxf'):
                    name=f'{code}_{i:02}.{ext}'
                    z.write(HERE/'sheets'/name,folder+'/'+ext.upper()+'/'+name)
        for name in ('erc.json','drc.json','checks.txt'):
            z.write(WORK/name,'review/'+name)
    with zipfile.ZipFile(output) as z:
        assert len(z.namelist())==168 and z.testzip() is None
    output.replace(ARCHIVE)
    print('Verified',ARCHIVE.name)

if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions must be enabled.')
    verify()
    pack()
