#!/usr/bin/env python3
"""Расчёт пусковых токов и суммарной номинальной ёмкости по XML KiCad и BOM."""
import argparse
import csv
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Напряжение, регулятор, ёмкость SS в нФ, вывод SS, узлы за ферритами.
RAILS = {
    '+1V0_PS': (1,25,3.3,9,()),
    '+1V0_PL': (1,26,47,14,()),
    '+1V8_AUX': (1.8,28,3.3,9,('+1V8_PLL_FILTERED','+1V8_XADC')),
    '+3V3_MIO': (3.3,29,3.3,9,()),
    '+3V3_CONFIG': (3.3,30,3.3,9,()),
    '+1V8_PL_IO': (1.8,31,3.3,9,()),
    '+1V35_DDR': (1.35,32,3.3,9,()),
}


def microfarads(value):
    m = re.fullmatch(r'([0-9.]+)([unp])F?', value.split()[0])
    if not m:
        raise ValueError(value)
    return float(m[1]) * {'u':1,'n':1e-3,'p':1e-6}[m[2]]


def run(xml):
    tree = ET.parse(xml)
    comps = {c.get('ref'):c for c in tree.findall('./components/comp')}
    pins = {(p.get('ref'),p.get('pin')):n.get('name') for n in tree.findall('./nets/net') for p in n}
    with (ROOT/'hardware/bom/zynq04.csv').open() as stream:
        variants = {row['reference']:row for row in csv.DictReader(stream)}
    with (ROOT/'docs/validation/power/budget.csv').open() as stream:
        budget = {r['mode']:r for r in csv.DictReader(stream)}
    out = csv.writer(sys.stdout,lineterminator='\n')
    out.writerow(['device','rail','regulator','V','C_direct_uF','C_filtered_uF','SS_ms_typ',
                  'Icharge_mA_est','startup_mA_assumed','sum_start_mA_est','peak_mA_assumed'])
    for variant in ('XC7Z020','XC7Z010'):
        capacitance = {}
        for ref,c in comps.items():
            if not re.fullmatch(r'C\d+',ref):
                continue
            if ref in variants:
                if variants[ref][variant] == 'DNP':
                    continue
            elif c.find('./property[@name="dnp"]') is not None:
                continue
            nets = {pins.get((ref,p)) for p in ('1','2')}
            if len(nets) != 2 or 'GND' not in nets:
                continue
            other, = nets - {'GND'}
            if other in RAILS or other in ('+1V8_XADC','+1V8_PLL_FILTERED') or (other or '').endswith('_SS'):
                capacitance[other] = capacitance.get(other,0) + microfarads(c.findtext('value'))
        for rail,(voltage,reg,css,pin,filtered) in RAILS.items():
            name = 'U'+str(reg)
            # TI TPS568215 уравнение 3 и TPS62130A уравнение 10, нФ / мкА → мс.
            ss_net = pins[name,str(pin)]
            if abs(1000*capacitance[ss_net]-css)>1e-6:
                raise ValueError(ss_net)
            t = css * (.6/6 if reg == 26 else 1.25/2.5)
            direct = capacitance[rail]
            extra = sum(capacitance[n] for n in filtered)
            charge = (direct+extra)*voltage/t
            load = float(budget['startup'][name+'_A'])*1000
            peak = max(float(row[name+'_A']) for row in budget.values())*1000
            out.writerow([variant,rail,name,voltage,*[round(x,3) for x in
                          (direct,extra,t,charge,load,charge+load,peak)]])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--netlist',required=True,type=Path)
    run(parser.parse_args().netlist)
