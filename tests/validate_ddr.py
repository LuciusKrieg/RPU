"""Cross-check DDR3L pin maps and sheet 05 on an exported KiCad netlist."""
import argparse
import csv
from pathlib import Path
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--netlist', required=True)
xml = ET.parse(parser.parse_args().netlist)
nets = {n.get('name'):{x.get('ref')+'.'+x.get('pin') for x in n}
        for n in xml.findall('./nets/net')}
pins = {pin:name for name,members in nets.items() for pin in members}
values = {c.get('ref'):c.findtext('value') for c in xml.findall('./components/comp')}

def pinmap(file):
    with (root/'hardware/pinout'/file).open() as stream:
        return {r['package_ball']:r['official_pin_name'] for r in csv.DictReader(stream)}

def bank(part):
    return {k:v for k,v in pinmap(part+'_clg400.csv').items() if v.startswith('PS_DDR_')}

ps = bank('xc7z020')
assert ps and ps == bank('xc7z010')
for n in xml.findall('./nets/net'):
    for node in n:
        if node.get('ref') == 'U1' and node.get('pin') in ps:
            assert node.get('pinfunction') == ps[node.get('pin')], node.attrib

# Micron 4Gb DDR3L Rev M, Fig 7, top view, columns 1,2,3,7,8,9.
matrix = """VDDQ DQ13 DQ15 DQ12 VDDQ VSS
VSSQ VDD VSS UDQS# DQ14 VSSQ
VDDQ DQ11 DQ9 UDQS DQ10 VDDQ
VSSQ VDDQ UDM DQ8 VSSQ VDD
VSS VSSQ DQ0 LDM VSSQ VDDQ
VDDQ DQ2 LDQS DQ1 DQ3 VSSQ
VSSQ DQ6 LDQS# VDD VSS VSSQ
VREFDQ VDDQ DQ4 DQ7 DQ5 VDDQ
NC VSS RAS# CK VSS NC
ODT VDD CAS# CK# VDD CKE
NC CS# WE# A10/AP ZQ NC
VSS BA0 BA2 NC VREFCA VSS
VDD A3 A0 A12/BC# BA1 VDD
VSS A5 A2 A1 A4 VSS
VDD A7 A9 A11 A6 VDD
VSS RESET# A13 A14 A8 VSS"""
balls = {r+c:name for r,line in zip('ABCDEFGHJKLMNPRT',matrix.splitlines(),strict=True)
         for c,name in zip('123789',line.split(),strict=True)}
assert balls == pinmap('mt41k256m16tw.csv')
for i, u in enumerate(('U2','U3')):
    assert values[u] == 'MT41K256M16TW-107:P'
    for ball, name in balls.items():
        pin = u+'.'+ball
        if name == 'NC':
            assert pin not in pins or pins[pin].startswith('unconnected-'), pin
        elif name.startswith(('VDD','VSS','VREF')):
            assert pins[pin] == {'VDD':'+1V35_DDR','VSS':'GND','VRE':'DDR_VREF'}[name[:3]], pin
        elif name.startswith('DQ'):
            assert pins[pin] == f'DDR_DQ[{16*i+int(name[2:])}]', pin
        elif name.startswith(('LD','UD')):
            signal = {'DM':'DM','DQS':'DQS_P','DQS#':'DQS_N'}[name[1:]]
            assert pins[pin] == f'DDR_{signal}[{2*i+int(name[0]=="U")}]', pin
        elif name == 'ZQ':
            assert nets[u+'_ZQ'] == {pin,f'R{i+1}.1'}
        else:
            signal = name.split('/')[0]
            for prefix in ('BA','A'):
                if signal.startswith(prefix):
                    signal = prefix+'['+signal[len(prefix):]+']'
            signal = {'CK':'CK_P','CK#':'CK_N'}.get(signal,signal.replace('#','_B'))
            assert pins[pin] == 'DDR_'+signal, pin

def passive(ref,value,a,b):
    assert (values[ref],pins[ref+'.1'],pins[ref+'.2']) == (value,a,b), ref

signals = [f'A[{i}]' for i in range(15)]+[f'BA[{i}]' for i in range(3)]
signals += ['RAS_B','CAS_B','WE_B','CS_B','CKE','ODT']
for i, signal in enumerate(signals):
    n = 'DDR_'+signal
    passive(f'R{500+i}','40.2R 1%',n,'DDR_VTT')
    assert len(nets[n]) == 4 and any(x.startswith('U1.') for x in nets[n]), n
assert nets['DDR_VTT'] == {'U33.3','U33.5','C674.1','C675.1','C676.1'} | {
    f'R{i}.2' for i in range(500,524)}
passive('R524','80.6R 1%','DDR_CK_P','DDR_CK_N')
passive('R525','4.7k 1%','DDR_RESET_B','GND')
for i in (1,2):
    passive(f'R{i}','240R 1%',f'U{i+1}_ZQ','GND')
passive('R3','80.6R 1%','DDR_VRP','GND')
passive('R4','80.6R 1%','+1V35_DDR','DDR_VRN')
for i in range(20):
    passive(f'C{800+i}',(['4.7uF']*2+['470nF']*2+['100nF']*6)[i%10],'+1V35_DDR','GND')
print(f'PASS: {len(ps)} shared CLG400 PS_DDR balls, 2 x 96 DRAM balls, CA, CK, RESET, DCI, ZQ and bypass.')
