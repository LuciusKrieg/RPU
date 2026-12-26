#!/usr/bin/env python3
"""Автономная карта U1–U6. Нужны CSV после проверки validate_fanout.py."""
import csv
import sys
from collections import defaultdict
from html import escape
from pathlib import Path

import pcbnew as k

COLORS = {'F.Cu':'#ffb45c', 'In2.Cu':'#68d6e5', 'In3.Cu':'#aa93ff',
          'In5.Cu':'#ff859e', 'In7.Cu':'#60d7a4', 'B.Cu':'#b3d974'}
LAYERS = dict(zip(COLORS, (1,3,4,6,8,10)))
LOCAL = 'U6 Y2 C316 C317 C318 C319 C320 C334 R110 R111 R112'.split()


def draw(folder):
    def read(file):
        with (folder/file).open() as f:
            return {r['net']:r for r in csv.DictReader(f)}

    board = k.LoadBoard(str(Path(__file__).resolve().parents[1]/'hardware/RPU-1.kicad_pcb'))
    nets, times = read('ulpi.csv'), read('ulpi-delay.csv')
    phy = {n for n in read('ulpi-local.csv') if n.startswith('/10_USB/PHY_')}
    ids = {n:i for i,n in enumerate([*nets,*sorted(phy)])}
    copper, pads, rings = defaultdict(list), defaultdict(list), defaultdict(list)
    backdrop, labels = [], []
    def point(p):
        x,y = k.ToMM(p)
        return round((x-132)*40,4), round((y-119)*40,4)

    for t in board.GetTracks():
        n = t.GetNetname()
        x,y = point(t.GetStart())
        u,v = point(t.GetEnd())
        if min(x,u)>1300 or min(y,v)>840 or max(x,u)<0 or max(y,v)<0:
            continue
        if isinstance(t,k.PCB_VIA):
            if n in ids:
                rings[n].append(f'<circle cx="{x}" cy="{y}" r="6" fill="#081220" stroke="#f2f6ff" stroke-width="3"/>')
            elif n=='GND':
                backdrop.append(f'<circle cx="{x}" cy="{y}" r="5" stroke="#496679" fill="#0c1a28" stroke-width="2"/>')
            continue
        l=t.GetLayerName()
        if n not in ids and not (x>824 and y>345 and l in ('F.Cu','B.Cu')):
            continue
        path = f'<path d="M{x} {y}L{u} {v}" stroke-width="{40*t.GetWidth()/1e6:g}"'
        if n in ids:
            copper[n].append(path+f' stroke="{COLORS[l]}" class="L{LAYERS[l]}"/>')
        else:
            backdrop.append(path+' stroke="#293e50"/>')
    for f in board.GetFootprints():
        ref = f.GetReference()
        for p in f.Pads():
            x,y = point(p.GetPosition())
            if not (0<x<1300 and 0<y<840 and p.GetNumber()):
                continue
            n = p.GetNetname()
            active = n in ids
            fill = '#f1f5f9' if active else '#364e63' if ref in LOCAL else '#223546'
            box = p.GetBoundingBox()
            size = k.ToMM(box.GetSize())
            w,h=[v*40 for v in size]
            r = w/2 if p.GetShape()==k.PAD_SHAPE_CIRCLE else min(3,w/4,h/4)
            rect = (f'<rect x="{x-w/2:g}" y="{y-h/2:g}" width="{w:g}" height="{h:g}" rx="{r:g}" fill="{fill}">'
                    f'<title>{ref}.{p.GetNumber()} · {escape(n)}</title></rect>')
            (pads[n] if active else backdrop).append(rect)
            if ref=='U1' and active:
                pads[n].append(f'<text x="{x}" y="{y+3}" text-anchor="middle" fill="#0f172a" font-size="8">{p.GetNumber()}</text>')
    for x,y,title,sz in [(24,192,'U1',18),(946,605,'U6',23),(946,628,'USB3320',15),(1160,450,'Y2',18)]:
        labels.append(f'<text x="{x}" y="{y}" text-anchor="{"start" if x<50 else "middle"}" font-size="{sz}" fill="white">{title}</text>')
    diagram = ['<svg xmlns="http://www.w3.org/2000/svg" width="1300" height="840" viewBox="0 0 1300 840" '
               'font-family="DejaVu Sans,sans-serif" stroke-linecap="round">',
               '<rect width="1300" height="840" fill="#0c1928"/>',*backdrop]
    for n,i in ids.items():
        diagram += [f'<g data-n="{i}"><title>{escape(n)}</title>',*copper[n],*pads[n],*rings[n],'</g>']
    diagram += labels + ['<path d="M40 783v10h200v-10" stroke="white" fill="none" stroke-width="2"/>',
                         '<text x="40" y="774" fill="#c6d4e4" font-size="18">5 мм</text>','</svg>']
    buttons = ''.join(f'<button data-l="L{LAYERS[l]}" style="color:{color}">● L{LAYERS[l]}</button>'
                      for l,color in COLORS.items() if any('L'+str(LAYERS[l])+'"' in p for v in copper.values() for p in v))
    table = []
    for n,i in ids.items():
        if n in times:
            delay = f"{float(times[n]['flight_ps']):.1f}".replace('.',',')
        else:
            delay = '—'
        if n in nets:
            row = nets[n]
            label = n.replace('USB_ULPI_','').replace('USB_PHY_RESET_B','RESETB')
            points = f"{row['U1']} / {row['U6']}"
            length = row['main_mm']
        else:
            row = read('ulpi-local.csv')[n]
            points = row['contacts'].replace('U6.','')
            label = n.split('PHY_')[1]
            length = row['xy_mm']
        mm = f'{float(length):.2f}'.replace('.',',')
        table.append(f'<tr tabindex="0" data-i="{i}"><td>{label}</td><td>{points}</td><td>{mm}</td><td>{delay}</td></tr>')
    html = TEMPLATE.replace('@diagram',''.join(diagram)).replace('@buttons',buttons).replace('@table',''.join(table))
    (folder/'ulpi.html').write_text(html)


TEMPLATE = """<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>RPU-D1 · USB3320 и ULPI</title><style>
*{box-sizing:border-box}body{margin:0 auto;padding:2vw;max-width:1840px;background:#07101c;color:#f2f6fe;font:15px/1.5 system-ui,sans-serif}
h1{font-size:clamp(23px,2.4vw,36px);margin:0}small{color:#65dfca;letter-spacing:2px;font-weight:650}
p{color:#adc1d4;margin:6px 0 16px}main{display:grid;grid-template-columns:minmax(0,1fr) 340px;gap:18px}
button{color:#eaf1f8;background:#182839;border:1px solid #405068;border-radius:6px;padding:7px 10px;margin:0 6px 8px 0}
button,tr[data-i],svg g{cursor:pointer}button.active,tr.active,tr:hover,button:hover{background:#265660}
svg{display:block;width:100%;height:auto;border-radius:10px}table{width:100%;border-collapse:collapse;font:13px/1.4 system-ui;
font-variant-numeric:tabular-nums}td,th{padding:6px;border-bottom:1px solid #243448;text-align:right}td:first-child,th:first-child{text-align:left}
th{color:#9fc0d6}tr:nth-child(14) td{border-top:2px solid #6996a9}aside p{font-size:13px}svg g{transition:opacity .15s}
@media(max-width:990px){main{grid-template-columns:1fr}}@media print{body{print-color-adjust:exact}button{display:none}}
</style><small>RPU-D1 &nbsp; / &nbsp; USB0 &nbsp; / &nbsp; CLG400</small><h1>Zynq PS и USB3320</h1>
<p>Выберите строку или дорожку, чтобы выделить цепь. Повторный выбор снимает выделение.</p>
<main><section><button id="all">Вся шина</button><button id="phy">Узел U6</button><button id="soc">Выходы U1</button>@buttons
@diagram<p>Вид сверху. Цвет показывает слой меди. Белые кольца обозначают сквозные переходы сигнальных цепей.
Фон показывает часть соседних площадок и проводников. Заливки скрыты.</p></section>
<aside><table><thead><tr><th>Цепь</th><th>U1 / U6</th><th>мм</th><th>пс</th></tr></thead><tbody>@table</tbody></table>
<p>Длина в плоскости. Для RESETB показан путь U1–U6 без отвода к R112. У локальных цепей указана сумма участков.
Задержка включает вертикальный путь в плате. Корпуса и джиттер в оценку не входят.</p></aside></main>
<script>
const $=s=>document.querySelector(s), each=(s,f)=>document.querySelectorAll(s).forEach(f);
let net=null,layer=null;
function paint(){
 each('svg g',g=>g.style.opacity=net==null||g.dataset.n===net?'1':'.09');
 each('svg g path',p=>p.style.opacity=layer==null||p.classList.contains(layer)?'1':'.08');
 each('button[data-l]',b=>b.classList.toggle('active',b.dataset.l===layer));
 each('tr[data-i]',r=>r.classList.toggle('active',r.dataset.i===net));
}
function select(i){net=net===i?null:i;paint()}
each('tr[data-i]',r=>{r.onclick=()=>select(r.dataset.i);r.onkeydown=e=>{if(e.key==='Enter')r.click()}});
each('svg g',g=>g.onclick=()=>select(g.dataset.n));
each('button[data-l]',b=>b.onclick=()=>{layer=layer===b.dataset.l?null:b.dataset.l;paint()});
for(const [id,view] of Object.entries({all:'0 0 1300 840',phy:'733 374 563 364',soc:'0 10 565 365'}))
 $('#'+id).onclick=()=>{if(id==='all'){net=null;layer=null;paint()}$('svg').setAttribute('viewBox',view)};
</script></html>"""

if __name__ == '__main__':
    draw(Path(sys.argv[1]))
