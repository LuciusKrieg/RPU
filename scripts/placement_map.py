#!/usr/bin/env python3
"""Карта монтажных зон RPU-D1. Координаты CSV даны сверху для обеих сторон."""
import argparse
import csv
import math
import re
from html import escape
from pathlib import Path

from sexpr import get, load

ROOT = Path(__file__).resolve().parents[1]
GROUPS = {
    'Zynq': ('#a3bffc', ['02', '03', '04']),
    'Память': ('#7ae0d2', ['05', '12']),
    'RF и тактирование': ('#f4afca', ['06', '07', '08', '09']),
    'USB': ('#91d6f5', ['10', '10A']),
    'Питание и PD': ('#f2c37b', ['10B', '13']),
    'Отладка и синхр.': ('#c4d397', ['14', '15']),
}
COLORS = {sheet: color for color, sheets in GROUPS.values() for sheet in sheets}
LABELS = {'U1': 'Zynq-7000', 'U2': 'DDR3L', 'U3': 'DDR3L', 'U4': 'FT2232H',
          'U5': 'USB5744', 'U6': 'USB3320', 'U8': 'FT601', 'U43': 'AD9364',
          'J3': 'USB-C', 'J4': 'microSD', 'J5': 'RX', 'J6': 'TX', 'J7': 'SYNC'}


def point(node, key):
    return tuple(map(float, get(node, key)[0][1:3]))


def limits(points):
    xs, ys = zip(*points)
    return min(xs), min(ys), max(xs), max(ys)


def component(fp):
    p = {prop[1]: prop[2] for prop in get(fp, 'property')}
    x, y = point(fp, 'at')
    at = get(fp, 'at')[0]
    angle = float(at[3]) if len(at) > 3 else 0
    data = dict(ref=p['Reference'], value=p['Value'], sheet=get(fp, 'sheetname')[0][1],
                side=get(fp, 'layer')[0][1][0], x_mm=at[1], y_mm=at[2],
                angle_deg=f'{angle:g}', footprint=fp[1],
                dnp=int(any('dnp' in z for z in get(fp, 'attr'))))
    # KiCad уже зеркалирует локальные примитивы на B.Cu.
    if angle % 90:
        raise ValueError(f'Непрямоугольный поворот {fp[1]}')
    coords = []
    for shape in fp:
        if not isinstance(shape, list) or not shape[0].startswith('fp_'):
            continue
        if not get(shape, 'layer')[0][1].endswith('.CrtYd'):
            continue
        if shape[0] == 'fp_circle':
            cx, cy = point(shape, 'center')
            r = math.dist((cx, cy), point(shape, 'end'))
            coords.extend([(cx-r, cy-r), (cx+r, cy+r)])
        elif shape[0] in ('fp_line', 'fp_rect'):
            coords.extend([point(shape, 'start'), point(shape, 'end')])
        else:
            raise ValueError(f'Неподдерживаемая форма {shape[0]}')
    a = math.radians(angle)
    c, s = round(math.cos(a)), round(math.sin(a))
    return data, limits((x + c*u + s*v, y - s*u + c*v) for u, v in coords)


def draw(part, box, board):
    left, top, right, bottom = board
    x1, y1, x2, y2 = box
    ref = escape(part['ref'])
    x = (x1+x2)/2 - left if part['side'] == 'F' else right - (x1+x2)/2
    y = (y1+y2)/2 - top
    w, h = x2-x1, y2-y1
    color = COLORS[part['sheet'].split('_')[0]]
    attrs = ' '.join(f'data-{k}="{escape(str(v), quote=True)}"' for k, v in part.items())
    outline = ('stroke="#e11d48" stroke-dasharray=".26 .14" stroke-width=".14"'
               if part['dnp'] else 'stroke="#172b3b" stroke-width=".06"')
    shape = (f'<rect x="{-w/2:.3f}" y="{-h/2:.3f}" width="{w:.3f}" height="{h:.3f}" '
             f'rx=".18" fill="{color}" {outline}/>')
    if ref.startswith('TP'):
        shape = f'<circle r="{w/2:g}" fill="{color}" {outline}/>'
    turn = 0
    if w < h * .88:
        turn, w, h = -90, h, w
    name = LABELS.get(ref)
    size = min(2.5, h * (.39 if name else .68), w / (.79 * len(ref) + .21))
    yref = -.10 if name else .34
    text = f'<text y="{size*yref:.3f}" font-size="{size:.3f}">{ref}</text>'
    if name:
        subsize = min(size*.64, w/(len(name)*.78+.22))
        text += f'<text y="{size*.68:.3f}" font-size="{subsize:.3f}">{name}</text>'
    title = f"{ref} · {escape(part['value'])} · {escape(part['sheet'])}" + (' · DNP' if part['dnp'] else '')
    return (f'<g class="part" {attrs} transform="translate({x:.3f} {y:.3f})">'
            f'<title>{title}</title>{shape}<g transform="rotate({turn})">{text}</g></g>')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path, help='Каталог для placement.html и placement.csv')
    out = parser.parse_args().out
    b = load(ROOT / 'hardware/RPU-1.kicad_pcb')
    edge = [l for l in get(b, 'gr_line') if get(l, 'layer')[0][1] == 'Edge.Cuts']
    if len(edge) != 4:
        raise ValueError('Ожидается прямоугольный контур')
    board = limits(point(l, key) for l in edge for key in ('start', 'end'))
    width, height = board[2]-board[0], board[3]-board[1]
    parts = sorted((component(fp) for fp in get(b, 'footprint')),
                   key=lambda item: re.sub(r'\d+', lambda m: m[0].zfill(5), item[0]['ref']))
    out.mkdir(parents=True, exist_ok=True)
    with (out / 'placement.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(parts[0][0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(p for p, box in parts)
    legend = ''.join(f'<span><i style="background:{c}"></i>{name}</span>'
                     for name, (c, sheets) in GROUPS.items())
    status = 'Начальная трассировка BGA' if get(b, 'segment') else 'Предварительное размещение без трассировки'
    pages = []
    for side, label in [('F', 'Вид сверху'), ('B', 'Вид снизу · зеркально по X')]:
        pieces = [draw(p, box, board) for p, box in parts if p['side'] == side]
        start = -12 if side == 'F' else -3
        pages.append(f'''<section id="{side}"><div class="caption"><strong>{label}</strong>
<span>{len(pieces)} поз. &nbsp; / &nbsp; {width:g} × {height:g} мм &nbsp; / &nbsp; {side}.Cu</span></div>
<div class="scroll"><svg xmlns="http://www.w3.org/2000/svg" viewBox="{start} -2 {width+15:g} {height+4:g}">
<rect width="{width:g}" height="{height:g}" stroke="#597389" stroke-width=".16" fill="#172b3b"/>
{chr(10).join(pieces)}
</svg></div><div class="legend">{legend}<span><i style="border:2px dashed #e11d48"></i>DNP</span></div>
<footer>RPU-D1 &nbsp; / &nbsp; Монтажные зоны по CrtYd &nbsp; · &nbsp; {status} &nbsp; · &nbsp; Контур платы показан тёмным фоном</footer></section>''')
    html = Path(__file__).with_suffix('.html').read_text()
    (out / 'placement.html').write_text(html.replace('<!-- MAPS -->', '\n'.join(pages)))


if __name__ == '__main__':
    main()
