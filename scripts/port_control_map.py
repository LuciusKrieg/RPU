#!/usr/bin/env python3
"""Автономная карта управления встроенными USB-устройствами по проверенным цепям."""
import argparse
from pathlib import Path
from zynq_power_map import render

P = '/10_USB/'
devices = 'U4 U5 U6 U8 R111 R114 R200 R201 R204 C425 U55 U56 U57 U58'.split()
devices += [f'R{n}' for n in range(116, 125)] + [f'C{n}' for n in range(337, 344)]
nets, views = {}, {}
for i, (part, view, close) in enumerate([
    ('FT601Q', '152 82 25 24', '153 84.4 10 7'),
    ('USB3320', '151 96 24 46', '152 134 14 8'),
    ('FT2232HL', '135 81 40 26', '137 84.6 10 7'),
]):
    u = f'U{55+i}'
    ctl, en, lim = P+f'HUB_PORT{i+1}_CTL', P+f'P{i+1}_EN', P+f'P{i+1}_ILIM'
    nets[ctl] = (f'P{i+1} · {part} · U5.{36-i} ↔ {u}.4',
                 f'Хаб включает порт внутренней подтяжкой. При перегрузке {u} тянет общую линию вниз.')
    views[ctl] = view
    nets[en] = (f'P{i+1} · вход {u}.3', f'R{117+3*i} и C{338+2*i} замедляют изменение EN. Проверить запуск на КЗ.')
    nets[lim] = (f'P{i+1} · {u}.5', f'R{118+3*i} на 49,9 кОм задаёт типовой порог 520 мА.')
    views[en] = views[lim] = close
for suffix, title, caption, view in [
    ('10A_FIFO/FT_VBUS', 'P1 · U8.37', 'R200 и R201 задают уровень от выхода U55.', '150 88 7 6'),
    ('10A_FIFO/FIFO_RESET_N', 'P1 · U58 → U8.15', 'Сброс от супервизора и RC-цепь R204, C425.', '142 92 13 13'),
    ('PHY_VBUS_SENSE', 'P2 · U6.22', 'С выхода U56 через R111.', '155 128 7 7'),
    ('FTDI_RESET_N', 'P3 · U4.14', 'R114 подключён к выходу U57.', '112 87 7 6'),
]:
    nets[P+suffix] = title, caption
    views[P+suffix] = view

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    render(parser.parse_args().folder, nets, 'ports.csv', 'ports.html',
           'Управление питанием портов USB5744', devices, views, detail=True)
