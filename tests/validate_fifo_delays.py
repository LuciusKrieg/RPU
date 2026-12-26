#!/usr/bin/env python3
"""Приёмка расчётных задержек меди после fifo_model.py и fifo_dfm.py."""
import csv
import sys
from pathlib import Path

from validate_common_io import check
from validate_fifo import BUS, DATA, table

CLK = 'FIFO_CLK'
# Внутренняя цель этой итерации. Не является пределом производителя.
TARGET_PS, BAND_PS, SPREAD_PS = 245, 3, 150


def rows(folder, name):
    with (folder / f'fifo-{name}.csv').open() as stream:
        return list(csv.reader(stream))[1:]


def delays(folder):
    records = rows(folder, 'delay')
    result = {n: (float(xy), float(ps)) for n, xy, z, ps, dt in records}
    check(result.keys() == BUS and len(records) == len(BUS), 'Состав FIFO')
    return result


def compare_dfm(out):
    # При разбиении отрезка число строк меняется. Сравниваем худшую точку каждой пары.
    for name, end, limit in [('spacing', 4, .127), ('drill-review', 6, .254),
                             ('plane-drills', 5, .254)]:
        def minima(folder):
            gaps = {}
            for row in rows(folder, name):
                key = tuple(row[1:end])
                if name == 'spacing':
                    key = (key[0], *sorted(key[1:]))
                gap = float(row[0])
                if gap < limit:
                    gaps[key] = min(gaps.get(key, limit), gap)
            return gaps
        old, now = minima(DATA), minima(out)
        for key, gap in now.items():
            check(gap + 1e-6 >= old.get(key, limit), f'{name} — уменьшение зазора {key} до {gap}')
        print(f'PASS — {name}, группы пар ниже {limit} мм — {len(old)} → {len(now)}, '
              'без новых групп и уменьшения минимальных зазоров в них.')


def audit(out):
    old, now = delays(DATA), delays(out)
    check(old[CLK] == now[CLK], 'Изменилась модель CLK')
    xclk, tclk = now[CLK]
    data = {n for n in BUS if n.startswith(('FIFO_DATA_', 'FIFO_BE_'))}
    group = BUS - {CLK}
    check(len(data) == 36 and len(group) == 41, 'Состав линий обмена')
    check(all(now[n][0] > xclk and now[n][1] > tclk for n in group), 'Требуется опережение CLK')
    # Вариация времени пути ±5 % независимо в разные стороны. Только тест чувствительности.
    check(all(.95*now[n][1] > 1.05*tclk for n in group), 'Опережение CLK при вариации ±5 %')

    def spread(values, nets):
        times = [values[n][1] for n in nets]
        return max(times) - min(times)

    for label, nets in [('DATA/BE', data), ('Управление и статусы', group-data), ('Все без CLK', group)]:
        before, after = spread(old, nets), spread(now, nets)
        check(after < before and after <= SPREAD_PS, 'Разброс ' + label)
        print(f'PASS — {label}, разброс {before:.3f} → {after:.3f} пс.')
    tuned = [n for n in group if old[n][1] < TARGET_PS - BAND_PS]
    check(all(abs(now[n][1]-TARGET_PS) <= BAND_PS for n in tuned), 'Вне окна коротких линий')
    check(all(now[n][1] <= old[n][1] for n in group if old[n][1] > TARGET_PS+BAND_PS),
          'Увеличение задержки длинных линий')
    print(f'PASS — {len(tuned)} коротких линий в окне {TARGET_PS} ± {BAND_PS} пс. '
          f'Опережение CLK от {min(now[n][1] for n in group)-tclk:.3f} пс.')
    stacks = rows(out, 'stacks')
    check([s[0] for s in stacks] == ['1', '2', '3'], 'Стек PCBWay')
    check(all(float(s[8]) > 0 and float(s[10]) <= SPREAD_PS for s in stacks),
          'Порядок прихода или разброс на одном из стеков')
    print(f'PASS — три стека PCBWay, минимальное опережение CLK {min(float(s[8]) for s in stacks):.3f} пс.')
    print('OPEN — импеданс, взаимное влияние, переходы и временные ограничения PL требуют проверки.')
    report = []
    for n, (xy, t) in now.items():
        # У U8 источник CLK при обмене в обоих направлениях.
        # FT_001118 табл. 4.2, только DATA. Чтение относительно того же фронта у PL.
        # Запись относительно пришедшего в PL CLK, без фазового сдвига, период 15 нс.
        rx, tx = t-tclk, t+tclk
        windows = [3000-rx, 3500+rx, 4800-tx, 15000-1000-tx] if n.startswith('FIFO_DATA_') else ['']*4
        row = [*old[n], xy, t, t-old[n][1], rx, tx if n in data or n in
               ('FIFO_WR_N', 'FIFO_RD_N', 'FIFO_OE_N') else '', *windows]
        report.append([n, *(round(x, 6) if isinstance(x, float) else x for x in row)])
    table(out/'fifo-comparison.csv', 'net old_mm old_ps new_mm new_ps change_ps delta_clk_ps '
          'clk_plus_tx_ps rx_before_ps rx_after_ps tx_earliest_change_ps tx_latest_valid_ps', report)
    compare_dfm(out)


if __name__ == '__main__':
    audit(Path(sys.argv[1]))
