#!/usr/bin/env python3
"""Приближённый расчёт листа 07. Вывод CSV в stdout, все импедансы в омах."""
import csv
import sys
from math import log, log10, pi, sqrt

# UG-673, с. 64, рис. 38 и 39. МГц, Re Z и |Z| по кривым RXA.
# Точность ограничена графиком. В первых двух точках X неразличим.
RXA = [
    (70, 222.6, 222.6), (100, 222.6, 222.6), (200, 216.0, 216.6),
    (320, 200.5, 206.2), (500, 164.7, 186.4), (700, 132.2, 163.9),
    (900, 106.4, 146.1), (1000, 95.8, 137.6), (1200, 79.1, 121.3),
    (1500, 60.9, 99.5), (1700, 50.9, 87.5), (1800, 46.9, 82.2),
    (2000, 41.0, 74.2),
]


def parallel(*args):
    return 1 / sum(1 / z for z in args)


def choke(f):
    """Coilcraft, Document 267, 0402DF-221. Частота в Гц, без постоянного тока."""
    if not 1e6 <= f <= 3e9:
        raise ValueError(f)
    jw = 2j * pi * f
    lv = (0.265 - 0.00914 * log(3.55e-6 * f)) * 1e-6
    return 0.240 + parallel(0.075 * sqrt(f), 846 + 1 / (jw * 0.041e-12),
                            1.93e-4 * sqrt(f) + jw * lv)


def return_loss(z, reference):
    return -20 * log10(abs((z - reference) / (z + reference)))


def estimate(mhz, r, mag):
    f = mhz * 1e6
    jw = 2j * pi * f
    rx = complex(r, -sqrt(mag**2 - r**2))
    zl = choke(f)

    def cap(pf, esl=0.25):
        # ESL в нГн, условное значение для чувствительности, ESR принят нулевым.
        return 1 / (jw * pf * 1e-12) + jw * esl * 1e-9

    def tuned(esl):
        return rx + 2 * (cap(330, esl) + jw * 2.2e-9)

    # Идеальный симметричный дифференциальный режим. Питание замкнуто на землю по ВЧ.
    tx = parallel(50 + 2 * cap(330), 2 * zl)
    return [mhz, r, mag, rx.imag, abs(cap(18, 0)), abs(cap(330, 0)),
            return_loss(rx + 2 * cap(18), 50), return_loss(rx + 2 * cap(330), 50),
            return_loss(rx + 2 * cap(330), 100), return_loss(tuned(0.25), 100),
            return_loss(tuned(0.1), 100), return_loss(tuned(0.5), 100),
            abs(zl), tx.real, tx.imag]


if __name__ == '__main__':
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['MHz', 'rx_r', 'rx_abs_z', 'rx_x_est', 'abs_xc18', 'abs_xc330',
                     'rx_rl_db_1x_18p', 'rx_rl_db_1x_330p', 'rx_rl_db_2x_330p',
                     'rx_rl_db_07', 'rx_rl_db_esl_0p1n', 'rx_rl_db_esl_0p5n',
                     'abs_choke_z', 'tx_load_r', 'tx_load_x'])
    for row in RXA:
        writer.writerow([round(x, 2) for x in estimate(*row)])
