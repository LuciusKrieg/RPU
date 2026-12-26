#!/usr/bin/env python3
"""Расчётная проверка питания портов USB5744. Исходный бюджет хранится без изменений."""
import argparse
import csv
import math
from pathlib import Path
from standby_limits import corners, divider

ROOT = Path(__file__).resolve().parents[1]
# Расчётный резерв по 1 мА на ветвь с ключом и 1 мА на супервизор с подтяжкой.
EXTRA = .001
R_ON = .135  # TPS2553DBVR-1, SLVS841G, табл. 6.5


def read_bom():
    parts = {}
    for file in ('usb-sheet.csv', 'power-sheet.csv'):
        with (ROOT / 'hardware/bom' / file).open() as f:
            parts.update({r['reference']: r['value'] for r in csv.DictReader(f)})
    assert parts['U58'] == 'TPS3808G33DBVR' and parts['C343'] == '100nF 10V X7R'
    assert parts['R200'] == '100R 1%' and parts['R201'] == '10k'
    for i in range(3):
        assert parts[f'U{55+i}'] == 'TPS2553DBVR-1'
        assert parts[f'R{116+3*i}'] == parts[f'R{117+3*i}'] == '270k 1%'
        assert parts[f'R{118+3*i}'] == '49.9k 0.1%'
        assert parts[f'C{337+2*i}'] == '1uF 10V X7R'
        assert parts[f'C{338+2*i}'] == '100nF 10V X7R'
    return divider(parts['R437']), divider(parts['R438'])


def budget():
    rt, rb = read_bom()
    v = .8*(1+rt/rb)
    with (ROOT / 'docs/validation/power/budget.csv').open() as f:
        for old in csv.DictReader(f):
            row = {k: float(a) for k, a in old.items() if k != 'mode'}
            # Сохраняем модель КПД и токов power_budget_pd.py. Изменяем только добавленные нагрузки.
            d23 = 1.8*EXTRA/(5*.87)
            d24 = (v*(row['U35_A']+2*EXTRA)-3.3*row['U35_A'])/(5*.87)+EXTRA
            row['U31_A'] += EXTRA
            row['U35_A'] += 2*EXTRA
            row['U23_A'] += d23
            row['U24_A'] += d24
            row['input_W'] += (d23+d24)*5/.90
            row['input_15V_A'] = row['input_W']/15
            row['margin_30W'] = 30-row['input_W']
            row['margin_13.36V_2A_W'] = 26.72-row['input_W']
            yield dict(mode=old['mode'], **row)


def main(out):
    rt, rb = read_bom()
    scenarios = list(budget())
    with (out / 'budget.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=scenarios[0], lineterminator='\n')
        writer.writeheader()
        for row in scenarios:
            writer.writerow({k: round(v, 6) if k != 'mode' else v for k, v in row.items()})
    with (out / 'port-dc.csv').open() as f:
        dc = {(r['source'], r['load']): r for r in csv.DictReader(f) if float(r['pitch_mm']) == .10}
    rows = []

    def result(ref, key, value, unit='V'):
        rows.append((ref, key, round(value, 6), unit))

    # Параметры подтяжки U5 и ёмкости номинальные. Токи утечки моделей не включают U5.
    r, pu, c = 270e3, 50e3, 100e-9
    result('EN', 'off_PRThiz_leakage_estimate', r*1.01*(1e-6+2*.5e-6))
    result('EN', 'off_PRT_0.4V', .4+r*1.01*.5e-6)
    result('PRT', 'initial_3V_50k_estimate', (3/pu-1e-6)/(1/pu+2/(r*.99)))
    high = 3.35*r/(pu+r)
    result('PRT', 'high_nominal', high)
    result('EN', 'rise_to_1.1V', -(r+r*pu/(r+pu))*c*math.log(1-1.1/high)*1e3, 'ms')
    result('EN', 'fall_to_1.1V_ideal_sink', r*c*math.log(high/1.1)*1e3, 'ms')
    result('EN', 'fall_to_0.66V_at_0.4V', r*c*math.log((high-.4)/(.66-.4))*1e3, 'ms')
    # КЗ уже в момент включения. Модель без гистерезиса EN с самым ранним FAULT.
    v3 = high-(high-1.1)*math.exp(-.003/((r+r*pu/(r+pu))*c))
    result('EN', 'fault_at_start_hold_estimate', r*c*math.log(v3/1.1)*1e3, 'ms')
    # Временной интервал между началами импульсов при мгновенном повторном EN.
    # Возможны иные задержки при гистерезисе, фильтрации и ненулевой утечке.
    t_low = r*c*math.log(v3/1.1)
    result('EN', 'second_pulse_ideal_3ms_OC', 1e3*t_low+3, 'ms')
    result('EN', 'second_pulse_plus_3ms_ton_11ms_OC', 1e3*t_low+3+11, 'ms')
    result('U8.37', 'nominal_no_input_current', 3.35*10000/10100)
    trip = 3.07*1.015*1.025
    result('U58', 'max_release', trip)
    losses = {}
    for sw, src, loads in [('U55', 'L31', ['U8']), ('U56', 'L21', ['U6']),
                           ('U57', 'L31', ['U4', 'U51', 'U52', 'Y3'])]:
        feed = dc[src, sw]
        current = float(feed['load_A'])
        drop = float(feed['drop_max_mV'])+max(float(dc[sw, r]['drop_max_mV']) for r in loads)
        losses[sw] = current*R_ON + drop/1e3
        result(sw, 'peak_plane_drop', drop, 'mV')
        result(sw, 'peak_switch_drop_upper', current*R_ON*1000, 'mV')
        result(sw, 'peak_switch_power_upper', current**2*R_ON*1000, 'mW')
    for mode, fb, ceiling in [('PWM', .7856, .8144), ('PSM_22uF_reference', .7816, .8224)]:
        lo, nominal, hi = corners(rt, rb, .8, fb, ceiling, 100)
        assert abs(nominal-3.35) < 1e-6 and hi < 3.6
        assert lo-losses['U57'] > 3 and lo-losses['U55'] > trip
        result('U35', mode+'_high', hi)
        result('U58', mode+'_margin', 1000*(lo-losses['U55']-trip), 'mV')
        result('U58', mode+'_old_100k_margin',
               1000*(corners(100e3, rb, .8, fb, ceiling, 100)[0]-losses['U55']-trip), 'mV')
    with (out / 'port-limits.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['ref', 'quantity', 'value', 'unit'])
        writer.writerows(rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path, help='Каталог с результатом usb_plane_dc.py в port-dc.csv')
    main(parser.parse_args().folder)
