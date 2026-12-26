#!/usr/bin/env python3
"""Интервальная оценка порогов U21 и U36 по BOM. Вывод CSV в stdout."""
import csv
import itertools
from pathlib import Path
import sys


def divider(value):
    resistance, tol = value.split()
    assert resistance.endswith('k') and tol == '0.1%', value
    return float(resistance[:-1])*1e3


def corners(top, bottom, threshold, low, high, current_na):
    # Входной ток меняет порог на Iin * Rверх. Знак рассматривается в обе стороны.
    values = [v*(1+a*top/(b*bottom)) + i*1e-9*a*top
              for a,b,v,i in itertools.product((.999,1.001), (.999,1.001), (low,high),
                                               (-current_na, current_na))]
    return min(values), threshold*(1+top/bottom), max(values)


def main():
    root = Path(__file__).resolve().parents[1]
    with (root/'hardware/bom/power-sheet.csv').open() as f:
        parts = {r['reference']:r['value'] for r in csv.DictReader(f)}
    assert parts['U21'] == 'TPS3700DDCR' and parts['U36'] == 'TPS3808G01DBVR'
    assert parts['R452'] == '100k' and parts['R442'] == parts['R443'] == '10k'
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow('input edge top bottom min_V typ_V max_V'.split())
    results = {}
    # TI TPS3700 §6.5. Токи указаны для тестовых точек из таблицы.
    for signal, i, current in [('UV_MON',401,25), ('OV_MON',403,15), ('PS_MON',439,25)]:
        upper, lower = f'R{i}', f'R{i+1}'
        top, bottom = divider(parts[upper]), divider(parts[lower])
        if signal == 'PS_MON':
            # TPS3808G01. Точность −2…+2 %, гистерезис 1,5 % тип., максимум 3 %.
            # При неизвестном минимуме гистерезиса принимается ноль.
            thresholds = {'fall': (.405,.405*.98,.405*1.02),
                          'rise': (.405*1.015,.405*.98,.405*1.02*1.03)}
        else:
            thresholds = {'fall': (.3945,.387,.400), 'rise': (.400,.396,.404)}
        for edge, limits in thresholds.items():
            row = corners(top,bottom,*limits,current)
            results[signal,edge] = row
            writer.writerow([signal,edge,upper,lower,*[f'{v:.6f}' for v in row]])
    assert results['UV_MON','rise'][2] < 15 < results['OV_MON','rise'][0]
    assert 5 < results['UV_MON','fall'][0]
    assert results['PS_MON','rise'][2] < 1.0

    # Оценка замены одного R439 при сохранении R440. Условия сравниваются
    # в точке отбора SENSE, пока без пульсаций и потерь до U1.
    rb = divider(parts['R440'])
    vlo, vhi = .405*.98, .405*1.02*1.03
    lower = (.95-vlo) / (.999*(vlo/(rb*1.001)-25e-9))
    upper = (1-vhi) / (1.001*(vhi/(rb*.999)+25e-9))
    print(f'R439 для порога спада ≥ 0,95 В требуется ≥ {lower/1000:.5f} кОм.', file=sys.stderr)
    print(f'R439 для отпускания при 1,00 В требуется ≤ {upper/1000:.5f} кОм.', file=sys.stderr)
    if lower > upper:
        print('OPEN — диапазоны не пересекаются. Замена одного R439 не даёт обеих гарантий.', file=sys.stderr)


if __name__ == '__main__':
    main()
