#!/usr/bin/env python3
"""Автономная карта загрузочной памяти по меди и отчёту validate_fanout.py."""
import csv
import sys
from collections import defaultdict
from html import escape
from pathlib import Path

import pcbnew as k

from ulpi_map import COLORS, LAYERS


def point(pos):
    x,y = k.ToMM(pos)
    return round(25*(x-127),3), round(25*(y-115),3)


def draw(folder):
    with (folder/'boot-delay.csv').open() as f:
        rows = list(csv.DictReader(f))
    board = k.LoadBoard(str(Path(__file__).resolve().parents[1]/'hardware/RPU-1.kicad_pcb'))
    nets = {r['net']:int(r['MIO']) for r in rows}
    nets.update({'/12_Boot_Storage/SD_CLK_CARD':40, 'BOOT5_BIAS':0})
    groups = defaultdict(list)
    bg, labels = [], []
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        if ref not in {'U1','U40','U41','JP1','J4',*[f'R{i}' for i in [*range(5,12),*range(540,547)]]}:
            continue
        x,y = point(fp.GetPosition())
        if ref=='U1':
            x,y = 311,68
        if ref!='J4':
            labels.append(f'<text x="{x}" y="{y+4}">{ref}</text>')
        else:
            labels.append('<text x="700" y="819">J4 · microSD</text>')
        for p in fp.Pads():
            net = p.GetNetname()
            x,y = point(p.GetPosition())
            box = p.GetBoundingBox()
            w,h = (round(25*v,3) for v in k.ToMM(box.GetSize()))
            assert 0 < w < 150 and 0 < h < 150
            layer = 10 if p.IsOnLayer(k.B_Cu) else 1
            color = COLORS['F.Cu' if layer==1 else 'B.Cu'] if net in nets else '#29394d'
            title = escape(f'{ref}.{p.GetNumber()} · {net} · L{layer}')
            item = (f'<rect class="L{layer}" x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" '
                    f'rx="{5 if ref=="U1" else 2}" fill="{color}"><title>{title}</title></rect>')
            (groups[nets[net]] if net in nets else bg).append(item)
    vias = defaultdict(list)
    for t in board.GetTracks():
        n = t.GetNetname()
        if n not in nets:
            continue
        i = nets[n]
        x,y = point(t.GetStart())
        if isinstance(t,k.PCB_VIA):
            vias[i].append(f'<circle cx="{x}" cy="{y}" r="4" stroke="#e1e9f4" stroke-width="2" fill="#121d28"/>')
        else:
            l = t.GetLayerName()
            u,v = point(t.GetEnd())
            groups[i].append(f'<path class="L{LAYERS[l]}" d="M{x} {y}L{u} {v}" stroke="{COLORS[l]}" '
                             f'stroke-width="3.25" stroke-linecap="round"><title>{escape(n)} · {l}</title></path>')
    copper = ''.join(f'<g data-n="{i}">{"".join(parts+vias[i])}</g>' for i,parts in groups.items())
    buttons = ''.join(f'<button data-l="L{LAYERS[l]}" style="color:{c}">● L{LAYERS[l]}</button>'
                      for l,c in COLORS.items())
    table = []
    for row in rows:
        delta = row['delta_clk_ps']
        diff = f'{float(delta):+.1f}'.replace('.',',') if delta else '—'
        xy = f"{float(row['xy_copper_mm']):.2f}".replace('.',',')
        title = escape(' → '.join((row['from'],row['to']))+' · '+row['taps_xy_mm'])
        table.append(f"""<tr data-n="{row['MIO']}" tabindex="0" title="{title}"><td>{row['MIO']}</td>
        <td>{row['net']}</td><td>{xy}</td><td>{diff}</td></tr>""")
    page = (HTML.replace('@board',''.join(bg)+copper+'<g id="labels">'+''.join(labels)+'</g>')
            .replace('@layers',buttons).replace('@rows',''.join(table)))
    (folder/'boot.html').write_text(page)


HTML = """<!doctype html><html lang="ru"><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>RPU-D1 · Загрузочная память</title>
<style>
*{box-sizing:border-box}body{background:#0b141f;color:#e5edf6;font:15px system-ui;margin:2.4vw auto;max-width:1450px;padding:0 2vw}
h1{font-size:clamp(23px,3vw,36px);margin:7px 0 16px;letter-spacing:-.03em}
header{color:#7fdac3;font:600 14px monospace;letter-spacing:.08em}
main{display:grid;grid-template-columns: minmax(0,1.8fr) minmax(340px,1fr);gap:22px}
svg{display:block;width:100%;background:#101d2d;border:1px solid #2d425a;border-radius:12px}
button{color:#ebf1fa;font-weight:600;background:#162839;border:1px solid #334960;padding:7px 9px;border-radius:6px;margin:0 2px 6px 0}
table{width:100%;border-collapse:collapse;font:14px monospace}td,th{padding:9px 5px;text-align:right;border-bottom:1px solid #27394b}
th{color:#8facc5;font:13px system-ui}td:nth-child(2),th:nth-child(2){text-align:left}
button,tr[data-n],svg [data-n]{cursor:pointer}.chosen,button:hover,tr[data-n]:hover{background:#28526a}
.chosen{outline:1px solid #75bedd}svg .chosen{outline:none}.muted{opacity:.075}text{fill:white;text-anchor:middle;paint-order:stroke;stroke:#132235;stroke-width:4px;font:600 12px monospace;pointer-events:none}
p{color:#acc1d5;line-height:1.55;font-size:14px}b{color:#eaf1f7}
@media(max-width:850px){main{grid-template-columns:1fr}}
</style>
<header>RPU-D1 &nbsp; / &nbsp; 12 &nbsp; / &nbsp; CLG400</header><h1>Загрузочная память и microSD</h1>
<main><section><button id="all">Все цепи</button> <button data-view="105 70 575 420">U1</button>
<button data-view="235 209 517 548">U40</button> <button data-view="417 461 490 440">J4</button> @layers
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 940 910" role="img" aria-label="Сигналы памяти на плате, вид сверху">
@board</svg>
<p>Вид сверху. Цвет показывает слой, кольца обозначают сквозные переходы.
Показаны только сигналы памяти, выбор режима и контактные площадки узла. Питание и заливки скрыты.</p></section>
<aside><table><thead><tr><th>MIO</th><th>Цепь</th><th>XY, мм</th><th>Δt, пс</th></tr></thead>
<tbody>@rows<tr data-n="0" tabindex="0"><td>—</td><td>JP1 → R8</td><td>—</td><td>—</td></tr></tbody></table>
<p>Выберите строку или дорожку для подсветки. Повторный выбор снимает фильтр. Кнопки L1–L10 выделяют отдельный слой.</p>
<p><b>XY</b> — длина основного пути в плоскости платы. Для SD0_CLK сложены оба участка до и после R541.</p>
<p><b>Δt</b> — оценка относительно такта своей шины. Учтены переходы и пролёт между площадками R541. Задержки корпусов, нагрузки и отражения требуют отдельного анализа.</p>
</aside></main>
<script>
const sel=q=>document.querySelectorAll(q),svg=document.querySelector('svg');
let net=null,layer=null;
function refresh(){
 sel('svg [data-n]').forEach(x=>x.classList.toggle('muted',net!==null&&net!==x.dataset.n));
 sel('tr[data-n]').forEach(x=>x.classList.toggle('chosen',net===x.dataset.n));
 sel('button[data-l]').forEach(x=>x.classList.toggle('chosen',layer===x.dataset.l));
 sel('svg [class^="L"]').forEach(x=>x.classList.toggle('muted',layer!==null&&!x.classList.contains(layer)));
}
sel('[data-n]').forEach(x=>{
 x.onclick=()=>{net=net===x.dataset.n?null:x.dataset.n;refresh()};
 x.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();x.click()}};
});
sel('[data-l]').forEach(x=>x.onclick=()=>{layer=layer===x.dataset.l?null:x.dataset.l;refresh()});
sel('[data-view]').forEach(x=>x.onclick=()=>svg.setAttribute('viewBox',x.dataset.view));
document.querySelector('#all').onclick=()=>{net=layer=null;svg.setAttribute('viewBox','0 0 940 910');refresh()};
</script></html>"""


if __name__ == '__main__':
    draw(Path(sys.argv[1]))
