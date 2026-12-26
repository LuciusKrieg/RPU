#!/usr/bin/env python3
"""Автономная карта FT2232HL по меди KiCad и результатам validate_fanout.py."""
import csv
import math
import sys
from collections import defaultdict
from html import escape
from pathlib import Path

import pcbnew as k

from ulpi_map import COLORS, LAYERS

PREFIX = '/10_USB/FTDI_'
POWER = ['+3V3_P3', PREFIX+'1V8_CORE']
CHAINS = {
    'TCK': ('TCK', 'U51-B1', 'JTAG_TCK'),
    'TDI': ('TDI', 'U51-B2', 'JTAG_TDI'),
    'TMS': ('TMS', 'U51-B3', 'JTAG_TMS'),
    'TDO': ('TDO', 'U51-A4', 'JTAG_TDO'),
    'U4 → RX U1': ('TXD', 'U52-B1', 'UART_RX'),
    'U1 → RX U4': ('RXD', 'U52-A2', 'UART_TX'),
}


def point(p):
    x, y = k.ToMM(p)
    return round((x-99)*25, 3), round((y-80)*25, 3)


def draw(folder):
    with (folder/'ft2232.csv').open() as f:
        checked = {r['net']: r for r in csv.DictReader(f)}
    board = k.LoadBoard(str(Path(__file__).resolve().parents[1]/'hardware/RPU-1.kicad_pcb'))
    groups = {name: [PREFIX+t, 'DBG_'+t, 'Net-('+buffer+')', target]
              for name, (t, buffer, target) in CHAINS.items()}
    groups['EEPROM'] = [PREFIX+x for x in ('EECLK', 'EECS', 'EEDATA', 'EEDO')]
    groups['Y3'] = [PREFIX+'REF_12M', PREFIX+'XO']
    groups['OE'] = ['DBG_EN_N', 'Net-(U51-~{OE})', 'Net-(U52-~{OE})']
    names = [name for group in groups.values() for name in group]
    assert set(names) | {PREFIX+'REF'} == checked.keys()
    ids = {n: str(i) for i, n in enumerate(names+[PREFIX+'REF', PREFIX+'RESET_N', *POWER])}
    copper, pads, rings, lengths = (defaultdict(list) for _ in range(4))
    backdrop, planes = [], []
    for z in board.Zones():
        n = z.GetNetname()
        if z.GetIsRuleArea() or n not in POWER:
            continue
        shape = z.GetFilledPolysList(z.GetFirstLayer())
        layer = board.GetLayerName(z.GetFirstLayer())
        lines = []
        for i in range(shape.OutlineCount()):
            for line in [shape.Outline(i)]+[shape.Hole(i, j) for j in range(shape.HoleCount(i))]:
                points = [point(line.CPoint(j)) for j in range(line.PointCount())]
                lines.append('M'+'L'.join(f'{x} {y}' for x, y in points)+'Z')
        planes.append(f'<path data-plane="{ids[n]}" d="{"".join(lines)}" fill="{COLORS[layer]}" '
                      f'class="L{LAYERS[layer]}" opacity=".1" fill-rule="evenodd"/>')
    for t in board.GetTracks():
        n = t.GetNetname()
        x, y = point(t.GetStart())
        u, v = point(t.GetEnd())
        if min(x,u)>1300 or min(y,v)>1220 or max(x,u)<0 or max(y,v)<0:
            continue
        if isinstance(t, k.PCB_VIA):
            if n in ids:
                rings[n].append(f'<circle cx="{x}" cy="{y}" r="4" fill="#081220" stroke="#f2f6ff" stroke-width="2"/>')
            elif n=='GND':
                backdrop.append(f'<circle cx="{x}" cy="{y}" r="4" stroke="#496679" fill="#0c1a28" stroke-width="2"/>')
        elif n in ids:
            layer = t.GetLayerName()
            lengths[n].append(t.GetLength()/1e6)
            copper[n].append(f'<path d="M{x} {y}L{u} {v}" stroke-width="{25*t.GetWidth()/1e6:g}" '
                             f'stroke="{COLORS[layer]}" class="L{LAYERS[layer]}"/>')
    for f in board.GetFootprints():
        ref = f.GetReference()
        for p in f.Pads():
            x,y = point(p.GetPosition())
            if not (0<x<1300 and 0<y<1220 and p.GetNumber()):
                continue
            n = p.GetNetname()
            fill = '#f1f5f9' if n in ids else '#2a4155'
            box = p.GetBoundingBox()
            w,h = [v*25 for v in k.ToMM(box.GetSize())]
            assert 0 < w < 500 and 0 < h < 500, ref
            r = w/2 if p.GetShape()==k.PAD_SHAPE_CIRCLE else min(2, w/4, h/4)
            rect = (f'<rect x="{x-w/2:g}" y="{y-h/2:g}" width="{w:g}" height="{h:g}" rx="{r:g}" fill="{fill}">'
                    f'<title>{ref}.{p.GetNumber()} · {escape(n)}</title></rect>')
            (pads[n] if n in ids else backdrop).append(rect)
            if ref=='U1' and n in checked:
                pads[n].append(f'<text x="{x}" y="{y+2}" text-anchor="middle" fill="#0f172a" font-size="5">{p.GetNumber()}</text>')
    diagram = ['<svg viewBox="0 0 1300 1220" font-family="DejaVu Sans,sans-serif" stroke-linecap="round">',
               '<rect width="1300" height="1220" fill="#0c1928"/>', *backdrop, *planes]
    table = []
    for n, i in ids.items():
        diagram += [f'<g data-n="{i}"><title>{escape(n)}</title>', *copper[n], *pads[n], *rings[n], '</g>']
        total = math.fsum(lengths[n])
        count = len(rings[n])
        if n in checked:
            assert count==int(checked[n]['vias']) and abs(total-float(checked[n]['copper_mm']))<.00001
        label = n.removeprefix('/10_USB/').replace('~{OE}', 'OE#')
        mm = f'{total:.2f}'.replace('.', ',')
        tip = escape(checked.get(n, {}).get('pads', n))
        table.append(f'<tr tabindex="0" data-i="{i}" title="{tip}"><td>{label}</td><td>{mm}</td><td>{count}</td></tr>')
    for x, y, label in [(250,96,'U4 · U59'), (432,525,'Y3'), (625,43,'J1'), (925,43,'J2'),
                        (725,243,'U51'), (950,243,'U52'), (1160,813,'U1')]:
        diagram.append(f'<text x="{x}" y="{y}" text-anchor="middle" font-size="19" font-weight="600" '
                       f'stroke="#07101c" paint-order="stroke" stroke-width="4" fill="white">{label}</text>')
    diagram.append('<path d="M40 1160v10h125v-10" stroke="white" fill="none" stroke-width="2"/>'
                   '<text x="40" y="1150" fill="#c6d4e4" font-size="18">5 мм</text></svg>')
    layers = ''.join(f'<button data-l="L{LAYERS[l]}" style="color:{color}">● L{LAYERS[l]}</button>'
                     for l, color in COLORS.items())
    buttons = ''.join(f'<button data-set="{",".join(ids[n] for n in group)}">{label}</button>'
                      for label, group in groups.items())
    html = TEMPLATE.replace('@diagram',''.join(diagram)).replace('@layers',layers).replace('@groups',buttons)
    (folder/'ft2232.html').write_text(html.replace('@table',''.join(table)))


TEMPLATE = """<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>RPU-D1 · FT2232HL</title><style>
*{box-sizing:border-box}body{margin:0 auto;padding:2vw;max-width:1640px;background:#07101c;color:#f2f6fe;font:15px/1.5 system-ui,sans-serif}
h1{font-size:clamp(23px,2.4vw,36px);margin:0}small{color:#65dfca;letter-spacing:2px;font-weight:650}
p{color:#adc1d4;margin:6px 0 16px}main{display:grid;grid-template-columns:minmax(0,1fr) 316px;gap:18px}
button{color:#eaf1f8;background:#182839;border:1px solid #405068;border-radius:6px;padding:7px 10px;margin:0 6px 8px 0}
button,tr[data-i],svg g{cursor:pointer}button.active,tr.active,tr:hover,button:hover{background:#265660}
svg{display:block;width:100%;height:auto;border-radius:10px}table{width:100%;border-collapse:collapse;font:13px/1.4 system-ui;
font-variant-numeric:tabular-nums}td,th{padding:5px;border-bottom:1px solid #243448;text-align:right}td:first-child,th:first-child{text-align:left}
th{color:#9fc0d6;background:#142133;position:sticky;top:0}tbody tr:nth-child(4n+1):nth-child(-n+25) td{border-top:2px solid #406074}
aside div{max-height:82vh;overflow:auto}aside p{font-size:13px}svg g{transition:opacity .15s}
@media(max-width:990px){main{grid-template-columns:1fr}}@media print{body{print-color-adjust:exact}button{display:none}aside div{max-height:none}}
</style><small>RPU-D1 &nbsp; / &nbsp; CLG400 &nbsp; / &nbsp; ЛИСТЫ 10 И 14</small><h1>FT2232HL и Zynq</h1>
<p>Кнопки выделяют весь путь через перемычки, резисторы и буферы. Выберите строку или дорожку для одной цепи.</p>
@groups<br><button id="all">Сбросить</button><button id="ftdi">U4 и U59</button><button id="buf">U51 и U52</button><button id="soc">U1</button>@layers
<main><section>@diagram<p>Вид сверху. Цвет показывает слой меди. Белые кольца обозначают сквозные переходы.
Показаны заливки питания P3 и ядра FTDI. U59 расположен под U4 с обратной стороны. Наведите курсор на площадку, чтобы увидеть её номер.</p></section>
<aside><div><table><thead><tr><th>Цепь</th><th>мм</th><th>Переходы</th></tr></thead><tbody>@table</tbody></table></div>
<p>В таблице приведена сумма длин всех отрезков цепи, включая отводы. Длина пути в переходах и полигонах не учитывается.</p></aside></main>
<script>
const $=s=>document.querySelector(s), each=(s,f)=>document.querySelectorAll(s).forEach(f);
let net=null,layer=null;
function paint(){
 const selected=i=>net===null||net.split(',').includes(i);
 const visible=p=>layer===null||p.classList.contains(layer);
 each('svg g',g=>g.style.opacity=selected(g.dataset.n)?'1':'.07');
 each('svg g path',p=>p.style.opacity=visible(p)?'1':'.07');
 each('[data-plane]',p=>p.style.opacity=visible(p)&&selected(p.dataset.plane)?(net===null&&layer===null?'.1':'.48'):'.01');
 each('button[data-l]',b=>b.classList.toggle('active',b.dataset.l===layer));
 each('button[data-set]',b=>b.classList.toggle('active',b.dataset.set===net));
 each('tr[data-i]',r=>r.classList.toggle('active',net!==null&&selected(r.dataset.i)));
}
function select(i){net=net===i?null:i;paint()}
each('tr[data-i]',r=>{r.onclick=()=>select(r.dataset.i);r.onkeydown=e=>{if(e.key==='Enter')r.click()}});
each('svg g',g=>g.onclick=()=>select(g.dataset.n));
each('button[data-set]',b=>b.onclick=()=>select(b.dataset.set));
each('button[data-l]',b=>b.onclick=()=>{layer=layer===b.dataset.l?null:b.dataset.l;paint()});
for(const [id,view] of Object.entries({all:'0 0 1300 1220',ftdi:'0 65 600 563',buf:'476 0 622 584',soc:'752 697 548 514'}))
 $('#'+id).onclick=()=>{if(id==='all'){net=null;layer=null;paint()}$('svg').setAttribute('viewBox',view)};
</script></html>"""

if __name__ == '__main__':
    draw(Path(sys.argv[1]))
