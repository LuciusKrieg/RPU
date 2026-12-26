#!/usr/bin/env python3
"""Карта шести цепей U5 по проверенной плате. Входной файл hub.csv."""
import argparse
from pathlib import Path
from zynq_power_map import render

P = '/10_USB/HUB_'
NETS = {
    P+'VBUS_DET': ('U54.1 → U5.37', 'R107 и R108 делят защищённые 5 В. U54 контролирует +3V3_USB (3,35 В) и удерживает вход в нуле на старте. Номинальная задержка 20 мс.'),
    P+'RESET_N': ('R109 и C301 → U5.42', '10 кОм и 10 мкФ. Проверить время запуска генератора и разряд C301 при повторном включении.'),
    P+'RBIAS': ('U5.56 → R101', 'Резистор 12 кОм ±1 % на землю. Короткий участок без переходов.'),
    P+'REF_25M': ('Y1.3 → U5.54', 'Тактовый вход 25 МГц, 3,3 В. XTALO оставлен свободным. Проверить джиттер на входе.'),
    P+'CFG_NON_REM': ('R105 → U5.41', '10 кОм к питанию 3,35 В. Порты 1–3 встроенные. Порт 4 отключён отдельно.'),
    P+'CFG_BC_EN': ('R106 → U5.40', '200 кОм к земле. Зарядка от нисходящих портов отключена.'),
}
DEVICES = 'U5 R101 R105 R106 R107 R108 R109 C301 Y1 C333 U54 C336'.split()
VIEWS = {n: '164.5 88.5 17 20.5' for n in NETS}
for key in ('RBIAS', 'REF_25M'):
    VIEWS[P+key] = '165 88 17 15'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    folder = parser.parse_args().folder
    render(folder, NETS, 'hub.csv', 'hub.html', 'Управление USB5744', DEVICES, VIEWS, detail=True)
