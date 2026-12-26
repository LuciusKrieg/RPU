#!/usr/bin/env python3
"""Расчёт U5/U54 по BOM. Интервалы для проверки на стенде, без модели пуска PD."""
import csv
import itertools
import math
import sys
from pathlib import Path

from standby_limits import corners, divider


def main():
    bom = Path(__file__).resolve().parents[1] / 'hardware/bom'
    parts = {}
    for file in ['usb-sheet.csv', 'power-sheet.csv']:
        with (bom / file).open() as f:
            parts.update({r['reference']: r['value'] for r in csv.DictReader(f)})
    assert parts['U54'] == 'TPS3808G33DBVR' and parts['C336'] == '100nF 10V X7R'
    assert parts['R107'] == '43k 1%' and parts['R108'] == '49.9k 1%'
    assert parts['R109'] == '10k' and parts['C301'] == '10uF 10V X7R'
    top, bottom = [float(parts[r].split('k')[0]) * 1000 for r in ['R107', 'R108']]
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow(['ref', 'quantity', 'value', 'unit'])

    def row(ref, quantity, value, unit='V'):
        out.writerow([ref, quantity, round(value, 6), unit])

    # Допущение для проверки чувствительности. Ток U5 сюда не включён.
    values = []
    margins = []
    for vin, a, b, leakage in itertools.product((4.75, 5.25), (.99, 1.01), (.99, 1.01), (-3e-7, 3e-7)):
        rt, rb = top*a, bottom*b
        rth = rt*rb/(rt+rb)
        v = vin*rb/(rt+rb) - leakage*rth
        values.append(v)
        margins.append(min(v-1.9, 3.6-v)/rth)
    row('U5.37', 'nominal_5V', 5*bottom/(top+bottom))
    row('U5.37', 'min_5V_plus_minus_5pct', min(values))
    row('U5.37', 'max_5V_plus_minus_5pct', max(values))
    row('U5.37', 'extra_DC_leakage_budget', min(margins)*1e6, 'uA')
    row('U54.1', 'max_divider_sink', 5.25/(top*.99)*1e6, 'uA')
    assert min(values) > 1.9 and max(values) < 3.6
    # TI SBVS050N, табл. 4-1, §6.5–6.6. Полный температурный диапазон.
    low, high = 3.07*.985, 3.07*1.015
    rise = high*1.025
    row('U54.5', 'fall_min', low)
    row('U54.5', 'fall_max', high)
    row('U54.5', 'rise_max', rise)
    rt, rb = divider(parts['R437']), divider(parts['R438'])
    for mode, fb in [('PWM', .7856), ('PSM_22uF_reference', .7816)]:
        vmin = corners(rt, rb, .8, fb, .8224, 100)[0]
        row('U35', mode+'_margin_to_rise', (vmin-rise)*1000, 'mV')
    # Идеальный скачок питания, C301 изначально разряжен. 1% для R109 — сценарий.
    nominal = .8*(1+rt/rb)
    for level in (.9, 1.9):
        row('U5.42', f'nominal_to_{level}V', -100*math.log1p(-level/nominal), 'ms')
    # До 5 мс на фронт VDD33, затем до 5 мс до устойчивого такта Y1.
    row('C301', 'min_effective_for_10ms_below_0.9V',
        -.010/(9900*math.log1p(-.9/3.6))*1e6, 'uF')


if __name__ == '__main__':
    main()
