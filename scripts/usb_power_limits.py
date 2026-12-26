#!/usr/bin/env python3
"""Расчёт регуляторов, PG и делителя обнаружения VBUS по данным BOM."""
import csv
import sys
from pathlib import Path
from standby_limits import divider, corners


def main():
    bom = Path(__file__).resolve().parents[1]/'hardware/bom'
    with (bom/'power-sheet.csv').open() as f:
        parts = {r['reference']:r['value'] for r in csv.DictReader(f)}
    with (bom/'usb-sheet.csv').open() as f:
        usb = {r['reference']:r['value'] for r in csv.DictReader(f)}
    writer = csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow('ref quantity unit min typ max'.split())

    def row(ref, quantity, unit, lo, typ, hi):
        writer.writerow([ref,quantity,unit,*[round(x,6) for x in (lo,typ,hi)]])

    # TPS62130A, таблица 7.5 и формула 10. Диапазон по току SS при номинальной ёмкости.
    for ref,rt,rb,cap,low,high in [('U34','R434','R435','C681',1.08,1.32),
                                   ('U35','R437','R438','C686',3.0,3.6)]:
        assert parts[ref]=='TPS62130ARGTR' and parts[cap]=='3.3n'
        top,bottom = divider(parts[rt]),divider(parts[rb])
        lo,v,hi = corners(top,bottom,.8,.7856,.8144,100)
        assert low < lo and hi < high
        row(ref,'VOUT_PWM','V',lo,v,hi)
        row(ref,'VOUT_PSM_22uF_reference','V',*corners(top,bottom,.8,.7816,.8224,100))
        row(ref,'PG_rise_nominal_setpoint','V',v*.92,v*.95,v*.98)
        row(ref,'PG_fall_nominal_setpoint','V',v*.87,v*.90,v*.94)
        row(ref,'SS_nominal_cap','ms',*(float(parts[cap][:-1])*1.25/i for i in [2.7,2.5,2.3]))
    assert parts['R436']==parts['R441']=='10k'
    assert usb['R107']=='43k 1%' and usb['R108']=='49.9k 1%'
    assert usb['R109']=='10k' and usb['C301'].startswith('10uF ')
    # Статическое напряжение без нагрузки для 5,0 В. Поведение до старта VDD33 не задано.
    top,bottom = [float(usb[key].split('k')[0]) for key in ['R107','R108']]
    row('U5.37','VBUS_DET_at_5V','V',
        *(5/(1+top*(1+d)/(bottom*(1-d))) for d in [.01,0,-.01]))


if __name__ == '__main__':
    main()
