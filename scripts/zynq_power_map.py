#!/usr/bin/env python3
"""Карта силовых цепей из платы KiCad и zynq.csv. Открывается без сети и JavaScript."""
import argparse
import csv
from collections import defaultdict
from html import escape
from pathlib import Path

import pcbnew as k

from flyby_map import BOARD, COLORS, LAYERS, point

P = '/13_Power_Management/'
RAILS = {
    P+'SYS_5V': ('U23 · L20', 'Входы U25, U26 и U28–U32. Питание USB от отдельного выхода U24.'),
    '+1V0_PL': ('U26 · L23', 'Девять VCCINT и два VCCBRAM. Обратная связь через R412.'),
    '+1V0_PS': ('U25 · L22', 'Шесть VCCPINT. Дополнительный участок L4 соединён с L6 восемью переходами.'),
    '+1V8_AUX': ('U28 · L25', 'Шесть VCCAUX, пять VCCPAUX, входы FB1, FB2 и питание U6.'),
    '+1V8_PLL_FILTERED': ('FB1 · G8', 'Фильтр PLL процессорной части, C200 и C201.'),
    '+1V8_XADC': ('FB2 · J9', 'Аналоговое питание XADC, C203 и C204.'),
    '+3V3_MIO': ('U29 · L26', 'Банки 500 и 501. Подключение периферии не завершено.'),
    '+3V3_CONFIG': ('U30 · L27', 'Банк 0, конфигурация и ветвь U33. Отладочные цепи не завершены.'),
    '+1V8_PL_IO': ('U31 · L28', 'Банки 13, 34 и 35. Подключение периферии не завершено.'),
    '+1V35_DDR': ('U32 · L29', 'Банк 502, U2, U3 и ветвь U33.'),
    'PD_VSNK': ('Q2 · вход питания', 'После входных ключей. Дежурная ветвь подключена. Проверить отключение при потере контракта.'),
    '+5V_USB_PROTECTED': ('U24 · L21', 'Метки показывают выходной участок. Все потребители отмечены на карте питания USB.'),
    P+'PG_5': ('U23 и U24', 'Разрешение запуска U25 и U26.'),
    P+'PG_CORE': ('U25 и U26', 'Разрешение запуска U28.'),
    P+'PS_MON': ('R439 и R440', 'Измерение напряжения PS на U36.5. Сброс подключён к U1.C7 и U40.3.'),
}


def render(folder, rails=RAILS, table='zynq.csv', filename='power.html', heading='Питание Zynq',
           devices=None, views=None, detail=False):
    board = k.LoadBoard(str(BOARD))
    contacts, copper, layers = defaultdict(list), defaultdict(list), defaultdict(set)
    with (folder/table).open() as stream:
        for row in csv.DictReader(stream):
            contacts[row['net']].append(row)
    for z in board.Zones():
        net = z.GetNetname()
        if net not in rails:
            continue
        l = z.GetFirstLayer()
        name = LAYERS[board.GetLayerName(l)]
        layers[net].add(name)
        poly = z.GetFilledPolysList(l)
        assert poly.OutlineCount() == 1 and not poly.HoleCount(0)
        ring = poly.Outline(0)
        pts = ' '.join('%.5f,%.5f' % point(ring.CPoint(i)) for i in range(ring.PointCount()))
        copper[net].append(f'<polygon points="{pts}" fill-rule="evenodd" fill="{COLORS[name]}" opacity=".35">'
                           f'<title>{name} · {escape(z.GetZoneName())}</title></polygon>')
    for item in sorted(board.GetTracks(), key=lambda t: isinstance(t, k.PCB_VIA)):
        net = item.GetNetname()
        if net not in rails:
            continue
        x, y = point(item.GetStart())
        if isinstance(item, k.PCB_VIA):
            copper[net].append(f'<circle cx="{x}" cy="{y}" r=".17" fill="white" stroke="#1b364f" stroke-width=".08"/>')
        else:
            layer = LAYERS[item.GetLayerName()]
            layers[net].add(layer)
            u, v = point(item.GetEnd())
            copper[net].append(f'<path d="M{x} {y}L{u} {v}" stroke="{COLORS[layer]}" '
                               f'stroke-width="{item.GetWidth()/1e6}" stroke-linecap="round"><title>{layer}</title></path>')
    base = []
    for r in devices or ['U1','U2','U3','U43','U23','U24','U25','U26','U28','U29','U30','U31','U32','U33','U36']:
        fp = board.FindFootprintByReference(r)
        box = fp.GetBoundingBox(False, False)
        x, y = point(box.GetOrigin())
        w, h = point(box.GetSize())
        base.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx=".25" fill="#eff3f7" '
                    'stroke="#b5c5d5" stroke-width=".07"/>')
        if detail:
            for pad in fp.Pads():
                if not pad.GetNumber():
                    continue
                box = pad.GetBoundingBox()
                u, v = point(box.GetOrigin())
                dx, dy = point(box.GetSize())
                color = '#b7cde6' if fp.IsFlipped() else '#e4c8c9'
                base.append(f'<rect x="{u}" y="{v}" width="{dx}" height="{dy}" fill="{color}" rx=".04">'
                            f'<title>{r}.{pad.GetNumber()}</title></rect>')
            size = min(.53, w / (len(r)*.83))
            base.append(f'<text x="{x+w/2}" y="{y+h/2+size*.35}" text-anchor="middle" fill="#163853" '
                        f'font-size="{size}" stroke="white" stroke-width=".08" paint-order="stroke">{r}</text>')
            continue
        base.append(f'<text x="{x+w/2}" y="{y+h/2+.38}" text-anchor="middle" fill="#2c4862" font-size="1.1">{r}</text>')
    buttons, panels, controls, css = [], [], [], []
    for i, (n, (reg, description)) in enumerate(rails.items()):
        title = escape(n.rsplit('/',1)[-1])
        controls.append(f'<input type="radio" name="rail" id="r{i}" {"checked" if not i else ""}>')
        buttons.append(f'<label for="r{i}">{title}</label>')
        css.append(f'#r{i}:checked~main .p{i}{{display:grid}}#r{i}:checked~nav label[for=r{i}]{{background:#113852;color:#fff}}'
                   f'#r{i}:focus-visible~nav label[for=r{i}]{{outline:2px solid #e07731}}')
        rows = contacts[n]
        assert rows and copper[n], n
        pins = []
        for row in rows:
            x, y = row['x_mm'], row['y_mm']
            radius = '.11' if detail else '.23'
            pins.append(f'<circle cx="{x}" cy="{y}" r="{radius}" fill="#122842"><title>{escape(row["contact"])} · {x}, {y}</title></circle>')
        layers_used = ' + '.join(sorted(layers[n], key=lambda l: int(l[1:]))) or 'Дорожки'
        listed = ' · '.join(sorted({row['contact'] for row in rows}))
        view = '106 79 98 78'
        if n in ('+1V8_PLL_FILTERED', '+1V8_XADC', P+'PS_MON'):
            view = '124 110 28 24'
        elif n in ('+1V0_PS','+1V0_PL'):
            view = '111 81 49 64'
        view = (views or {}).get(n, view)
        panels.append(f'<section class="p{i}"><svg viewBox="{view}" xmlns="http://www.w3.org/2000/svg">'
                      f'{"".join(base+copper[n]+pins)}</svg><aside><b>{reg}</b><h2>{title}</h2>'
                      f'<strong>{layers_used} · Площадок {len(rows)}</strong><p>{description}</p>'
                      f'<details open><summary>Проверенные контакты</summary><p>{listed}</p></details></aside></section>')
    legend = ''.join(f'<b style="color:{c}">━ {l}</b> ' for l,c in COLORS.items() if not detail or any(l in used for used in layers.values()))
    template = """<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>RPU-D1 · Питание Zynq</title><style>
*{box-sizing:border-box}body{max-width:1450px;margin:2% auto;padding:0 3%;background:#f2f6fa;color:#163853;font:15px/1.5 system-ui}
input{position:absolute;opacity:0}nav{display:flex;flex-wrap:wrap;gap:6px;margin:18px 0}
label{cursor:pointer;background:#fff;border:1px solid #c5d4df;border-radius:6px;padding:5px 10px;font:600 13px/1.6 monospace}
label:hover{border-color:#113852}section{display:none;grid-template-columns:1fr minmax(255px,27%);background:white;border-radius:12px;overflow:hidden}
svg{width:100%;height:65vh;min-height:320px}aside{padding:24px;overflow:auto;max-height:65vh;border-left:1px solid #d5e0e8}
h1,h2{margin:0 0 .4em;line-height:1.2}h2{font-size:21px;overflow-wrap:anywhere}aside>b{color:#057870}
details p{font:13px/1.8 monospace}summary{cursor:pointer}footer{margin:14px 0}footer b{margin-right:8px}
@media(max-width:750px){section{grid-template-columns:1fr}svg{height:42vh}aside{max-height:unset}}
"""
    page = (template + ''.join(css) + '</style><h1>RPU-D1 · Питание Zynq</h1>XC7Z010 / XC7Z020 · CLG400 · '
            'Вид сверху, слои совмещены. Для проверки проекта.' + ''.join(controls) +
            '<nav>' + ''.join(buttons) + '</nav><main>' + ''.join(panels) + '</main><footer>' + legend +
            '<br>● Центр площадки · ○ переход · цветная область показывает заливку. Наведите указатель на площадку для просмотра номера.'
            '<br>Показаны только проверенные контакты выбранной ветви. Учитываются и места под компоненты DNP.</footer></html>')
    if detail:
        page = page.replace('цветная область показывает заливку', 'показаны габариты площадок обеих сторон')
    (folder/filename).write_text(page.replace('Питание Zynq', escape(heading)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    render(parser.parse_args().folder)
