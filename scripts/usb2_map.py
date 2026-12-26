#!/usr/bin/env python3
"""Автономная карта трасс USB2 из платы и рассчитанных в validate_usb2 длин."""
import argparse
import csv
from html import escape
from pathlib import Path
import pcbnew as k

BOARD = Path(__file__).resolve().parents[1]/'hardware/RPU-1.kicad_pcb'
NAMES = {'USB_UP':'J3 → U7','HUB_UP':'U7 → U5','P1':'P1 · FT601Q',
         'USB_ZYNQ':'P2 · USB3320','USB_FTDI':'P3 · FT2232HL'}
VIEWS = [
    ('Все пары','108 85 91 54',''),
    ('Вход USB-C','171 87 27 16','USB_UP HUB_UP'),
    ('U5 · USB5744','163 89 15 13',''),
    ('P1 · FT601Q','146 88 30 14','P1'),
    ('P2 · USB3320','151 90 32 49','USB_ZYNQ'),
    ('P3 · FT2232HL','109 84 61 19','USB_FTDI'),
    ('J3 · A6/B6, A7/B7','188 94 9 8','USB_UP'),
    ('U8 · 23, 25','151 94 8 7','P1'),
    ('U6 · 18, 19','156 131 7 6','USB_ZYNQ'),
    ('U4 · 7, 8','112 91 7 5','USB_FTDI')]
COLORS={'P':'#057c70','M':'#c73532'}


def draw(folder):
    with (folder/'usb2.csv').open() as f:
        rows=list(csv.DictReader(f))
    board=k.LoadBoard(str(BOARD))
    ids = {f'/10_USB/{name}_D{side}':name for name in NAMES for side in 'PM'}
    body,ground,links,flags=[],[],[],[]
    for p in board.GetPads():
        ref=p.GetParentFootprint().GetReference()
        if ref not in ('U4','U5','U6','U7','U8','J3','C317','C405'):continue
        net=p.GetNetname()
        box=p.GetBoundingBox()
        x,y=k.ToMM(box.GetOrigin())
        w,h=k.ToMM(box.GetSize())
        c=COLORS[net[-1]] if net in ids else '#d3dfe9'
        body.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{min(w,h)*.15}" fill="{c}"><title>{ref}.{p.GetNumber()} {escape(net)}</title></rect>')
    for x,y,label in [(110,93,'U4'),(168.9,97.9,'U5'),(155,134.5,'U6'),(187.6,88.3,'U7'),
                      (146.8,96,'U8'),(194.8,99,'J3')]:
        flags.append(f'<text x="{x}" y="{y}" font-size="1.25" fill="#263e53" font-weight="bold">{label}</text>')
    for t in board.GetTracks():
        n=t.GetNetname()
        if n=='GND' and isinstance(t,k.PCB_VIA):
            x,y=k.ToMM(t.GetPosition())
            if 110<x<196 and 86<y<138:
                ground.append(f'<circle cx="{x}" cy="{y}" r=".18" fill="#96a9b9"><title>GND {x} / {y}</title></circle>')
        if n not in ids:continue
        c=COLORS[n[-1]]
        if isinstance(t,k.PCB_VIA):
            x,y=k.ToMM(t.GetPosition())
            flags.append(f'<circle cx="{x}" cy="{y}" r=".165" stroke="{c}" stroke-width=".074" fill="white"><title>{n} · {x} / {y}</title></circle>')
        else:
            layer={'F.Cu':1,'In7.Cu':8,'B.Cu':10}[t.GetLayerName()]
            x,y=k.ToMM(t.GetStart())
            u,v=k.ToMM(t.GetEnd())
            links.append(f'<path class="l{layer} {ids[n]}" d="M{x} {y}L{u} {v}" stroke="{c}" stroke-width="{t.GetWidth()/1e6}"><title>{n} · L{layer} · {t.GetLength()/1e6:.3f} мм</title></path>')
    options, panels, rules=[],[],[]
    for i,(title,box,selected) in enumerate(VIEWS):
        options.append(f'<input type="radio" name="area" id="a{i}" {"checked" if i==0 else ""}>')
        rules.append(f'#a{i}:checked~main #v{i}{{display:block}} #a{i}:checked~nav [for=a{i}]{{background:#113755;color:white}}')
        if selected:
            for n in NAMES.keys()-set(selected.split()):
                rules.append(f'#a{i}:checked~svg .{n}{{opacity:.09}}')
        panels.append(f'<svg class="panel" id="v{i}" role="img" aria-label="{title}" viewBox="{box}"><use href="#layout"/></svg>')
    legends = ''.join(f'<label for="a{i}">{s}</label>' for i,(s,_,_) in enumerate(VIEWS))
    table=[]
    for r in rows:
        key=r['pair']
        name=NAMES[key] if key in NAMES else NAMES['USB_UP']+' · '+key[-1]
        cells=[name,r['dp_from']+' → '+r['dp_to'],r['dm_from']+' → '+r['dm_to'],
               'L1 / '+('L8' if r['second_layer']=='In7.Cu' else 'L10')]
        cells.extend(f'{float(r[k]):.4f}'.replace('.',',') for k in ('dp_mm','dm_mm','skew_mm'))
        table.append('<tr>'+''.join(f'<td>{val}</td>' for val in cells)+'</tr>')
    page="""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>RPU-D1 · USB 2.0</title><style>
body{max-width:1220px;margin:2.5% auto;padding:0 2%;font:15px/1.5 system-ui;color:#172e43;background:#f4f7fa}
h1{font-size:clamp(22px,3vw,34px);line-height:1.15}p{color:#436077}nav{display:flex;flex-wrap:wrap;gap:6px;margin:14px 0}
label{cursor:pointer;padding:5px 10px;border:1px solid #c8d6e0;border-radius:7px;background:white}
input[type=radio]{position:absolute;opacity:0}input[type=checkbox]{margin:0 5px 0 14px;accent-color:#057c70}
main{background:white;border:1px solid #c9d6e2;border-radius:12px;margin:12px auto;overflow:hidden}
.panel{display:none;width:100%;height:clamp(320px,58vh,680px)}#f:not(:checked)~svg .l1,#i:not(:checked)~svg .l8,
#b:not(:checked)~svg .l10,#g:not(:checked)~svg .earth{display:none}
table{width:100%;font-variant-numeric:tabular-nums;border-collapse:collapse;white-space:nowrap}td,th{padding:7px 12px;text-align:right}
tr{border-bottom:1px solid #d6e2eb}td:nth-child(-n+4),th:nth-child(-n+4){text-align:left}th{color:#416078}
td:nth-child(5){color:#057c70}td:nth-child(6){color:#c73532}td:last-child{font-weight:bold}section{overflow:auto}
""" + '\n'.join(rules) + """</style><body>
<h1>RPU-D1 / Дифференциальные пары USB 2.0</h1>
<p>Вид сверху. Выберите участок и слои. Наведите указатель на дорожку или контакт для проверки цепи.</p>""" + ''.join(options) + '<nav>'+legends+"""</nav>
<b style="color:#057c70">● D+</b>　<b style="color:#c73532">● D−</b>
<input type="checkbox" checked id="f" aria-label="L1">L1
<input type="checkbox" checked id="i" aria-label="L8">L8
<input type="checkbox" checked id="b" aria-label="L10">L10
<input type="checkbox" checked id="g" aria-label="GND">Переходы GND
<svg width="0" height="0"><defs><g id="layout" stroke-linecap="round">""" + ''.join(body) + '<g class="earth">'+''.join(ground)+'</g>'+''.join(links+flags)+"""</g></defs></svg>
<main>"""+''.join(panels)+"""</main>
<section><table><thead><tr><th>Участок</th><th>D+</th><th>D−</th><th>Слои</th><th>D+, мм</th><th>D−, мм</th><th>Разбег, мм</th></tr></thead>
<tbody>"""+''.join(table)+"""</tbody></table></section>
<p>Длины по осям меди без вертикальных участков и корпуса U7. Маркеры переходов и площадок остаются видимыми при переключении слоёв.
Показаны только линии USB 2.0 и выбранные площадки. Это обзор рабочей разводки. Для контроля зазоров откройте плату в KiCad.</p>
</body></html>"""
    (folder/'usb2.html').write_text(page)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    draw(parser.parse_args().folder)
