#!/usr/bin/env python3
"""Интерактивная карта питания USB на основе заполненной платы и проверки usb.csv."""
import argparse
from pathlib import Path
from zynq_power_map import P, render

HUB = '+1V2_USB_HUB'
USB = '+3V3_USB'
VIN = '+5V_USB_PROTECTED'
NETS = {
    HUB: ('U34 · L30 → U5', 'Восемь выводов VDD12 у USB5744. Линия U34.14 возвращается от выходных конденсаторов.'),
    USB: ('U35 · L31', 'Уставка 3,35 В. Питание U5, U9, Y1 и Y2, входы U55 и U57. U5.24 и U5.25 отключают порт 4.'),
    VIN: ('U24 · L21', 'К U34 и U35 вдоль правой кромки, к U37 и U56 через южную часть платы. Проверить момент появления VBUS_DET.'),
    '+3V3_P1': ('U55 → FT601Q', 'VCC33, VDDA, вход VBUS через R200 и контроль SENSE супервизора U58. VCCIO остаётся на 1,8 В.'),
    '+5V_P2': ('U56 → USB3320', 'VBAT напрямую и контроль VBUS через R111. Цифровые шины ULPI питаются независимо.'),
    '+3V3_P3': ('U57 → FT2232HL', 'Питание U4, Y3 и USB-стороны преобразователей U51 и U52.'),
    P+'PG_IO': ('U29–U32 → U33, U34, U37', 'Первая ступень USB запускается после готовности питания банков и DDR.'),
    P+'PG_HUB': ('U34.4 → U35.13', 'R436, 10 кОм к выходу U24. Разрешение U35 на 3,35 В после готовности 1,2 В.'),
    P+'PG_SYS': ('U33.9 и U35.4 → U36.3', 'Общий сигнал готовности VTT и USB. R441, 10 кОм к +3V3_CONFIG. У U36 есть независимый контроль PS_MON.'),
}
VIEWS = {HUB:'161 80 22 26', USB:'98 79 105 56', VIN:'111 79 93 76',
         '+3V3_P1':'142 83 21 21', '+5V_P2':'151 127 15 15', '+3V3_P3':'98 79 50 26',
         P+'PG_HUB':'171 81 29 12', P+'PG_SYS':'123 81 76 54'}
for u,l,x in ((34,30,162),(35,31,181)):
    sw,fb,ss = f'Net-(L{l}-Pad1)', P+f'U{u}_FB', P+f'U{u}_SS'
    NETS[sw] = (f'U{u} · SW → L{l}', 'Три вывода SW на нижней стороне. Переходных отверстий в цепи нет.')
    NETS[fb] = (f'U{u}.5 · FB', 'Обратная связь от резистивного делителя на нижней стороне.')
    NETS[ss] = (f'U{u}.9 · SS/TR', 'Конденсатор 3,3 нФ задаёт расчётное время плавного пуска около 1,65 мс.')
    for net in [sw,fb,ss]:
        VIEWS[net] = f'{x} 80 21 11'

DEVICES = 'U1 U2 U3 U4 U5 U6 U7 U8 U9 U10 U24 U29 U30 U31 U32 U33 U34 U35 U36 U37 U51 U52 U54 U55 U56 U57 U58 L21 L30 L31 Y1 Y2 Y3'.split()
if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    render(parser.parse_args().folder, NETS, 'usb.csv', 'usb.html', 'Питание USB и готовность системы', DEVICES, VIEWS)
